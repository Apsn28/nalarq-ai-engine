# Eksperimen QPU opsional

Simulator lokal menjalankan statevector dan pengukuran multinomial. Tidak ada pekerjaan QPU atau token cloud pada paket ini.

Konfigurasi awal yang bisa direproduksi untuk aktivasi perangkat:

| Parameter | Nilai |
|---|---|
| Qubit logis | 4 |
| Lapisan encoding | 1 |
| Vektor angle (radian) | 0,4; 0,8; 1,2; 1,6 |
| Pengukuran | Semua qubit, 1.024 shots |
| Transpilasi | Optimisasi 1, seed transpilasi 42 |
| Penyedia opsional | IBM Quantum melalui SamplerV2 |

Saat akun dan izin penyedia tersedia, gunakan environment Python terpisah untuk versi Qiskit serta Runtime sesuai [IBM Sampler quickstart](https://quantum.cloud.ibm.com/docs/en/ibm-quantum-compute/get-started-with-sampler). Reproduksi rangkaian RY/RZ/CZ dari `app/research.py::circuit`, tambahkan pengukuran, transpile ke backend yang beroperasi dan memiliki minimal empat qubit, lalu simpan ID job, waktu, layout, versi runtime, konfigurasi mitigasi, shots aktual, dan counts. Gunakan sudut sintetis. Bandingkan distribusi dengan simulator pada rangkaian dan pemetaan yang setara, misalnya dengan total variation distance. Pengiriman, pemantauan job, pengambilan hasil, serta analisis noise khusus perangkat belum terintegrasi.
