Implementasi dan Evaluasi Prototipe Sistem Pendukung Keputusan Mobilitas Koridor Pendidikan Tinggi Jatinangor Berbasis AHP–TOPSIS dengan Pembanding SAW

| 1st M. Abdan Nur Falah *Departemen Ilmu Komputer* *Universitas Padjadjaran* *Sumedang, Indonesia* abdan24001@mail.unpad.ac.id | 2nd Risyam Muhammad Iesqillah *Departemen Ilmu Komputer* *Universitas Padjadjaran* *Sumedang, Indonesia* risyam24001@mail.unpad.ac.id | 3rd Fathan Ariiq Rasbi Yalis *Departemen Ilmu Komputer* *Universitas Padjadjaran* *Sumedang, Indonesia* fathan24002@mail.unpad.ac.id | 4th Muhammad Rafif Widyadhana *Departemen Ilmu Komputer* *Universitas Padjadjaran* *Sumedang, Indonesia* mrafif24001@mail.unpad.ac.id | 5th Syamil Azzimul Bashry *Departemen Ilmu Komputer* *Universitas Padjadjaran* *Sumedang, Indonesia* syamil24004@mail.unpad.ac.id |
| :---: | :---: | :---: | :---: | :---: |

***Abstrak—*****Prototipe sistem pendukung keputusan (DSS) ini menerapkan model konseptual dari studi UTS untuk membandingkan paket intervensi mobilitas di koridor pendidikan tinggi Jatinangor. Dasbor lokal berbasis Python, NumPy, dan Streamlit menggunakan Analytic Hierarchy Process (AHP) untuk pembobotan, Technique for Order Preference by Similarity to Ideal Solution (TOPSIS) untuk pemeringkatan utama, dan Simple Additive Weighting (SAW) sebagai pembanding. Evaluasi memakai lima alternatif, tujuh kriteria, matriks kinerja sintetis UTS, serta empat skenario bobot. Prototipe mereproduksi 25 skor dan peringkat acuan pada empat desimal, dengan rasio konsistensi AHP aproksimasi 0,0059. Pada skenario dasar, paket terpadu A5 unggul dengan koefisien TOPSIS 0,8665. Pada skenario biaya, TOPSIS mengutamakan trotoar dan penyeberangan inklusif A2 (0,6138), sementara SAW tetap mengutamakan A5 (0,8500). Pemindaian bobot biaya dan contoh peta 12 simpul memperlihatkan bagaimana perubahan asumsi memengaruhi hasil. Cakupan evaluasi adalah reproduksibilitas perhitungan dan fungsi prototipe pada masukan sintetis. Validasi lapangan diperlukan untuk menilai kelayakan paket bagi koridor.**

***Kata Kunci—*****decision support system, MCDM, AHP, TOPSIS, SAW, mobilitas perkotaan, analisis sensitivitas.**

# I. PENDAHULUAN

## *A. Latar Belakang*

Koridor Jalan Raya Jatinangor menghubungkan kawasan pendidikan tinggi di sekitar Unpad, ITB Kampus Jatinangor, IPDN, dan Ikopin. Penataan titik antar-jemput, fasilitas penyeberangan, arus kendaraan, dan angkutan pengumpan menuntut pertimbangan serentak atas keselamatan, aksesibilitas, biaya, dan koordinasi antar-lembaga.

Studi UTS \[1\] memetakan 15 artikel Scopus periode 2021–2026 melalui scoping review berbasis PRISMA-ScR. Hasilnya dirumuskan menjadi model konseptual dengan lima paket (A1–A5), tujuh kriteria (C1–C7), dan ilustrasi hitung sintetis. Tabel II–VI serta persamaan pada Bagian IV.C studi tersebut menjadi dasar penerapan dan uji regresi prototipe ini.

