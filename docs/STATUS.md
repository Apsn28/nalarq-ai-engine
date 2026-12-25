# Status dan roadmap NalarQ

## Kriteria teknis

| Kriteria | Status |
|---|---|
| Aplikasi lokal, frontend/API, database, autentikasi dan peran | Berjalan pada Linux. Uji lintas kelas/sekolah menggunakan seed fiktif. README menyediakan instruksi MacBook. |
| Model klasik dan kuantum terlatih serta dapat dimuat ulang | Baseline aturan, logistik, random forest, RBF SVM, kernel fidelity, VQC/QNN dan dua ansambel diuji pada holdout. Artefak awal dan model tiap eksperimen dapat diunduh sesuai peran. |
| Mesin matematika dan penilaian | Empat mode ekspresi terstruktur. Ekspresi dan pilihan ganda otomatis. Uraian, langkah, dan rubrik ditelaah guru. |
| Diagnosis dan rekomendasi | Empat indikator multilabel dengan opsi menahan prediksi saat bukti kurang. Bukti, sensitivitas, saran, revisi guru, dan izin pelepasan tersedia. |
| Dataset dan eksperimen | Versi dataset CSV/XLSX, alias kelompok, normalisasi, statistik dan ekspor. Lab mencatat parameter, model, laporan, dan evaluasi per label. |
| Benchmark 30 soal | Dua tahap API dan UI. Pengujian teknis 30 soal tercatat. Penilaian independen guru masih diperlukan. |
| Dokumen, pengujian, dan reproducibility | README, prosedur riset, matriks literatur, status, ERD, skema OpenAPI, laporan, pytest dan Playwright tersedia. |

## Cakupan yang masih perlu dikembangkan

| Area | Selesai di paket ini | Pengembangan lanjutan |
|---|---|---|
| Sekolah dan asesmen | Sekolah, akun, kelas, periode ajaran, keanggotaan, bank soal, tes, riwayat, verifikasi dan telaah. | Ubah/nonaktifkan akun, kompetensi/materi dengan taksonomi formal, jadwal tes, ekspor laporan kelas, editor rumus dan pelacakan penguasaan longitudinal. |
| Matematika | Aritmetika, aljabar polinom, fungsi numerik tertentu, persamaan linear/kuadrat, kalkulus polinom. | Bahasa alami, pertidaksamaan, sistem persamaan, geometri, matriks, vektor, limit, barisan, statistik dan probabilitas. |
| Faktor belajar | Empat butir tetap, observasi dan laporan siswa, rata-rata deskriptif terpisah. | Penyusun kuesioner, instrumen wawancara, riwayat per siswa dan inferensi statistik dengan instrumen tervalidasi. |
| Model dan riset | Perbandingan terkontrol pada fitur sama, grouped holdout, bootstrap, sensitivitas per prediksi. | Desain nested CV, algoritma tambahan, pencarian hiperparameter terpreregistrasi, ablation lintas fitur, kalibrasi kelompok, pembandingan inferensi/memori dan audit subkelompok. |
| Kuantum | Qiskit statevector, fidelity kernel, ansatz RY/CZ, pembelajaran hibrida, visualisasi dan simulasi shots/noise sederhana. | Builder gerbang kustom, encoding tambahan, peta kernel interaktif, noise per gate/perangkat, optimasi rangkaian mendalam dan integrasi eksekusi QPU. |
| Operasional | Otorisasi, audit, validasi, konfigurasi SQLite/PostgreSQL, Compose, CI dan panduan backup. | Manajemen retensi dan penghapusan, audit keamanan independen, kontrol resource per pengguna, antrean eksperimen, restore drill, dan HTTPS deployment. |
| Validitas ilmiah | Simulasi lokal, data sintetis dan eksperimen publik terpisah. | Izin institusi, instrumen tervalidasi, pelabelan guru, data siswa nyata, holdout sekolah dan evaluasi dampak. |

## Lokasi deliverable

- **1–12** Kode React/TypeScript dan FastAPI, SQLAlchemy/Alembic, matematika, riset klasik/kuantum/hibrida, diagnosis, hambatan, rekomendasi, dan sensitivitas tersedia di `frontend/`, `app/` dan `migrations/`.
- **13–15** Dataset management, laboratorium, dan data sintetis tersedia melalui UI, `app/research.py`, dan `data/synthetic.csv`.
- **16–21** Adaptasi UCI berlisensi, preprocessing, generator/pelatihan/evaluasi, artefak joblib, dan rangkaian tersedia di `app/public_experiment.py`, `app/research.py`, `app/variational.py`, `data/` dan `artifacts/`.
- **22–28** Suite dan laporan eksperimen, arsitektur, ERD, OpenAPI, metode, serta matriks literatur ada di `tests/`, `frontend/e2e/`, `artifacts/` dan `docs/`.
- **29–37** Dockerfile, Compose, contoh environment, README, MacBook dan VS Code, manual, keamanan, keterbatasan dan roadmap ada di root serta `docs/`.

Urutan pekerjaan lanjutan dimulai dari validasi kurikulum dan rubrik oleh guru, uji keamanan serta pemulihan data, protokol dan izin penelitian, pengumpulan label, lalu replikasi dengan holdout independen. Penggunaan di sekolah membutuhkan hasil tahapan tersebut.
