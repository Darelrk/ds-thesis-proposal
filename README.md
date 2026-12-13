# `ds-thesis-proposal`

Paket *skill* mandiri untuk menyusun, mengimprovisasi, mengaudit, dan merapikan **Proposal Skripsi Sains Data (Bab I–III)** sesuai templat Program Studi Sains Data FIKTI UMSU (`Template-Proposal.docx`).

Seluruh referensi, skrip, dan sub-skill sudah dibundel di dalam repositori ini sehingga dapat langsung dipakai tanpa mengunduh *skill* tambahan dari luar.

## Cara Instalasi (Clone ke Folder Skills)

Clone repositori ini langsung ke direktori *skills* *coding agent* yang digunakan:

### Antigravity / Universal (`.agents/skills`)
```bash
git clone https://github.com/Darelrk/ds-thesis-proposal.git ~/.agents/skills/ds-thesis-proposal
```

### Claude Code (`.claude/skills`)
```bash
git clone https://github.com/Darelrk/ds-thesis-proposal.git ~/.claude/skills/ds-thesis-proposal
```

### Windows PowerShell (Antigravity Config / Junction)
```powershell
git clone https://github.com/Darelrk/ds-thesis-proposal.git "$HOME\.agents\skills\ds-thesis-proposal"
```

## Struktur Sub-Skill Bundled

- `skills/ds-proposal-title-deconstructor/` — Membedah judul skripsi, mengecek kata baku via KBBI (`scripts/kbbi_lookup.py`), mengunci *track* Sains Data UMSU, memetakan risiko teknis/hukum, serta menyusun catatan penelitian awal.
- `skills/ds-proposal-bab1/` — Menyusun atau memperbaiki **Bab I (`1.1–1.5`)** dengan pemetaan *Golden Thread* 1-to-1 antara Rumusan Masalah dan Tujuan.
- `skills/ds-proposal-bab2/` — Menyusun atau memperbaiki **Bab II (`2.1–2.5`)**, termasuk `Tabel 2.1` (*Matriks Penelitian Terdahulu*), *research gap*, teori inti, `Gambar 2.1`, dan indikator evaluasi.
- `skills/ds-proposal-bab3-improver/` — Menyusun atau mengimprovisasi **Bab III (`3.1–3.5`)**, lengkap dengan skrip audit *leakage*, uji asumsi statistik, analisis *power*, dan diagram alir `Gambar 3.1`.
- `skills/ds-citation-crawler/` — Pencarian literatur (Crossref, OpenAlex, PubMed, Garuda), verifikasi DOI/BibTeX, cek *retraction* (`scripts/retraction_check.py`), diagnosa jalur legal vs terblokir (`scripts/check_crawl_routes.py`, `references/crawl-routes-status.md`), pengunduhan PDF OA/OJS ke `.md` (`scripts/download_pdf.py`), serta manifest `Tabel 2.1` (`scripts/build_literature_manifest.py`).
- `skills/ds-legal-data-crawling/` — Protokol *crawling*/pengumpulan data legal (`robots.txt`, ToS, lisensi, dan kepatuhan UU PDP No. 27/2022).
- `skills/ds-proposal-auditor/` — Audit kelayakan Sempro (`Lampiran B` & `Tabel B.1`), audit keselarasan *Golden Thread*, deteksi *data leakage*, cek sitasi 5 tahun terakhir (`scripts/audit_citation_recency.py`), serta simulasi pertanyaan dosen penguji.
- `skills/thesis-polisher/` — Pemeriksaan PUEBI/tata tulis UMSU serta konversi/pemformatan dokumen DOCX/PDF (`umsu-ds-skripsi.yml`, `apa.csl`, `scripts/office/validate.py`).
- `skills/diagram-design/` — Pembuatan diagram alur penelitian (`Gambar 2.1` dan `Gambar 3.1`).

## Aturan Penulisan & Kualitas yang Ditegakkan

1. **Sitasi 5 Tahun Terakhir:** Bukti masalah (`1.1`), `Tabel 2.1`, dan rujukan metode mengikuti jendela `5 tahun` terakhir dari tahun penelitian (`year >= research_year - 5`).
2. **No Naked Methods:** Setiap metode, algoritma, teknik *resampling*, metode XAI, metrik, atau uji statistik yang disebut wajib dijelaskan cara kerjanya dan disertai sitasi terverifikasi.
3. **Standar Format UMSU Sains Data:**
   - Istilah bahasa Inggris pada narasi/tabel/keterangan berbahasa Indonesia dimiringkan (*italic*), kecuali judul dan akronim/nama *tool* berdiri sendiri; `*et al.*` selalu dimiringkan.
   - Tabel wajib tanpa warna (hitam putih) dengan judul/keterangan **di atas** tabel; keterangan gambar **di bawah** gambar.
   - `DAFTAR ISI`, `DAFTAR TABEL`, dan `DAFTAR GAMBAR` menggunakan *field* TOC asli Word.
   - Rumus matematika menggunakan LaTeX `$$...$$` (`[EQNUM:(X.Y)]` + `Keterangan :`) untuk kompilasi Word *Equation* (OMML).
   - Menghindari kata ulang Indonesia menggunakan tanda hubung `-` (`masing-masing`, `faktor-faktor`, `fitur-fitur`, `data-data`).

## Prasyarat Sistem (Untuk Menjalankan Skrip Bundled)

- **Python 3.10+** (untuk skrip audit sitasi, KBBI, pengunduhan PDF, validasi OOXML, dan pascaproses DOCX)
- **Pandoc** (dan *LibreOffice* / mesin PDF jika menggunakan alur ekspor DOCX/PDF pada `thesis-polisher`)
- **Git** (opsional `gh` CLI untuk pencarian repositori/kode dan verifikasi lisensi)

Verifikasi instalasi tanpa jaringan (exit code `0` = semua tahap offline lulus):

```bash
# Verify the install without network
python skills/ds-citation-crawler/scripts/smoke_test.py --offline
```

## Contoh Penggunaan

Panggil *skill* `ds-thesis-proposal` sesuai kondisi draf Anda:
- **Baru punya judul:** minta bedah judul dahulu lewat `ds-thesis-proposal`.
- **Mulai dari nol / lanjut dari Bab 1, Bab 2, atau Bab 3:** sebutkan bab yang sudah ada agar rute dilanjutkan otomatis sambil menjaga *Golden Thread*.
- **Cek kesiapan Sempro / rapikan DOCX:** jalankan audit `ds-proposal-auditor` lalu *polish* lewat `thesis-polisher`.
