# Elite Dangerous Discord Rich Presence (GUI)

Aplikasi desktop Python dengan **GUI `customtkinter`**, **System Tray (`pystray`)**, pembaca log **Journal + `Status.json` real-time**, dukungan **Fleet Carrier**, dan editor template ala **ED Companion**.

## Fitur Utama
- **Live Preview Kartu Discord:** Klik langsung *Top line*, *Second line*, *Big picture*, atau *Small picture* untuk langsung mengedit slot tersebut. Gunakan dropdown **Test Trigger** untuk simulasi aktivitas tanpa membuka game.
- **Pick a Style & Share (Privacy):** 7 preset cepat (*Default, Explorer, Trader, Miner, Combat, Minimal, Private*) + opsi menyembunyikan lokasi, kapal, atau nama Commander.
- **Editor `LINES FOR` per Aktivitas:** Atur *Every activity* sebagai dasar, lalu *override* khusus untuk 14 aktivitas spesifik (termasuk *Docked on a fleet carrier* dan deteksi **Carrier milik sendiri** via `CarrierStats`).
- **Token / Chip Builder + `+ Text`:** Susun teks dari kategori *Where, Ship & You, This Session, Ship Status, Route, Fleet Carrier*, geser urutan dengan `◀/▶`, dan hapus dengan `✕`.
- **Rotating Lines:** Klik **`+ another line (they take turns)`** untuk menampilkan variasi teks bergantian tiap interval update.
- **Default Gambar Kosong (`""`):** Aman dijalankan tanpa upload aset gambar dulu. Begitu Anda upload ke Discord Developer Portal, tinggal isi *asset key*-nya di GUI.
- **System Tray:** Bisa diperkecil ke tray Windows (*Show Window, Start/Stop RPC, Quit*).

---

## 1. Instalasi & Cara Menjalankan

Pastikan **Python 3.10+** sudah terpasang, lalu jalankan di folder proyek ini:

```bash
pip install -r requirements.txt
python main.py
```

---

## 2. Setup Discord Developer Portal

1. Buka [Discord Developer Portal](https://discord.com/developers/applications) → **New Application**.
2. Beri nama aplikasi (misalnya `Elite Dangerous`) — nama ini akan muncul di baris *"Playing ..."* di Discord.
3. Salin **Application ID / Client ID** dari halaman *General Information*.
4. Buka aplikasi ini → tab **Settings** → tempel **Client ID** → klik **Save & Connect**.

### Upload Gambar (Opsional)
Di **Discord Developer Portal → Rich Presence → Art Assets**, upload ikon yang Anda mau. Setelah itu, isi nama *asset key*-nya di tab **Editor** pada slot **Big picture (hover)** atau **Small picture (hover)**.

Saran nama *asset key* yang rapi (bebas Anda sesuaikan):

| Aktivitas / Status | Slot | Saran Asset Key |
| :--- | :--- | :--- |
| Every activity (fallback) | Big | `big_default` |
| Main Menu / Not in game | Big | `big_menu` |
| Docked di stasiun | Big | `big_docked` |
| Docked di Fleet Carrier | Big | `big_carrier` |
| In combat | Big | `big_combat` |
| Being interdicted | Big | `big_interdicted` |
| Jumping (Hyperspace) | Big | `big_jump` |
| Mining | Big | `big_mining` |
| Exploring | Big | `big_explore` |
| On foot (Odyssey) | Big | `big_onfoot` |
| Driving an SRV | Big | `big_srv` |
| Flying a fighter | Big | `big_slf` |
| Landed | Big | `big_landed` |
| Supercruise | Big | `big_supercruise` |
| Normal space | Big | `big_flight` |
| Mode Open / Solo / Private | Small | `small_open`, `small_solo`, `small_private` |

*(Jika sebuah aktivitas dikosongkan gambarnya, aplikasi otomatis fallback ke `every`. Jika keduanya kosong, parameter gambar tidak dikirim ke Discord sehingga tidak ada error.)*

---

## 3. Cara Build ke File `.exe` (Windows)

### Cara Cepat (1 Klik)
Jalankan file:
```cmd
build_exe.bat
```
File executable akan muncul di `dist\ED_Discord_RPC.exe` (lengkap dengan `config.json` di sebelahnya).

### Cara Manual
```cmd
pip install -r requirements.txt
pyinstaller --noconfirm --onefile --windowed ^
  --name "ED_Discord_RPC" ^
  --collect-all customtkinter ^
  --hidden-import pystray._win32 ^
  --hidden-import PIL._tkinter_finder ^
  main.py
```

Jika Anda ingin menambahkan ikon `.ico` custom pada file `.exe`, tambahkan flag `--icon=app_icon.ico` pada perintah PyInstaller di atas.
