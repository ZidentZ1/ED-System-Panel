# Elite Dangerous System Panel

A lightweight Windows desktop app that reads your Elite Dangerous Journal and `Status.json` in real time, then shows what you're up to on Discord — including Fleet Carrier support. Built with Python and `customtkinter`, it sits quietly in your Windows system tray while you fly.

## Screenshots
### Discord Rich Presence

<img width="309" height="206" alt="example6" src="https://github.com/user-attachments/assets/34737e96-fdce-4646-918f-c7dbd5d35a26" />
<img width="282" height="188" alt="example7" src="https://github.com/user-attachments/assets/9bc2af52-34c6-4e61-9f23-1d4d2ea2c948" />
<img width="302" height="201" alt="example8" src="https://github.com/user-attachments/assets/56867104-bb0d-4adb-8e7a-9cdb29b17173" />

### Rich Presence Editor

<img width="640" alt="example4" src="https://github.com/user-attachments/assets/2f39af0e-d80e-449f-9f30-c0aa7ebae8a4" />

### Fleet Carrier Jump to Discord Webhooks

<img width="376" height="564" alt="fcprep" src="https://github.com/user-attachments/assets/a2d5b188-d61c-43a6-b253-ac1c445c37d3" />
<img width="371" height="495" alt="fcjumped" src="https://github.com/user-attachments/assets/39e5dedb-5c1c-41ac-9a07-7a6345151040" />

---

## Quick Start (Pre-Built App)

If you just want to run the app without touching Python:

1. Grab the latest pre-built release (`ED_Discord_RPC.exe` and its folder) from the **Releases** page on this repository.
2. Extract it somewhere convenient and launch `ED_Discord_RPC.exe`.
3. Follow the Discord setup steps below so it can connect to your profile.

---

## Discord Setup (Client ID & Optional Art)

Because this is a standalone open-source tool, it uses your own Discord application ID. That lets you control what shows up in your *Playing ...* line and use your own custom art if you want.

1. Head to the [Discord Developer Portal](https://discord.com/developers/applications) and click **New Application**.
2. Give it a name (e.g., `Elite Dangerous`) — this is the title Discord displays after *Playing*.
3. Open **General Information** and copy your **Application ID / Client ID**.
4. In this app, go to **Settings**, paste that **Client ID**, and click **Save & Connect**.

That's enough to get live text status working right away — images are completely optional.

### Adding Custom Images (Optional)

If you want pictures on your Discord card:

1. In your Discord Developer Portal app, go to **Rich Presence → Art Assets** and upload your images.
2. Back in the app's **Editor** tab, type each image's asset key into **Big picture (hover)** or **Small picture (hover)**.

Here are the suggested key names you can use:

| Activity / Status | Slot | Suggested Asset Key |
| :--- | :--- | :--- |
| Every activity (fallback) | Big | `big_default` |
| Main Menu / Not in game | Big | `big_menu` |
| Docked at a station | Big | `big_docked` |
| Docked at a Fleet Carrier | Big | `big_carrier` |
| In combat | Big | `big_combat` |
| Being interdicted | Big | `big_interdicted` |
| Hyperspace jump | Big | `big_jump` |
| Mining | Big | `big_mining` |
| Exploring | Big | `big_explore` |
| On foot (Odyssey) | Big | `big_onfoot` |
| Driving an SRV | Big | `big_srv` |
| Flying a fighter | Big | `big_slf` |
| Landed | Big | `big_landed` |
| Supercruise | Big | `big_supercruise` |
| Normal space | Big | `big_flight` |
| Open / Solo / Private Group mode | Small | `small_open`, `small_solo`, `small_private` |

If an activity doesn't have an image key set, it automatically falls back to your `every` asset. And if both image fields are left blank (`""`), the app skips sending image fields to Discord so nothing throws an error.

---

## What It Can Do

- **Click-to-Edit Live Card Preview:** Click *Top line*, *Second line*, *Big picture*, or *Small picture* directly on the Discord preview card to edit what goes in each slot. Use the **Test Trigger** dropdown to preview activities without firing up the game.
- **Presets & Privacy Controls:** Pick from 7 quick styles — *Default, Explorer, Trader, Miner, Combat, Minimal,* and *Private* — and hide your location, ship, or Commander name whenever you want to keep things quiet.
- **Per-Activity `LINES FOR` Overrides:** Set a default layout under *Every activity*, then override it for 14 specific activities. This includes *Docked on a fleet carrier* plus detection for your own Fleet Carrier via `CarrierStats`.
- **Token / Chip Builder + `+ Text`:** Assemble custom lines using chips from *Where, Ship & You, This Session, Ship Status, Route,* and *Fleet Carrier*, plus plain text. Shuffle pieces around with `◀/▶` or drop them with `✕`.
- **Rotating Lines:** Hit **`+ another line (they take turns)`** to cycle through multiple line variations on each update interval.
- **Works Out of the Box Without Images:** Empty image defaults (`""`) mean you can run text-only first and upload art later whenever you feel like it.
- **Windows System Tray:** Minimize it out of the way and control it right from the tray menu: *Show Window, Start/Stop RPC,* and *Quit*.

---

<details>
<summary><strong>Running from Source & Building the .exe (Optional)</strong></summary>

Prefer running the Python code directly or compiling your own executable? Make sure you have **Python 3.10 or later** installed.

### Run from Source

From the project folder:

```bash
pip install -r requirements.txt
python main.py
```

### Build the Windows Executable

**Quick build (one click):**

```cmd
build_exe.bat
```

This creates `dist\ED_Discord_RPC.exe` with `config.json` right next to it.

**Manual build:**

```cmd
pip install -r requirements.txt
pyinstaller --noconfirm --onefile --windowed ^
  --name "ED_Discord_RPC" ^
  --collect-all customtkinter ^
  --hidden-import pystray._win32 ^
  --hidden-import PIL._tkinter_finder ^
  main.py
```

Want a custom icon on the `.exe`? Just add `--icon=app_icon.ico` to the PyInstaller command above.

</details>