Faiboun dkk. \[2\] menyusun kerangka pendukung keputusan untuk perencanaan angkutan umum perkotaan. Ventura dkk. \[3\] membandingkan beberapa metode pemeringkatan dengan bobot berbasis preferensi warga, sedangkan Elorduy dan Pino \[4\] memadukan AHP dengan empat metode untuk memprioritaskan intervensi aksesibilitas halte. Studi persimpangan dan zona sekolah \[5\], \[6\] juga memperlihatkan cara menggabungkan simulasi lalu lintas dengan analisis multikriteria.

## *B. Celah Implementasi*

Model UTS mendokumentasikan perhitungan dalam tabel dan persamaan. Implementasi interaktif diperlukan untuk meninjau masukan serta menelusuri perubahan hasil akibat penyesuaian bobot atau kinerja.

AHP \[7\] menghasilkan bobot dari perbandingan berpasangan dan menyediakan ukuran konsistensi. TOPSIS \[8\] menilai jarak dari profil ideal dan anti-ideal, sedangkan SAW \[8\] menjumlahkan rasio kinerja berbobot. Kedua aturan memperjelas pengaruh pemilihan metode dengan masukan yang sama. Definisi, kode, dan kasus uji tersedia di repositori \[9\].

## *C. Pertanyaan Penelitian dan Kontribusi*

**RQ1.** Seberapa dekat skor dan peringkat prototipe dengan hasil acuan UTS?

**RQ2.** Bagaimana TOPSIS dan SAW memeringkat A1–A5 pada matriks kinerja sintetis?

**RQ3.** Bagaimana peringkat berubah ketika bobot kriteria atau asumsi kinerja diubah?

**RQ4.** Bagaimana prototipe menyajikan prioritas koridor dan simpul serta menyimpan konfigurasi simulasi?

Kontribusi studi ini mencakup prototipe yang dapat dijalankan, verifikasi numerik terhadap acuan UTS, dan evaluasi sensitivitas deterministik. Prototipe menampilkan konsekuensi pemilihan bobot dan metode secara langsung, sehingga pengguna dapat menelusuri alasan di balik perubahan peringkat.

# II. METODOLOGI

## *A. Desain Penelitian*

Studi ini menyalin model UTS ke CSV, memverifikasi hasil hitung terhadap acuan, lalu menguji skenario S0–S3 dan memetakan 12 simpul dengan data ilustratif. Evaluasi direproduksi pada commit 3222b94 \[9\].

## *B. Arsitektur dan Implementasi Sistem*

Gbr. 1 menunjukkan alur dari validasi CSV hingga visualisasi. NumPy menghitung bobot dan peringkat untuk skenario aktif. Streamlit menyajikan editor dan hasil, sementara PyDeck merender peta dengan ubin CARTO. JSON versi 1 menyimpan profil simulasi \[9\].

| Masukan CSV: alternatif, kinerja, AHP, dan simpul |
| :---: |
| ↓  Validasi bentuk, arah kriteria, dan rentang nilai |
| ↓  Bobot AHP dan skenario S0–S3 |
| ↓  Skor dan peringkat TOPSIS serta SAW |
| ↓  Tabel hasil, grafik perbandingan, dan peta |
| ↳  Simpan atau muat konfigurasi profil JSON |
| ↓  Interpretasi dan diskusi oleh pengguna |

Gbr. 1\. Alur prototipe DSS dari masukan hingga keluaran serta penyimpanan konfigurasi.

## *C. Verifikasi Perangkat Lunak*

Regresi menggunakan 20 skor TOPSIS (S0–S3) dan lima skor SAW (S0) dari Tabel V–VI \[1\], yang tersimpan di expected\_rankings.csv \[9\]. Skor harus cocok hingga empat desimal dan peringkat harus identik. Selisih dihitung terhadap angka acuan yang telah dibulatkan. Pengujian mencakup pula AHP, validasi, skor seri, dan alur Streamlit AppTest.

## *D. Alternatif, Kriteria, dan Sumber Data*

