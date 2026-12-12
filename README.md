# Dashboard Capaian Perjanjian Kinerja (Streamlit)

Aplikasi monitoring capaian PK Balai Monitor SFR Kendari:
- **Beranda**: ringkasan, grafik capaian bulanan, capaian per indikator, daftar perlu perhatian.
- **Menu per indikator** (IKSK 1.1 s.d. 2.2): grafik, form input laporan bulanan (target, capaian, capaian s/d, realisasi anggaran, keterangan, data dukung, isu/risiko, mitigasi), riwayat, dan ubah data indikator (nama, target, pagu, PIC).
- **Input massal**: unduh template Excel baku, isi, unggah kembali.
- **Cetak nota dinas**: nodin "Monitoring Capaian Kinerja Bulan ..." dalam format Word (.docx), plus rekap Excel.
- **Pengaturan**: capaian kinerja bulanan Janji Kinerja dan cadangan basis data.

## Menjalankan di komputer
```
pip install -r requirements.txt
streamlit run app.py
```
Buka http://localhost:8501. Data disimpan di `data/pk.db` (SQLite). Saat pertama kali dijalankan, aplikasi terisi data Oktober dan November 2026.

## Menjalankan di server kantor
Jalankan perintah yang sama di server, lalu akses `http://<alamat-server>:8501` dari jaringan kantor:
```
streamlit run app.py --server.address 0.0.0.0 --server.port 8501
```

## Kata sandi (opsional)
Isi variabel lingkungan `PK_PASSWORD`, atau buat `.streamlit/secrets.toml` berisi:
```
password = "isi-kata-sandi"
```

## Cadangan
Salin `data/pk.db` secara berkala, atau unduh dari menu Pengaturan.
