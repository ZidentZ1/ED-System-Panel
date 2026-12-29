# ED System Panel (v1.0.1)

A lightweight Windows companion app for **Elite Dangerous** built with Python and PySide6. It combines live **Discord Rich Presence**, customizable **in-game sound alerts**, and **Fleet Carrier Discord Webhook** jump notices in one clean dark UI.

## What's New in v1.0.1
- **Pre-filled `config.json` included with the installer** — fresh installs now come ready out of the box (no more retyping Art Asset keys manually). Existing user configs are preserved on upgrade.
- **Built-in Discord Application Client ID** (`1586645491549077637`) pre-configured so first-time users can click **Start RPC** right away.
- **Cleaned up default Art Assets** — `small_ed` is now kept only on **Every activity** alongside `big_default`; **Multicrew / Telepresence** image keys are cleared by default; **Wing** (`small_wing`) and **Crew** (`small_crew`) status overrides remain intact.
- **Quick Controls default to active** — **Mute Sounds** and **Pause Webhook** now start **OFF** by default.
- Fixed auto-detect fallback when `journal_dir` is empty in a shipped `config.json`.

## Quick Setup (Recommended — Installer)
1. Download **`ED_System_Panel_Setup_v1.0.1.exe`** from [Releases](../../releases/latest).
2. Run the installer *(if Windows SmartScreen appears, click **More info → Run anyway**)*.
3. Launch **ED System Panel**.
4. Open **Settings → Health Check** and click **Re-check** to confirm your `Journal` and `Status.json` folder were auto-detected.
5. Click **Start RPC** — you're live.

*(Optional)* Open **Alerts & Events → Carrier Webhook** to paste your Discord webhook URL if you want Fleet Carrier jump notifications.

## Build From Source / Create `Setup.exe`
1. Install **Python 3.10+** (check **Add Python to PATH**) and free **[Inno Setup 6](https://jrsoftware.org/isdl.php)**.
2. Extract the source zip and run:
   - **`build_exe.bat`** to compile `dist\ED_System_Panel.exe`
   - **`build_installer.bat`** to compile `installer_out\ED_System_Panel_Setup_v1.0.1.exe`

*(Or push a `v*` tag to GitHub and `.github/workflows/release.yml` builds and attaches both `.exe` files automatically.)*