A1–A5 berturut-turut mencakup penataan titik henti dan antar-jemput, trotoar dan penyeberangan inklusif, rekayasa arus dan sinyal, angkutan pengumpan dan parkir komunal, serta gabungan bertahap A1–A4. A0 mendeskripsikan kondisi tanpa intervensi sebagai pembanding konseptual. Tabel I merangkum ketujuh kriteria.

TABEL I  
KRITERIA, ARAH PREFERENSI, DAN SATUAN

| Kode | Kriteria (arah) | Satuan dan domain |
| :---: | ----- | ----- |
| C1 | Rata-rata tundaan (biaya) | Detik/kendaraan, \> 0 |
| C2 | Antrean maksimum (biaya) | Meter, \> 0 |
| C3 | Kelayakan berjalan kaki (manfaat) | Indeks 0–100, minimal satu nilai positif |
| C4 | Risiko konflik penyeberangan (biaya) | Skor 1–5, termasuk pecahan |
| C5 | Akses/keterandalan feeder (manfaat) | Indeks 0–100, minimal satu nilai positif |
| C6 | Beban biaya CAPEX–OPEX (biaya) | Skor 1–5, termasuk pecahan |
| C7 | Keselarasan antar-lembaga (manfaat) | Skor 1–5, termasuk pecahan |

## *E. Pembobotan AHP*

Matriks perbandingan AHP 7 × 7 berasal dari Bagian IV.C \[1\]. Nilai 0,333 pada matriks acuan dipertahankan. Setiap kolom dinormalisasi, lalu rata-rata baris menghasilkan bobot wᵢ untuk n kriteria sebagaimana (1). Perbandingan yang diubah di dasbor memperbarui pasangan resiprokalnya secara otomatis.

*wi \= (1/n) Σj \[aij / Σk akj\]*     (1)

Nilai eigen maksimum diaproksimasi dari rasio antara hasil perkalian matriks A dengan vektor w dan komponen w, sebagaimana (2).

*λmaks ≈ (1/n) Σi \[(Aw)i / wi\]*     (2)

*CI \= (λmaks − n)/(n − 1),   CR \= CI/RI*     (3)

Untuk tujuh kriteria, indeks acak (RI) bernilai 1,32. Dasbor menampilkan peringatan ketika CR aproksimasi mencapai 0,10 atau lebih. Hasil dasar merepresentasikan konsistensi internal matriks sintetis. Interpretasi preferensi pemangku kepentingan memerlukan elisitasi terpisah.

## *F. Pemeringkatan*

TOPSIS \[8\] menormalisasi kolom kinerja secara vektor dan menerapkan bobot aktif. Elemen x pada baris i dan kolom j menyatakan kinerja alternatif i untuk kriteria j. Penjumlahan pada penyebut (4) mencakup semua alternatif.

*rij \= xij / √(Σk xkj2),   vij \= wj rij*     (4)

Solusi ideal positif mengambil maksimum untuk kriteria manfaat dan minimum untuk kriteria biaya. Solusi ideal negatif memakai arah sebaliknya. D⁺ dan D⁻ adalah jarak Euklides terhadap kedua solusi ideal. Jika keduanya nol, kode menetapkan skor netral 0,5.

*CCi \= Di− / (Di\+ \+ Di−)*     (5)

SAW \[8\] membagi nilai setiap manfaat dengan maksimum kolom. Untuk biaya, minimum kolom dibagi dengan nilai alternatif. Penjumlahan tertimbang atas nilai hasil normalisasi z menghasilkan Vᵢ.

*Vi \= Σj wj zij*     (6)

Skor diurutkan menurun pada presisi penuh. Selisih paling besar 10⁻¹² diperlakukan sebagai seri dengan urutan seperti 1, 1, 3\. Pembandingan kedua metode menggunakan urutan alternatif dan korelasi peringkat Spearman (ρ) pada S0.

## *G. Analisis Sensitivitas*

1) S0 memakai bobot AHP. S1 menetapkan C6 \= 0,25 dan C7 \= 0,05 untuk menguji tekanan biaya. S2 menetapkan C1 \= 0,40 untuk menekankan kelancaran arus. S3 menetapkan C3 \= C4 \= 0,30 untuk menekankan kondisi pejalan kaki. Setiap preset menskalakan bobot lain secara proporsional dari S0 hingga total bobot kembali satu.

