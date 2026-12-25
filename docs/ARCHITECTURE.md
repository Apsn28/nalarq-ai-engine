# Arsitektur NalarQ

React/TypeScript menampilkan ruang kerja berdasarkan peran. Vite membangun berkas frontend dan menggunakan proxy API untuk pengembangan. FastAPI melayani frontend produksi dan REST API dari asal yang sama. SQLAlchemy menggunakan parameter kueri, sesi per permintaan, dan transaksi untuk operasi terkait. Alembic menjalankan migrasi eksplisit.

```mermaid
flowchart LR
    UI["React Bahasa Indonesia"] --> API["FastAPI /api"]
    API --> DB["SQLite atau PostgreSQL"]
    API --> SYM["AST terbatas + SymPy"]
    API --> DX["Ekstraksi bukti + inferensi"]
    DX --> MOD["Model lokal tersimpan"]
    API --> LAB["Pipeline eksperimen"]
    LAB --> Q["Qiskit + ansatz NumPy"]
    LAB --> ML["scikit-learn"]
    LAB --> DB
```

## Model data

```mermaid
erDiagram
    SCHOOLS ||--o{ USERS : menaungi
    SCHOOLS ||--o{ CLASSES : menyelenggarakan
    USERS ||--o{ SESSIONS : memiliki
    USERS ||--o{ CLASSES : mengajar
    CLASSES ||--o{ ENROLLMENTS : mencatat
    USERS ||--o{ ENROLLMENTS : mengikuti
    USERS ||--o{ QUESTIONS : menulis
    QUESTIONS ||--|| ANSWER_KEYS : memiliki
    CLASSES ||--o{ ASSESSMENTS : menerima
    ASSESSMENTS ||--o{ ASSESSMENT_ITEMS : memuat
    QUESTIONS ||--o{ ASSESSMENT_ITEMS : dipakai
    ASSESSMENTS ||--o{ ATTEMPTS : menghasilkan
    USERS ||--o{ ATTEMPTS : mengerjakan
    ATTEMPTS ||--o{ STUDENT_ANSWERS : memuat
    QUESTIONS ||--o{ STUDENT_ANSWERS : dijawab
    ATTEMPTS ||--|| DIAGNOSES : menghasilkan
    ATTEMPTS ||--o{ REVIEWS : ditelaah
    CLASSES ||--o{ BARRIERS : mencatat
    USERS ||--o{ DATASETS : mengelola
    DATASETS o|--o{ EXPERIMENTS : mengacu
    EXPERIMENTS ||--o| MODEL_ARTIFACTS : menyimpan
    USERS ||--o{ BENCHMARKS : menjalankan
    USERS ||--o{ AUDIT_LOGS : tercatat
```

- Entitas, tipe, batas kolom, dan indeks tersedia di `app/db.py` dan `migrations/versions`. SQLite mengaktifkan foreign key pada setiap koneksi. Percobaan unik per asesmen dan siswa. Kelas unik pada kombinasi sekolah, nama, dan periode. Versi dataset unik pada pemilik, nama, dan hash atas data kanonis.
- Rubrik, pilihan, indikator, dan topik berada pada soal. Kunci jawaban bermuatan terpisah. Episode asesmen menyimpan jawaban dan langkah per butir. Telaah dicatat sebagai riwayat dan status terbaru mengendalikan pelepasan hasil.
- Peran tetap tersimpan pada akun dan diperiksa server. Guru mengakses kelas miliknya di sekolahnya. Siswa mengakses kelas melalui keanggotaan dan hasil personal. Peneliti hanya mengakses dataset dan run miliknya, serta artefak awal.
- Impor membakukan kolom, mengganti ID kelompok menjadi alias lokal, dan membuang duplikat identik dalam kelompok. Rekaman tetap berupa data penelitian yang harus dilindungi. Versi model mengikat konfigurasi, hash data, dan versi mesin.
- Pelatihan dan penilaian benchmark bersifat sinkron dengan batas masukan. Jalankan single worker pada aplikasi demo. Jalankan eksperimen besar di proses penelitian terpisah yang punya anggaran komputasi dan data terotorisasi.

## API

Buka `/docs` pada server atau baca skema [OpenAPI](openapi.json). Swagger memuat aset tampilan dari CDN. Dokumen skema JSON tersedia secara lokal di `/api/openapi.json`. UI utama dan proses inferensi memakai aset lokal.

- `/api/login`, `/api/me`, `/api/logout` mengatur sesi. Klien mengirim cookie dan header `Origin` yang terdaftar untuk POST.
- `/api/classes`, `/api/questions`, `/api/assessments`, `/api/attempts` menjalankan alur asesmen dan telaah. Kunci jawaban tersedia untuk guru dalam telaah.
- `/api/maths` memproses `{mode,prompt}`. `/api/benchmarks` menerima 30 soal dan menyimpan jawaban sebelum `/compare` menerima 30 kunci/rubrik.
- `/api/datasets` menerima stream CSV/XLSX berukuran terbatas. `/api/experiments` melatih dan menyimpan laporan; `/{id}/model` mengunduh model hasil pelatihan. ID 0 merujuk eksperimen awal yang disertakan.
