# NalarQ V1.0

Aplikasi riset diagnosis kesulitan belajar matematika SMA. Siswa mengerjakan asesmen, guru menilai dan menelaah indikasi, dan peneliti membandingkan model klasik, kernel kuantum, VQC/QNN, dan ansambel hibrida. Seluruh alur utama berjalan lokal dengan React, FastAPI, SQLAlchemy, SQLite atau PostgreSQL, SymPy, scikit-learn, dan Qiskit.

## Mulai di MacBook

Pasang **Python 3.12** dan **Node.js 22 LTS**. Jika menggunakan Homebrew, jalankan `brew install python@3.12 node@22` dan ikuti petunjuk PATH Homebrew untuk Node 22. Buka folder `nalarq` melalui **File → Open Folder** di Visual Studio Code, lalu buka **Terminal → New Terminal**. Jalankan:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
alembic upgrade head
python -m app.demo
bash scripts/start-local.sh
```

Paket ZIP menyertakan hasil build frontend. Jika hanya ingin menjalankan versi tersebut, lewati dua perintah npm. Buka **http://127.0.0.1:8000**. Salin kata sandi yang muncul saat `app.demo` dijalankan. Empat akun demo menggunakan nama `demo.admin`, `demo.peneliti`, `demo.guru`, dan `demo.siswa`. Setiap kata sandi dibuat secara acak saat seed dan ditampilkan sekali. Simpan untuk uji lokal atau buat admin sendiri dengan `python -m app.demo --admin admin.lokal`.

Coba **demo.siswa → Asesmen diagnostik → Asesmen awal aljabar SMA**, lalu masuk sebagai **demo.guru → Riwayat & telaah**. Untuk eksperimen, gunakan **demo.peneliti → Eksperimen model**. Basis data SQLite berada di `nalarq.sqlite3`. Gunakan `Control+C` untuk menghentikan server.

Untuk pengembangan UI dengan Vite, biarkan backend aktif di port 8000. Di terminal lain jalankan `npm --prefix frontend run dev`, lalu buka URL yang diberikan Vite. Jika menu versi produksi belum memuat perubahan, ulangi `npm --prefix frontend run build` dan mulai ulang server produksi lokal.

## PostgreSQL dengan Docker

Pasang Docker Desktop. Salin `.env.example` menjadi `.env`, buat nilai acak dengan `openssl rand -hex 24`, lalu isi `POSTGRES_PASSWORD`. Jalankan:

```bash
docker compose up --build -d
docker compose exec web python -m app.demo
```

Buka alamat lokal sesuai `NALARQ_PORT`. Jika port diubah, sesuaikan kedua alamat pada `NALARQ_ORIGINS`. Gunakan `docker compose stop` untuk berhenti dengan database tetap tersimpan. `docs/SECURITY.md` menjelaskan backup dan pemulihan.

## Jalankan ulang penelitian dan pengujian

```bash
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
OPENBLAS_NUM_THREADS=1 python -m pytest -q
npm --prefix frontend run build
(cd frontend && npx playwright install chromium)
bash scripts/test-browser.sh

# Tulis ulang model, dataset sintetis, dan laporan awal.
OPENBLAS_NUM_THREADS=1 python -m app.research --seed 42 --qubits 4 --depth 1
python -m app.public_experiment
```

Opsi pelatihan: `--qubits 2|4|6|8` dan `--depth 1|2|3`. Backend memuat artefak awal pada saat mulai. Eksperimen baru dari UI disimpan terpisah beserta laporan dan model yang dapat diunduh. Waktu komputasi bergantung pada mesin dan versi dependensi.

## Dokumentasi

- [Arsitektur, basis data dan API](docs/ARCHITECTURE.md)
- [Protokol penelitian dan matriks literatur](docs/RESEARCH.md)
- [Hasil eksperimen dan pengujian](docs/RESULTS.md)
- [Panduan penggunaan dan benchmark](docs/USER-GUIDE.md)
- [Keamanan dan privasi](docs/SECURITY.md)
- [Status deliverable dan roadmap](docs/STATUS.md)
- [Konfigurasi perangkat keras kuantum opsional](docs/QUANTUM-HARDWARE.md)

Paket ini ditujukan untuk penelitian lokal dan demonstrasi dengan data fiktif. Penggunaan dengan siswa nyata memerlukan validasi, persetujuan institusi dan penilaian keamanan.