2) Uji satu faktor memindai bobot C6 dari 0 sampai 1 dengan langkah 0,001. Proporsi relatif enam bobot lain mengikuti S0. Biseksi di sekitar interval pergantian memperkirakan ambang perubahan alternatif teratas TOPSIS.

3) Uji perubahan kinerja menggunakan S1 dan menurunkan skor beban biaya A5 dari 5 menjadi 1\. Nilai C6 pada paket lain dan semua kriteria lain mengikuti matriks acuan. Uji ini menunjukkan perubahan akibat satu masukan pada bobot yang sudah ditetapkan.

4) Pemindaian bobot, preset, dan uji satu sel adalah eksperimen deterministik. Proporsi kemenangan pada skenario yang diuji belum memberikan estimasi peluang di lapangan.

## *H. Pengujian Fungsi dan Pemetaan*

Pengujian fungsi memeriksa pergantian S0 ke S1, masukan yang ditolak, reset, perubahan perbandingan AHP, kriteria tambahan, dan alur profil JSON. Peta diuji dengan 12 titik berkoordinat WGS 84, skor kondisi ilustratif 1–5, serta dua mode tampilan. Evaluasi dibatasi pada perilaku perangkat lunak. Pengukuran kebergunaan oleh pengguna melalui System Usability Scale (SUS) berada pada tahap validasi lanjutan.

# III. HASIL DAN PEMBAHASAN

## *A. Verifikasi Perangkat Lunak (RQ1)*

Dua puluh skor TOPSIS dan lima skor SAW beserta seluruh peringkat cocok dengan acuan pada empat desimal (25/25). Selisih maksimum sebelum pembulatan sebesar 0,00004964, pada skor TOPSIS A3 di S0. Estimasi λmaks \= 7,04644765 menghasilkan CR \= 0,00586460. Tabel II menunjukkan contoh selisih terhadap hasil UTS yang ditampilkan hingga empat desimal.

TABEL II  
REPRODUKSI SKOR DAN CR TERHADAP ACUAN UTS

| Besaran | Acuan UTS | Prototipe | Selisih mutlak |
| ----- | :---: | :---: | :---: |
| CR AHP | 0,0059 | 0,005865 | 0,000035 |
| TOPSIS A5 (S0) | 0,8665 | 0,866528 | 0,000028 |
| TOPSIS A2 (S1) | 0,6138 | 0,613814 | 0,000014 |
| SAW A5 (S0) | 0,9639 | 0,963871 | 0,000029 |

## *B. Hasil Implementasi Sistem*

Dasbor menyediakan editor 35 sel kinerja, penyuntingan perbandingan C1–C7, tambahan kriteria C8–C15, dan pilihan skenario S0–S3. Validasi menunjukkan sel atau kriteria yang bermasalah dan menyembunyikan pemeringkatan jika masukan kinerja tidak sah. Tabel menampilkan bobot, CR, skor, dan peringkat, sementara grafik membandingkan TOPSIS pada S0 dan skenario aktif dengan matriks yang sedang ditampilkan. Gbr. 2 menampilkan contoh hasil TOPSIS pada S1. Reset mengembalikan matriks acuan dan S0.

Profil JSON mencatat skenario, nilai kinerja, kriteria tambahan, perbandingan berpasangan, dan kondisi simpul. Impor profil memulihkan masukan simulasi sehingga hasil dapat dihitung ulang. Data CSV acuan tetap menjadi dasar reset.

![Gbr. 2](img/gbr2-topsis-s1.png)

Gbr. 2\. Keluaran TOPSIS pada dasbor ketika skenario biaya S1 aktif.

## *C. Matriks Kinerja Sintetis*

