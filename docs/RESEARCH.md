# Protokol penelitian

## Masalah dan lingkup

Tujuan penelitian adalah memilih metode yang memberi bukti diagnostik yang mudah ditelaah guru dan mengukur apakah representasi kuantum memberi manfaat pada masalah tersebut. Unit evaluasi adalah episode asesmen dengan empat kemungkinan label yang dapat tumpang tindih. Pertanyaan awal mencakup perubahan Macro F1 terhadap model aturan, perilaku kernel dan VQC, biaya komputasi, dan kecocokan indikasi dengan telaah guru. Hipotesis tentang manfaat kuantum memerlukan evaluasi pada label guru dan analisis ketidakpastian. Klaim kebaruan memerlukan tinjauan sistematis.

## Data, target, dan evaluasi

- Data sintetis memiliki tiga episode per 150 kelompok. Kemampuan laten berkorelasi, tingkat kesulitan dan observasi bervariasi, empat label biner terbentuk dengan ambang berbeda dan noise, lalu empat fitur dibentuk dari hitungan kesalahan binomial dan masking. Empat indikator mewakili konsep, prosedur, perhitungan, dan pemahaman soal. Guru boleh menelaah lebih dari satu kategori.
- Pembagian GroupShuffleSplit 60/20/20 memisahkan kelompok siswa. Fit median dan standardisasi dilakukan pada data latih. Sudut RY/RZ dibatasi setelah standardisasi. Model logistik, random forest, SVM RBF, kernel fidelity, VQC/QNN, dan aturan memakai data uji yang sama. RBF dan kernel memakai estimasi skor internal SVC pada set latih. Estimasi itu dipakai untuk keputusan model, tanpa interpretasi sebagai peluang yang dikalibrasi untuk sekolah. Ruang diagnosis tidak menampilkan persentase keyakinan.
- Feature map mengulang sudut sesuai jumlah qubit, dengan RY, RZ, dan CZ. Qiskit menghasilkan statevector ideal. Dua qubit menggunakan dua fitur pertama. Enam dan delapan qubit mengulang sebagian sudut. Kernel dihitung sebagai kuadrat magnitudo overlap statevector, lalu masuk ke SVM klasik. Simulator pengukuran mencampur distribusi ideal dan uniform untuk noise depolarisasi global, lalu mengambil sampel multinomial. Noise ini cocok untuk studi sensitivitas sederhana.
- VQC/QNN menggunakan ansatz RY–CZ–RY dan ekspektasi Pauli Z per qubit. Lapisan logistik klasik memetakan observabel menjadi empat skor label. SciPy L-BFGS-B meminimalkan log loss teratur dengan gradien parameter-shift pada sudut. Uji membandingkan simulator ansatz batch dengan statevector Qiskit.
- Validasi memilih model klasik dari tiga model terlatih dan bobot kuantum dari 0, 0,25, 0,5, 0,75, dan 1. Ansambel tetap 50/50 juga dilaporkan untuk mengetahui hasil ketika kedua mesin berkontribusi. Baseline aturan dipertahankan sebagai pembanding. Lab memungkinkan eksplorasi seed dan rangkaian; hasil eksplorasi setelah mengamati holdout memerlukan data uji baru sebelum klaim konfirmatori.
- Metrik mencakup exact-match accuracy multilabel, Macro/Weighted F1, balanced accuracy rata-rata per label, presisi, recall, distribusi kesalahan, dan waktu. Interval persentil 95% menggunakan 300 bootstrap berkelompok pada holdout yang sama. Interval ini mengukur variasi sampel uji dengan model tetap. Analisis ulangan lintas seed, uji hipotesis pasangan, kurva belajar, kalibrasi kelompok, dan evaluasi adil menurut subkelompok masih diperlukan.
- Dalam aplikasi fitur dihitung dari butir yang dinilai menurut indikator yang dikurasi guru. Minimal dua butir dinilai per indikator dan tiga indikator terukur dibutuhkan untuk prediksi. Penjelasan mengukur perubahan skor ketika satu nilai diganti median data latih. Catatan faktor penghambat disimpan menurut sumber dan ditampilkan sebagai ringkasan deskriptif. Pembuktian hubungan faktor memerlukan rancangan pengukuran terpisah.

## Dataset pendidikan publik

