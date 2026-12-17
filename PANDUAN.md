# Panduan produksi harian Nusantara Lampau

Satu video sejarah Nusantara per hari, gaya animasi grafis (motion graphics), narasi suara Gemini, gratis.
Rencana konten lengkap (topik, aturan, contoh naskah): Claude Doc https://claude.ai/artifact/WGknwRFPAMcJA1g4Ee8FWh

## Alat (folder `tools/`)
- `tts.py naskah.txt narasi.wav [suara] [model]` : narasi Gemini TTS (default suara Charon, model gemini-3.8-flash-tts).
  Kirim HANYA teks naskah (tanpa instruksi gaya; model membacakan semua teks yang dikirim). Key dari env `GEMINI_API_KEY`.
- `music.py music.wav DURASI t1,t2,...` : musik latar orisinal (pad + pukulan drum di detik pergantian adegan). Bebas hak cipta.
- `render.py spec.json keluaran.mp4` : render video 1080x1920 30fps. `STILLS=2,10,20 python3 render.py spec.json st` menulis PNG untuk dicek.
  Butuh `pip install --break-system-packages cairocffi`. Font Poppins & Lora sudah ada di sistem.
- `logo.png` : logo Nusantara Lampau (salin ke folder kerja video).

## Format spec.json (lihat `contoh/spec-puputan-badung.json`)
- `topic` (label atas), `audio`, `music`, `duration` (= durasi narasi + 0.8 dtk), `scenes`, `subs`.
- `scenes`: `{t0, bg, elements}`. bg: maroon, red, navy, brown, gold, night. Adegan ganti mengikuti kalimat narasi.
- Elemen (muncul pada detik `at`, posisi `y` = garis dasar teks / pusat ikon):
  - `title` {text, highlight?, size} teks putih, kata `highlight` disorot emas
  - `big` {text, size} judul besar emas (tahun, nama peristiwa)
  - `italic` {text, size, rgb?} kalimat miring serif
  - `card` {title, sub?, light?, h, tsize} kartu keterangan
  - `timeline` {rows:[{date,text,at}]} baris tanggal (maks 4 baris)
  - `icon` {name: crown|ship|letter|temple|cannon|torch, scale}
  - `people` {n, march?, fade_at?, crown?} barisan figur TANPA WAJAH (untuk tokoh/rakyat)
  - `logo` {src:"logo.png", size}
- `subs`: [[mulai, selesai, "teks"]] 3-6 kata per potong, ejaan benar, diambil dari waktu kata (faster-whisper word_timestamps).

## Area aman (jangan dilanggar)
Konten antara y=380 dan y=1110. Subtitle otomatis di y~1190. Label atas y=300. Lebar teks dibungkus otomatis.
Jangan menaruh elemen di bawah y=1120 (tertutup caption/tombol Instagram).

## Aturan isi
- Fakta wajib dicek ke minimal 2 sumber tepercaya (WebSearch/WebFetch). Hal yang diperdebatkan: "menurut catatan..." / "diperkirakan...". Legenda: "Menurut legenda...".
- Tidak ada wajah tokoh sejarah (pakai `people`/ikon), tidak ada darah/jenazah, simbol suci dihormati, tidak ada topik SARA yang memecah.
- Durasi utama 60-90 dtk (150-220 kata). Kisah panjang dibuat berseri "Part 1/Part 2" (judul + label topik memuat "Part N").
- Kira-kira 1 dari 3 video ditutup dengan pertanyaan ke penonton ("Kisah lampau apa lagi yang mau kalian dengar? Tulis di komentar."), lainnya "Ikuti Nusantara Lampau untuk kisah berikutnya."

## Penyimpanan
- Video final: `videos/YYYY-MM-DD-slug.mp4` (link publik raw.githubusercontent.com dipakai Instagram).
- Riwayat: `data/riwayat.json` (tambahkan satu entri per video; `youtube: null` = belum diunggah ke YouTube).