Tabel III menyalin matriks kinerja Tabel IV UTS \[1\]. C1 dan C2 memakai satuan fisik, C3 dan C5 memakai indeks, dan C4, C6, serta C7 memakai skala 1–5. Satuan tersebut mendefinisikan cara pembacaan angka sintetis. Sebagai contoh, C6 \= 5 pada A5 menyatakan beban biaya relatif tertinggi dalam ilustrasi. Tanda pisah pada A0 menunjukkan kinerja yang belum tersedia.

TABEL III  
MATRIKS KINERJA SINTETIS ACUAN UTS

| Alt. | C1 | C2 | C3 | C4 | C5 | C6 | C7 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| A0 | — | — | — | — | — | — | — |
| A1 | 68,5 | 185 | 52 | 3,2 | 65 | 2 | 4 |
| A2 | 78,0 | 210 | 88 | 1,8 | 45 | 3 | 4 |
| A3 | 52,4 | 120 | 48 | 3,5 | 50 | 3 | 3 |
| A4 | 62,0 | 160 | 60 | 2,4 | 85 | 4 | 2 |
| A5 | 44,8 | 95 | 92 | 1,2 | 90 | 5 | 5 |

## *D. Bobot Dasar dan Skenario*

Pada S0, C4 (risiko konflik penyeberangan) berbobot paling besar, yaitu 0,3031. C6 (beban biaya) dan C7 (keselarasan antar-lembaga) sama-sama berbobot 0,0602. Tabel IV menunjukkan bagaimana bobot berubah pada tiga skenario. Jumlah bobot dihitung pada presisi penuh sebelum penyajian empat desimal.

TABEL IV  
BOBOT KRITERIA PADA SKENARIO S0–S3

| Kriteria | S0 | S1 | S2 | S3 | Arah |
| :---: | :---: | :---: | :---: | :---: | :---: |
| C1 | 0,1837 | 0,1462 | 0,4000 | 0,1432 | Biaya |
| C2 | 0,1045 | 0,0832 | 0,0768 | 0,0815 | Biaya |
| C3 | 0,1837 | 0,1462 | 0,1350 | 0,3000 | Manfaat |
| C4 | 0,3031 | 0,2412 | 0,2228 | 0,3000 | Biaya |
| C5 | 0,1045 | 0,0832 | 0,0768 | 0,0815 | Manfaat |
| C6 | 0,0602 | 0,2500 | 0,0443 | 0,0469 | Biaya |
| C7 | 0,0602 | 0,0500 | 0,0443 | 0,0469 | Manfaat |
| Jumlah | 1,0000 | 1,0000 | 1,0000 | 1,0000 | — |

## *E. Peringkat Alternatif pada S0 (RQ2)*

Pada S0, kedua metode mengurutkan A5, A2, dan A4 pada tiga posisi pertama (Tabel V). A5 mengungguli A2 sebesar 0,2754 pada TOPSIS dan 0,2927 pada SAW. A3 menempati urutan keempat pada TOPSIS, sedangkan A1 menempati urutan keempat pada SAW dengan selisih sekitar 0,0013 terhadap A3. Korelasi peringkat Spearman adalah ρ \= 0,90 untuk lima alternatif. Kesepakatan pada tiga pilihan teratas berlaku pada konfigurasi dasar yang diuji.

TABEL V  
PERINGKAT TOPSIS DAN SAW PADA SKENARIO S0

| Alt. | CC TOPSIS | Posisi | V SAW | Posisi |
| :---: | :---: | :---: | :---: | :---: |
| A0 | — | — | — | — |
| A1 | 0,2314 | 5 | 0,5752 | 4 |
| A2 | 0,5911 | 2 | 0,6712 | 2 |
| A3 | 0,2532 | 4 | 0,5739 | 5 |
| A4 | 0,4585 | 3 | 0,6191 | 3 |
| A5 | 0,8665 | 1 | 0,9639 | 1 |

## *F. Sensitivitas dan Ketahanan (RQ3)*

