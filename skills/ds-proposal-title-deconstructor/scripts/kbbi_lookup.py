#!/usr/bin/env python3
"""KBBI lexical & kata baku lookup helper for ds-proposal-title-deconstructor.

Queries kbbi.web.id (with kbbi.kemdikbud.go.id fallback) to retrieve verified
KBBI definitions for Indonesian words in a thesis title and flag common
non-baku variants (e.g., analisa -> analisis, resiko -> risiko).
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from typing import Optional

import requests

USER_AGENT = "ds-proposal-title-deconstructor/1.0"
TIMEOUT = 12

COMMON_NON_BAKU = {
    "analisa": "analisis",
    "metoda": "metode",
    "resiko": "risiko",
    "sistim": "sistem",
    "tehnik": "teknik",
    "tekhnik": "teknik",
    "obyek": "objek",
    "subyek": "subjek",
    "kwalitas": "kualitas",
    "kwantitas": "kuantitas",
    "aktifitas": "aktivitas",
    "efektifitas": "efektivitas",
    "produktifitas": "produktivitas",
    "validitasnya": "validitas",
    "implementasikan": "implementasi",
}

STOPWORDS = {
    "dan", "atau", "di", "ke", "dari", "pada", "untuk", "dengan", "menggunakan",
    "berbasis", "terhadap", "dalam", "sebagai", "studi", "kasus", "indonesia",
}


def strip_html(raw: str) -> str:
    """Convert HTML snippet into clean single-spaced text."""
    text = re.sub(r"<script[^>]*>.*?</script>", " ", raw, flags=re.S | re.I)
    text = re.sub(r"<style[^>]*>.*?</style>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def fetch_kbbi_web_id(session: requests.Session, word: str) -> Optional[dict]:
    """Fetch definition from kbbi.web.id/<word>."""
    url = f"https://kbbi.web.id/{word.lower()}"
    try:
        resp = session.get(url, timeout=TIMEOUT)
        if resp.status_code != 200:
            return None
        divs = re.findall(r'<div[^>]+id=["\']d\d+["\'][^>]*>(.*?)</div>', resp.text, re.S | re.I)
        if not divs:
            return None
        cleaned = " | ".join(strip_html(d) for d in divs if strip_html(d))
        if not cleaned or "tidak ditemukan" in cleaned.lower():
            return None
        # Check cross-reference "-> kata_baku"
        baku_ref = None
        ref_m = re.search(r"(?:-->|→|lihat)\s*([a-zA-Z-]+)", cleaned)
        if ref_m and ref_m.group(1).lower() != word.lower():
            baku_ref = ref_m.group(1).lower()
        return {
            "word": word,
            "status": "found",
            "source": url,
            "baku_suggestion": baku_ref or COMMON_NON_BAKU.get(word.lower()),
            "definition": cleaned[:900],
        }
    except Exception:
        return None


def fetch_kbbi_kemdikbud(session: requests.Session, word: str) -> Optional[dict]:
    """Fallback lookup on kbbi.kemdikbud.go.id/entri/<word>."""
    url = f"https://kbbi.kemdikbud.go.id/entri/{word.lower()}"
    try:
        resp = session.get(url, timeout=TIMEOUT)
        if resp.status_code != 200:
            return None
        m = re.search(r"<ol[^>]*>(.*?)</ol>|<ul[^>]*class=[\"']adjusted-par[\"'][^>]*>(.*?)</ul>", resp.text, re.S | re.I)
        if not m:
            return None
        cleaned = strip_html(m.group(1) or m.group(2) or "")
        if not cleaned:
            return None
        return {
            "word": word,
            "status": "found",
            "source": url,
            "baku_suggestion": COMMON_NON_BAKU.get(word.lower()),
            "definition": cleaned[:500],
        }
    except Exception:
        return None


def extract_candidate_words(title: str) -> list[str]:
    """Extract lowercase Indonesian/candidate tokens from a thesis title."""
    tokens = re.findall(r"[A-Za-zÀ-ÿ-]+", title)
    seen: set[str] = set()
    out: list[str] = []
    for tok in tokens:
        low = tok.lower().strip("-")
        if len(low) < 3 or low in STOPWORDS or low in seen:
            continue
        seen.add(low)
        out.append(low)
    return out


def stem_candidates(word: str) -> list[str]:
    """Generate simple root-word candidates for Indonesian affixed words."""
    w = word.lower()
    cands = [w]
    if w in COMMON_NON_BAKU:
        cands.append(COMMON_NON_BAKU[w])
    if w.endswith("an") and len(w) > 4:
        cands.append(w[:-2])
    for pref in ("peng", "pem", "pen", "per", "pe", "ke", "me", "di", "ber"):
        if w.startswith(pref) and len(w) > len(pref) + 3:
            stem = w[len(pref):]
            cands.append(stem)
            if stem.endswith("an") and len(stem) > 4:
                cands.append(stem[:-2])
    return list(dict.fromkeys(cands))


def lookup_words(words: list[str]) -> list[dict]:
    """Lookup each word (or its root stem) in KBBI; never fabricate definitions."""
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    results: list[dict] = []
    for w in words:
        rec = None
        matched_term = w
        for cand in stem_candidates(w):
            rec = fetch_kbbi_web_id(session, cand) or fetch_kbbi_kemdikbud(session, cand)
            if rec:
                matched_term = cand
                break
        if rec:
            rec["word"] = w
            if w.lower() in COMMON_NON_BAKU:
                rec["baku_suggestion"] = COMMON_NON_BAKU[w.lower()]
            if matched_term != w:
                rec["matched_root"] = matched_term
            results.append(rec)
        else:
            results.append({
                "word": w,
                "status": "not_in_kbbi_or_offline",
                "baku_suggestion": COMMON_NON_BAKU.get(w.lower()),
                "note": "Foreign/technical term or offline — verify against domain literature or manual KBBI.",
            })
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Lookup Indonesian thesis title words in KBBI.")
    parser.add_argument("--title", help="Full thesis title to tokenize and look up")
    parser.add_argument("words", nargs="*", help="Explicit words to look up")
    args = parser.parse_args()

    targets = list(args.words)
    if args.title:
        targets.extend(extract_candidate_words(args.title))
    if not targets:
        parser.error("Provide --title or one or more words")

    print(json.dumps(lookup_words(targets), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
