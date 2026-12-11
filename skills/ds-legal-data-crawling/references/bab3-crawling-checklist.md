# Bab 3 Legal Data Crawling Checklist & Templates (UMSU Prodi Sains Data)

Aligns with `Template-Proposal.docx` Bab 3 structure (`3.2.1`–`3.2.3` and `3.3.3`). Enforce numbered cross-references (`Tabel 3.1`, `Gambar 3.1` — **never** `"tabel di atas/di bawah"`), **table captions placed ABOVE tables** (zero-color black/white grid), black text, italicize **every** English term in Indonesian prose except titles (e.g., *crawling*, *rate limiting*, *Application Programming Interface*, *fallback plan*, *raw anonymized zone*) plus `*et al.*`, write formulas in LaTeX `$$...$$` for native Word Equations, and **zero pre-research outcome metrics**.

---

## 1. Bab 3 Subsection Templates

### 3.2.1 Alat dan Instrumen Penelitian (*Tools & Instruments*)
Document acquisition hardware/software with exact versions and citations:
- **Bahasa & Pustaka Akuisisi:** Python `3.x`, pustaka resmi/terverifikasi (misalnya `requests`, `httpx`, `playwright`, atau SDK resmi API) beserta nomor versi dan sitasi `@software`.
- **Lingkungan Penyimpanan:** Skema terpisah antara lapisan mentah teranonimisasi (*raw anonymized zone*, mis. JSONL/Parquet terenkripsi) dan lapisan bersih (*clean analytical zone*).
- **Tabel 3.1** (Rekomendasi): *Spesifikasi Perangkat Lunak dan Instrumen Akuisisi Data* (`Komponen | Versi | Fungsi dalam Akuisisi | Lisensi & Sitasi`).

### 3.2.2 Parameter, Variabel, dan Definisi Operasional (*Parameters, Variables & Operational Definitions*)
Document scope and schema before collection:
- **Sumber & Cakupan Kueri:** Nama portal/API resmi atau repositori terbuka (BPS, Kaggle, HuggingFace, Zenodo, UCI), kata kunci/filter kueri, bahasa target, dan rentang waktu pengumpulan yang direncanakan (*collection window*).
- **Definisi Operasional Variabel:** Jelaskan setiap atribut target dalam **Tabel 3.2** (*Definisi Operasional Variabel Data*), lengkap dengan tipe data, satuan/skala, dan status privasi (atribut analitik vs. atribut terhapus/ter-*hash*).
- **Aturan Kepatuhan Akses:** Pernyataan pemeriksaan `robots.txt` dan *Terms of Service* (ToS) platform target.

### 3.2.3 Kualitas, Tata Kelola, dan Etika Data (*Data Quality, Governance & Ethics*)
Address UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi (UU PDP) and governance:
- **Minimisasi & Anonimisasi PII saat Ingesti:** Pengenal langsung (*direct identifiers*: nama pengguna, ID akun, nomor telepon, email) dan kuasi-pengenal (*quasi-identifiers*: usia persis, koordinat/lokasi presisi, stempel waktu granular jika berisiko re-identifikasi) **wajib dihapus atau di-*hash* satu arah (SHA-256 + *salt*) pada tahap ingesti** sebelum disimpan ke disk.
- **Izin & Etika:** Jika data bersifat non-publik atau terbatas, cantumkan bukti izin tertulis pemilik sistem atau persetujuan etik (*IRB/Komisi Etik*). Untuk data publik, tegaskan tidak adanya mekanisme *bypass* login, CAPTCHA, maupun proteksi anti-bot.
- **Kualitas & Deduplikasi:** Tentukan kunci deduplikasi deterministik (misalnya *hash* ID konten teranonimisasi + teks ternormalisasi), penanganan nilai hilang (*missing values*), dan validasi skema.

### 3.3.3 Rancangan Prosedur Akuisisi dan *Fallback Plan* (*Acquisition Procedure & Fallback Plan*)
Document reproducible execution steps (cross-reference `Gambar 3.1` alur penelitian):
1. **Verifikasi Awal:** Pemeriksaan `robots.txt`, dokumentasi API resmi, dan penetapan `User-Agent` identifikasi riset yang sopan (*polite identification*).
2. **Ekstraksi Bertahap (*Rate-Limited Acquisition*):** Jeda antar-permintaan (*rate limiting* tetap, mis. $\ge 1$–$2$ detik/permintaan) dan *exponential backoff* untuk respons HTTP `429`/`5xx`.
3. **Pipeline Anonimisasi & Deduplikasi:** Penghapusan/*hashing* PII di memori sebelum penulisan ke penyimpanan mentah, dilanjutkan validasi skema ke zona bersih.
4. **Rencana Cadangan (*Fallback Plan*) — WAJIB:** Nyatakan sumber alternatif yang setara secara metodologis apabila API dihentikan, kuota dibatasi, atau struktur endpoint berubah (misalnya beralih ke dataset terbuka terkurasi di Zenodo/Kaggle/HuggingFace/BPS yang relevan dengan rumusan masalah, disertai penyesuaian batasan pada Bab 1.3).

---

## 2. Clean BibTeX Templates (APA 7 Compatible)

Verify every entry with `ds-citation-crawler` / `citation-management` (`validate_citations.py`). Replace placeholders (`[...]`) with verified metadata; use `n.d.` / `t.t.` only if genuinely undated.

### A. Published Open Dataset (`@dataset` — Zenodo / Kaggle / HuggingFace / UCI)
```bibtex
@dataset{author2024datasetkey,
  author       = {Lastname, Firstname and SecondAuthor, Firstname},
  title        = {Exact Dataset Title},
  year         = {2024},
  version      = {1.0.0},
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.XXXXXXX},
  url          = {https://doi.org/10.5281/zenodo.XXXXXXX},
  note         = {License: CC BY 4.0; Accessed: 2026-12-11}
}
```

### B. Crawling / Acquisition Software Library (`@software`)
```bibtex
@software{reitz2024requests,
  author       = {Reitz, Kenneth and {Python Software Foundation Contributors}},
  title        = {Requests: HTTP for Humans},
  year         = {2024},
  version      = {2.32.3},
  url          = {https://requests.readthedocs.io/},
  note         = {License: Apache-2.0; Accessed: 2026-12-11}
}
```

### C. Official Portal, Open Statistics, or API Documentation (`@misc`)
```bibtex
@misc{bps2025portal,
  author       = {{Badan Pusat Statistik}},
  title        = {Dokumentasi Web API Data Statistik Resmi},
  year         = {2025},
  howpublished = {Portal Resmi Badan Pusat Statistik},
  url          = {https://webapi.bps.go.id/},
  note         = {Accessed: 2026-12-11; Terms of Service verified}
}
```

---

## 3. Pre-Submission Self-Check

- [ ] No CAPTCHA, Cloudflare, anti-bot, proxy-rotation, or login-wall bypasses proposed.
- [ ] Direct and quasi-identifiers (usernames, IDs, exact ages/locations) stripped or hashed at ingestion per UU No. 27/2022 PDP.
- [ ] `robots.txt` and platform ToS explicitly checked and documented.
- [ ] Polite `User-Agent`, rate limiting, exponential backoff, deduplication, and raw-vs-clean schema specified.
- [ ] Explicit **Fallback Plan** documented in `3.3.3`.
- [ ] Dataset, platform/API docs, and crawling libraries cited with version, access date, and license.
- [ ] Zero positional references (`di atas`/`di bawah`) and zero unexecuted outcome metrics reported as results.