TOPSIS menempatkan A5 di urutan pertama pada S0 (0,8665), S2 (0,8939), dan S3 (0,8976). Pada S1, A2 unggul dengan 0,6138, selisih 0,0591 dari A5. Perhitungan SAW tambahan pada S1–S3 tetap menempatkan A5 di urutan pertama, termasuk pada S1 dengan 0,8500. Hasil ini menunjukkan pengaruh penekanan biaya sekaligus perbedaan respons kedua metode terhadap normalisasi dan agregasi.

Pada pemindaian terpisah (Gbr. 3), pemimpin TOPSIS berubah dari A5 ke A2 di sekitar w₆ \= 0,2120, kemudian dari A2 ke A1 di sekitar w₆ \= 0,3758. Nilai ambang itu berlaku saat proporsi enam bobot lain dipertahankan. Preset S1 menetapkan C6 dan C7 sekaligus. Pada pengujian nilai kinerja, mengubah C6 A5 dari 5 ke 1 dengan bobot S1 membuat A5 kembali unggul dengan skor TOPSIS 1,0000 karena nilainya mencapai profil ideal pada seluruh kriteria dalam matriks uji.

![Gbr. 3](img/gbr3-pemindaian-bobot-c6.png)

Gbr. 3\. Skor TOPSIS menurut bobot biaya C6. Garis vertikal menunjukkan ambang pergantian paket teratas.

## *G. Peta dan Uji Fungsi (RQ4)*

Mode Koridor menautkan paket teratas TOPSIS dengan simpul yang relevan. Mode Per Titik menghitung urgensi 0–100 dari rata-rata kemacetan dan gangguan antar-jemput (bobot C1 \+ C2), konflik penyeberangan (C4), dan kesenjangan layanan pengumpan (C5). Bobot ketiga komponen dinormalisasi ulang. Paket per titik dipilih berdasarkan masalah dominan. A5 dipilih jika sedikitnya dua masalah berskor 4 atau lebih dan kompleksitas di bawah 4\. Skor TOPSIS koridor memecahkan seri antar paket terkait.

Pada S0, N8 (Halte Unpad) berada di urutan pertama dengan urgensi 86,87 dan paket A3 karena kemacetan memiliki skor masalah tertinggi. N5 (Halte ITB) berada di urutan kedua dengan urgensi 81,87 dan paket A5. Angka urgensi ini berasal dari isian contoh dalam CSV kondisi simpul. Sebanyak 201 pengujian otomatis pada commit yang dianalisis lulus, termasuk pengujian regresi, validasi, peta, alur profil, dan reset \[9\].

## *H. Pembahasan Umum dan Keterbatasan*

TOPSIS mengukur kedekatan terhadap profil ideal dan anti-ideal, sedangkan SAW mengagregasi rasio kinerja. Perbedaan urutan pada S1 memberi alasan untuk membawa kedua keluaran ke pembahasan prioritas. Praktik membandingkan metode juga digunakan dalam studi transportasi \[3\], \[4\]. Pada Jatinangor, pembobotan dan kinerja masih perlu diukur bersama instansi serta pengguna koridor.

Tafsir hasil dibatasi oleh kinerja dan bobot sintetis, asumsi bahwa jarak antarskor 1–5 dapat diperlakukan setara, serta kemungkinan keterkaitan antara kriteria seperti tundaan dan antrean. Penilaian lapangan memerlukan pengukuran kondisi A0, rubrik yang dapat diterapkan konsisten untuk C3–C7, dan estimasi dampak setiap paket pada periode yang setara. Data tersebut juga diperlukan untuk menilai ketidakpastian kinerja dan menguji apakah prioritas tetap bertahan.

# IV. KESIMPULAN

Prototipe AHP–TOPSIS dengan pembanding SAW mereproduksi 25 skor acuan UTS sampai empat desimal dengan peringkat identik dan selisih maksimum kurang dari 0,00005. Pada data sintetis, A5 unggul pada S0, S2, dan S3 menurut TOPSIS. Pada S1, TOPSIS mengutamakan A2, sementara SAW tetap mengutamakan A5. Pemindaian bobot dan uji satu sel memperlihatkan besarnya pengaruh asumsi biaya terhadap urutan. Dasbor menyediakan peta koridor, ilustrasi prioritas simpul, dan profil yang dapat dimuat ulang untuk menelusuri konfigurasi simulasi.

