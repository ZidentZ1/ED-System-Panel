# ED System Panel

<p align="center">
  <strong>Discord Rich Presence</strong><br>
<img width="309" height="206" alt="example6" src="https://github.com/user-attachments/assets/065800a3-ab79-4c68-a3c7-9fe068b1b448" />
<img width="282" height="188" alt="example7" src="https://github.com/user-attachments/assets/57edbffa-b054-40b0-976d-b10150cb5074" />
<img width="302" height="201" alt="example8" src="https://github.com/user-attachments/assets/a45107a9-6781-4281-8d04-e29b19252fcf" />
</p>

<p align="center">
  <strong>Fleet Carrier Jump Webhooks</strong><br>
  
<img width="376" height="564" alt="fcprep" src="https://github.com/user-attachments/assets/418484d1-cc1f-4357-8625-4e417155707f" />
<img width="371" height="495" alt="fcjumped" src="https://github.com/user-attachments/assets/9d2af332-c7da-4909-a78c-c93a2a9be375" />
</p>

<p align="center">
  A standalone Windows companion app for <strong>Elite Dangerous</strong> built with Python and <strong>PySide6</strong>.<br>
  Real-time Discord Rich Presence, tiered sound and Windows Toast alerts, Fleet Carrier jump webhooks, and built-in health checks.
</p>

---

## Download & Install

Grab the latest build from the **Releases** page on this repository:

- **Portable ZIP (`EDSP.zip`):** Alternative to `ED_System_Panel_Setup.exe` — extract the `.exe`, `assets/`, `sounds/`, and default `config.json` anywhere and launch directly. A default `config.json` is included so first-time users don't have to set up Art Assets manually; if you're updating, skip overwriting your existing `config.json` to keep your personal settings.

All user configuration lives in `config.json` inside the app's executable directory.

---

## Interface Quick Tour

The top-navigation bar switches between three main tabs and includes quick toggles for **sound** and **webhooks**, plus a dedicated **Quit** button (no tray menu required). The app can also minimize to the system tray while you fly.

| Tab | What it does |
| :--- | :--- |
| **Discord RPC** | Manage Rich Presence lines, art assets, and live game-state detection (including **Wings** and **Multicrew/Telepresence** parsed from your journals). |
| **Alerts & Events** | Set up sound alerts across **Critical**, **Warning**, and **Notification** tiers with per-event volume sliders and **Windows Toast notifications** when audio is muted. |
| **Settings** | Connect your Discord **Client ID**, run **health checks** on game logs and config files, and export or import settings. |

---

## Key Features

* **Live Discord Rich Presence:** Automatically tracks your state across solo flight, **Wings**, and **Multicrew/Telepresence**.
* **Fleet Carrier Webhooks:** Sends jump preparation and arrival notifications to a Discord webhook, backed by an **offline-resilient retry queue** if your connection drops.
* **Tiered Alerts & Windows Toasts:** Separate **Critical**, **Warning**, and **Notification** categories with individual volume sliders and desktop popups.
* **System Health Checks:** Check game log and configuration integrity right inside **Settings**.
* **Safe Config Backups:** Import/export settings easily, with **automatic background backups** to guard against data loss.

---

## Discord Setup

Because ED System Panel runs standalone, connect it with your own Discord application ID. This lets you control the name shown after *Playing ...* and upload custom art.

1. Open the [Discord Developer Portal](https://discord.com/developers/applications) and click **New Application**.
2. Name it (for example, `Elite Dangerous`) — Discord displays this under your *Playing* status.
3. Under **General Information**, copy your **Application ID / Client ID**.
4. Open **ED System Panel → Settings**, paste your **Client ID**, and connect.

### Custom Art Assets (Optional)

In the Discord Developer Portal, open **Rich Presence → Art Assets**, upload your icons, and match the exact asset keys in the **Discord RPC** tab. Leaving image keys empty runs text-only status without errors.

---

<details>
<summary><strong>Running from Source & Building Releases (Optional)</strong></summary>

Requires **Python 3.10 or later**.

### Run from Source

```bash
pip install -r requirements.txt
python main.py
```

### Build the Portable Executable (PyInstaller)

```cmd
build_exe.bat
```

### Build the Windows Installer (Inno Setup)

Uses the included `installer.iss` script:

```cmd
build_installer.bat
```

</details>
