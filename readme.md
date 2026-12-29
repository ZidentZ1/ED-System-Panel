# ED System Panel (v1.0.2)

A lightweight Windows companion app for **Elite Dangerous** built with Python and PySide6. It combines live **Discord Rich Presence**, customizable **in-game sound alerts**, and **Fleet Carrier Discord Webhook** jump notices in one clean dark UI.
## Screenshots

### Discord Rich Presence
<p align="left">
<img width="309" height="206" alt="example6" src="https://github.com/user-attachments/assets/7961ddc2-1af4-4756-9f2a-5f718912871d" />
<img width="282" height="188" alt="example7" src="https://github.com/user-attachments/assets/44d454b8-5dd4-4d40-a43c-53064651b72a" />
<img width="302" height="201" alt="example8" src="https://github.com/user-attachments/assets/e0085b69-78e0-4edb-8a7b-c715f5baeccb" />
  </p>

### Fleet Carrier Webhook
<p align="left">
<img width="376" height="564" alt="fcprep" src="https://github.com/user-attachments/assets/8aba4e15-2182-422a-9da6-10d59709a2c0" />
<img width="371" height="495" alt="fcjumped" src="https://github.com/user-attachments/assets/34b9f9a3-8341-4f4e-a03a-f4cc1dfe8876" />
</p>

## What's New in v1.0.2
- **Instant carrier ownership:** Scans your last 15 journal logs silently once on launch so your personal Fleet Carrier name, callsign, and fuel show up right away without opening Carrier Management first.
- **Squadron Carrier isolation:** `CarrierType: SquadronCarrier` events are kept separate and silent so opening or fueling a Squadron Carrier never overwrites your personal Fleet Carrier or spams your webhook.
- **Surface mining & Exobiology:** Added two dedicated activities with separate Art Asset keys:
  - **Surface mining** (`big_surface_mining`) — triggers on raw `MaterialCollected` events (60s hold timer, takes priority over Driving an SRV).
  - **Exobiology** (`big_exobio`) — triggers on `ScanOrganic` events (90s hold timer, takes priority over On foot / SRV).
- **Improved journal auto-detection:** Automatically detects relocated `Saved Games` folders (registry `User Shell Folders`), `OneDrive\Saved Games`, and recovers automatically if a saved `journal_dir` doesn't exist on your PC.
- **Flexible installer:** `ED_System_Panel_Setup_v1.0.2.exe` now lets you pick any drive or partition (`C:\`, `D:\`, `E:\`, etc.).

## Installation & Quick Setup
- **Windows Installer (recommended):** Download **`ED_System_Panel_Setup_v1.0.2.exe`** from [Releases](../../releases/latest), run it, choose any drive/folder, and launch from the Start Menu or Desktop shortcut. Existing `config.json` files are never overwritten on upgrade.
- **Portable ZIP (`EDSP.zip`):** Extract the `.exe`, `assets/`, `sounds/`, and default `config.json` anywhere and launch directly. A default `config.json` with pre-filled Art Asset keys and the built-in Discord App ID is included for first-time setup — if you're updating an existing folder, skip overwriting your existing `config.json` to keep your personal settings.

All user configuration lives in `config.json` inside the app's executable directory.

*(If Windows SmartScreen pops up, click **More info → Run anyway** — the exe isn't code-signed.)*

## First Launch
1. Open **Settings → Health Check** and click **Re-check** to verify `Journal`, `Status.json`, `assets/`, and `Game Running`.
2. Click **Start RPC** — you're live (Discord desktop app required with **Activity Privacy** enabled).
3. *(Optional)* Open **Alerts & Events → Carrier Webhook** to paste your Discord webhook URL for Fleet Carrier jump notices.

## Build From Source / Create `Setup.exe`
1. Install **Python 3.10+** (check **Add Python to PATH**) and free **[Inno Setup 6](https://jrsoftware.org/isdl.php)**.
2. Extract the source zip and run:
   - **`build_exe.bat`** to compile `dist\ED_System_Panel.exe`
   - **`build_installer.bat`** to compile `installer_out\ED_System_Panel_Setup_v1.0.2.exe`

*(Or push a `v*` tag to GitHub and `.github/workflows/release.yml` builds and attaches both `.exe` files automatically.)*