Studi ini memverifikasi implementasi dan menunjukkan prioritas pada skenario yang ditentukan. Penggunaan untuk keputusan koridor memerlukan pengukuran A0, estimasi dampak paket, elisitasi bobot dari aktor terkait, dan uji kebergunaan bersama calon pengguna.

# DEKLARASI PENGGUNAAN GENERATIVE AI

ChatGPT (OpenAI) digunakan untuk membantu penyusunan serta penyuntingan naskah, termasuk penyajian hasil pengujian dari repositori. Penulis bertanggung jawab atas sumber, isi, dan interpretasi dalam naskah ini.

# DAFTAR PUSTAKA

\[1\] M. A. N. Falah, R. M. Iesqillah, F. A. R. Yalis, M. R. Widyadhana, dan S. A. Bashry, “Smart Mobility Decision Support System for Higher Education Urban Corridors: A PRISMA-ScR Scoping Review and Conceptual MCDM Formulation for Jatinangor,” makalah UTS mata kuliah Decision Support System, Universitas Padjadjaran, 2026, Bagian IV dan Tabel II–VI.

\[2\] N. Faiboun, P. Klungboonkrong, R. Udomsri, dan S. Jaensirisak, “Empowering urban public transport planning process for medium-sized cities in developing countries: Innovative decision support framework for sustainability,” Sustainability, vol. 16, no. 11, art. 4731, 2024, doi: [10.3390/su16114731](https://www.mdpi.com/2071-1050/16/11/4731).

\[3\] R. Ventura, M. Carra, dan B. Barabino, “Citizen-based decision support for sustainable public transport system selection: Evidence from Vietnam,” J. Urban Mobility, vol. 10, art. 100247, 2026, doi: [10.1016/j.urbmob.2026.100247](https://doi.org/10.1016/j.urbmob.2026.100247).

\[4\] J. L. Elorduy dan Y. Pino, “A hybrid AHP–MCDM model for prioritising accessibility interventions in urban mobility nodes: Application to Segovia (Spain),” Urban Sci., vol. 10, no. 1, art. 53, 2026, doi: [10.3390/urbansci10010053](https://www.mdpi.com/2413-8851/10/1/53).

\[5\] K. D. Alemdar, A. Tortum, O. Kaya, dan A. Atalay, “Interdisciplinary evaluation of intersection performances—A microsimulation-based MCDA,” Sustainability, vol. 13, no. 4, art. 1859, 2021, doi: [10.3390/su13041859](https://www.mdpi.com/2071-1050/13/4/1859).

\[6\] G. M. Magableh dan A. A. Mumani, “Simulation based-MCDM approach for evaluating traffic solutions,” Promet—Traffic Transp., vol. 34, no. 1, pp. 117–133, 2022, doi: [10.7307/ptt.v34i1.3842](https://hrcak.srce.hr/en/file/397969).

\[7\] T. L. Saaty, The Analytic Hierarchy Process. New York, NY, AS: McGraw-Hill, 1980\.

\[8\] C.-L. Hwang dan K. Yoon, Multiple Attribute Decision Making: Methods and Applications. Berlin, Jerman: Springer-Verlag, 1981, doi: [10.1007/978-3-642-48318-9](https://link.springer.com/book/10.1007/978-3-642-48318-9).

\[9\] Tim DSS Mobilitas Jatinangor, “Jatinangor Mobility Decision Support System,” repositori kode GitHub, commit 3222b94, 5 Desember 2026\. \[Daring\]. [Repositori, dataset, dan fixture uji](https://github.com/FathanARY/jatinangor-mobility-dss/tree/3222b94c01a1056e313ee88757e5f78dff66d9f9).
