# Hasil eksperimen dan pengujian

## Diagnosis multilabel pada data sintetis

Eksperimen seed 42, 450 episode dan 150 kelompok. Kelompok dialokasikan 90 untuk latih, 30 validasi, dan 30 uji. Empat label dapat muncul bersama. Akurasi mensyaratkan seluruh set label tepat untuk satu episode. Macro F1 merata-ratakan empat label.

| Model | Akurasi set | Macro F1 | Interval bootstrap Macro F1 |
|---|---:|---:|---:|
| Logistik | 46.67% | 45.44% | 28.80–56.78% |
| Random forest | 42.22% | 38.95% | 25.46–48.68% |
| SVM RBF | 44.44% | 33.03% | 19.07–44.62% |
| Kernel kuantum | 42.22% | 22.79% | 13.96–29.80% |
| VQC / QNN | 38.89% | 0.00% | 0.00–0.00% |
| Aturan | 43.33% | 54.86% | 42.02–63.98% |
| Hibrida 50/50 | 44.44% | 26.13% | 16.39–35.55% |
| Hibrida tervalidasi | 42.22% | 38.95% | 25.46–48.68% |

Validasi memilih Random forest dengan bobot kuantum 0% untuk ansambel tervalidasi. Ansambel tetap 50/50 mengukur kontribusi gabungan secara eksplisit. Baseline aturan memiliki Macro F1 tertinggi pada holdout ini. VQC menghasilkan hanya prediksi negatif pada ambang 0,5 dan menyentuh batas 35 iterasi. Loss akhirnya 0.5443. Hasil bergantung pada simulasi label, ketidakseimbangan kelas, dan konfigurasi yang diuji. Sampel ini belum cukup untuk menyimpulkan keuntungan kuantum atau kegunaan klinis/pedagogis.

Rangkaian kernel memakai empat qubit, satu lapisan, kedalaman aktual 6, dan 12 gerbang. Laporan JSON mencatat per label, matriks kebingungan, waktu dan konfigurasi. Waktu fit classifier mengukur tahap klasifikasi. Pembentukan statevector dan matriks kernel dicatat terpisah.

Model aktif: `8e2a6c12276b`. Data dan artefak: `data/synthetic.csv`, `artifacts/experiment.json`, `artifacts/model.joblib`.

## Eksperimen pendamping pada UCI Student Performance

Dari 395 baris, 265 termasuk G3 ≥ 10. Uji berstrata memakai 79 baris. Model logistik memperoleh akurasi 65.82%, balanced accuracy 60.81%, dan Macro F1 60.91%. Baseline mayoritas memperoleh akurasi 67.09%, balanced accuracy 50,00%, dan Macro F1 40.15%. Eksperimen ini memprediksi ambang nilai dan berjalan terpisah dari diagnosis. Atribusi dan preprocessing tersedia di [protokol](RESEARCH.md) serta `artifacts/uci-grade-report.json`.

## Benchmark mesin matematika

Dari 30 soal uji, 28 memiliki jawaban akhir yang tepat. Dua soal cerita ditolak sebagai di luar cakupan. Suite menguji keterpisahan tahap komputasi dan pemasukan kunci. Nilai langkah dan penilaian guru memerlukan benchmark independen.

## Verifikasi perangkat lunak

- **34 uji pytest lulus**. Cakupan meliputi matematika, validasi domain, kernel, ansatz, data, login, isolasi sekolah, CRUD asesmen, diagnosis, pelepasan telaah, benchmark dua tahap, dan penyimpanan model baru.
- **3 skenario Playwright lulus** di Chromium. Alur meliputi siswa–guru, simulator pada viewport 390 × 844 dengan tema gelap, serta administrasi dan audit. Build Vite dan TypeScript lulus.
- Migrasi dan pemeriksaan metadata Alembic lulus pada SQLite dan PostgreSQL 16. Smoke test PostgreSQL memverifikasi seed, login empat peran, dan akses laporan awal.
- Validasi konfigurasi Compose lulus. Build image lengkap terhenti karena ruang penyimpanan untuk lapisan Docker di Cloud habis. Jalur MacBook dan Apple Silicon didokumentasikan dan masih memerlukan pengujian pada perangkat tersebut.
- Audit npm pada lockfile akhir melaporkan nol temuan saat diperiksa. Audit dependensi Python meliputi lingkungan pengujian. Pengujian independen keamanan, beban, validasi lapangan, dan QPU tetap diperlukan.
