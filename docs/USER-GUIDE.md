# Panduan penggunaan

| Peran | Alur |
|---|---|
| Administrator | Buat sekolah dan akun. Kaitkan guru dan siswa ke sekolah yang sama. Gunakan Log audit untuk aktivitas terbaru dan filter nama pada daftar akun. |
| Guru | Buat kelas dan masukkan nama pengguna siswa dari sekolah sendiri. Tambahkan butir dari Bank soal dengan kunci dan rubrik. Tugaskan asesmen ke kelas. Di Riwayat & telaah, buka pengerjaan, ubah penilaian butir bila perlu, lalu pilih keputusan telaah. |
| Siswa | Buka tes, tulis jawaban dan langkah, lalu kirim sekali. Lihat catatan telaah dan latihan yang disetujui. Isi laporan hambatan per kelas. |
| Peneliti | Unduh dataset templat dari Dataset. Impor CSV/XLSX dengan keterangan sumber. Di Eksperimen model, pilih versi dataset, qubit, lapisan, dan seed. Unduh laporan dan model. Simulator kuantum menampilkan rangkaian, distribusi dan sampel pengukuran. |

## Penilaian matematika

Soal ekspresi dinilai berdasarkan kesetaraan simbolik, soal pilihan ganda berdasarkan opsi benar, dan soal uraian diperiksa guru. Masukkan perkalian dengan `*`; variabel yang dipakai adalah `x`. Saat guru mengubah nilai, sistem menghitung indikasi ulang dan menangguhkan rekomendasi hingga ada telaah berikutnya. Untuk merevisi saran, pilih **Bagikan catatan revisi** dan ketik latihan yang ingin disampaikan melalui catatan.

Ruang matematika mendukung aritmetika eksak, ekspansi polinom, persamaan linear/kuadrat real, fungsi numerik yang terdaftar, dan turunan/integral polinom. Contoh: `3/4+1/8`, `x^2-5*x+6=0`, `6*x^2+2*x`. Operasi dan domain di luar tata bahasa menghasilkan penjelasan cakupan.

## Benchmark 30 soal

Siapkan soal dan kunci di dokumen terpisah. Pilih **Benchmark 30 soal**. Tempel tepat 30 baris berformat `mode | pernyataan`. Mode tersedia adalah `ekspresi`, `persamaan`, `turunan`, dan `integral`. Gunakan **Jalankan benchmark** terlebih dahulu. Setelah jawaban tersimpan, masukkan kunci, rubrik, catatan, dan skor langkah 0–2. Untuk beberapa akar, gunakan koma. Untuk himpunan solusi kosong, masukkan `∅`. Gunakan **Bandingkan dengan kunci** untuk menyimpan hasil.

`data/benchmark-sample.json` berisi 30 soal uji teknis. Dalam penelitian guru, gunakan set yang dibuat dan dinilai guru serta simpan versi instrumen dan tanggal pengujian.