| Sumber | Data dan batas penelitian |
|---|---|
| [UCI Student Performance](https://archive.ics.uci.edu/dataset/320/student%2Bperformance), Cortez (2008), [lisensi CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Data turunan yang disertakan memakai 395 baris mata pelajaran matematika dari dua sekolah Portugal dan empat fitur akademik. Semua nilai G1/G2 serta atribut demografis, keluarga, dan kesehatan dikeluarkan. G3 dibinerkan di ambang 10. Analisis memprediksi ambang nilai dan memakai split berstrata. Cakupan dua sekolah dan perubahan konteks pendidikan membatasi generalisasi. |
| [ASSISTments 2009–10 Skill Builder](https://sites.google.com/site/assistmentsdata/home/2009-2010-assistment-data/skill-builder-data-2009-2010) | Jejak soal, skill, dan hasil percobaan. Beberapa baris dapat merepresentasikan rekaman dengan beberapa skill. Gunakan versi dan ketentuan penyedia yang terverifikasi sebelum mengimpor atau menerbitkan. Kandidat untuk pengetahuan atau kesalahan per langkah. |
| [KDD Cup 2010](https://www.kdd.org/kdd-cup/view/kdd-cup-2010-student-performance-evaluation/Data) | Transaksi tutor dan target Correct First Attempt. Kandidat untuk studi prediksi interaksi. Periksa ketentuan distribusi DataShop dan dokumentasi setiap subset sebelum menggunakannya. |

Paket `data/uci-student-mat-minimal.csv` adalah adaptasi dataset Cortez. Atribusi, kolom asli yang dipakai, perubahan target, hash, dan distribusi ada di `artifacts/uci-grade-report.json`. Dataset ASSISTments dan KDD belum diunduh, sehingga statistik distribusi, missingness, dan lisensi redistribusi subsetnya masih perlu diaudit. Dataset publik ini dan benchmark solver memiliki target yang berbeda dari diagnosis empat label.

## Matriks literatur awal

| Sumber | Kontribusi | Penerapan atau batas |
|---|---|---|
| [Corbett & Anderson, Knowledge Tracing](https://doi.org/10.1007/BF01099821) | Model perubahan penguasaan keterampilan sepanjang waktu. | Motivasi untuk fitur riwayat dan protokol longitudinal. |
| [Heffernan & Heffernan, The ASSISTments Ecosystem](https://doi.org/10.1007/s40593-014-0024-x) | Infrastruktur tutor dan penelitian berbasis aktivitas. | Dasar audit data tugas, percobaan, dan provenance. |
| [Cortez, Student Performance](https://doi.org/10.24432/C5TG7T) | Dataset dan eksperimen performa pendidikan. | Eksperimen pendamping untuk target ambang nilai G3. |
| [Pedregosa dkk., scikit-learn](https://jmlr.org/papers/v12/pedregosa11a.html) | Perangkat evaluasi dan pembelajaran mesin klasik. | Baseline, model klasik, split, dan metrik. |
| [Havlíček dkk., Supervised learning with quantum enhanced feature spaces](https://arxiv.org/abs/1804.11326) | Kernel kuantum dan klasifikasi variasional. | Membentuk eksperimen kernel, VQC, dan evaluasi biaya. |
| [Schuld & Killoran, Quantum machine learning in feature Hilbert spaces](https://arxiv.org/abs/1803.07128) | Feature map sebagai representasi dalam ruang Hilbert. | Landasan overlap statevector dan kernel. |
| [Schuld dkk., Evaluating analytic gradients on quantum hardware](https://arxiv.org/abs/1811.11184) | Gradien parameter-shift untuk gerbang parametrik. | Digunakan untuk sudut RY pada VQC. |
| [Lundberg & Lee, A Unified Approach to Interpreting Model Predictions](https://arxiv.org/abs/1705.07874) | Atribusi fitur SHAP. | Referensi pembanding untuk sensitivitas ablation yang lebih sederhana. |
| [IBM Quantum, Qiskit Statevector](https://quantum.cloud.ibm.com/docs/en/api/qiskit/2.0/qiskit.quantum_info.Statevector) | API referensi statevector dan probabilitas. | Implementasi dan uji simulator ideal. |

## Rencana validasi lapangan

Definisikan rubrik per indikator bersama guru. Dapatkan izin penelitian dan persetujuan yang diperlukan. Lakukan pelabelan ganda tanpa melihat prediksi dan ukur kesepakatan penilai. Pisahkan siswa dan kelas atau sekolah dalam rencana validasi. Ukur validitas isi, kepekaan terhadap kelompok yang berbeda, beban kerja guru, dan perubahan hasil belajar dalam evaluasi terpisah. Catat kesalahan dan telaah sebagai mekanisme perbaikan instrumen, dengan audit perubahan model dan dataset.
