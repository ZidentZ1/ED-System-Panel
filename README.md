# ED System Panel

<p align="center">
  <strong>Discord Rich Presence</strong><br>
  <img width="250" alt="Discord Rich Presence showing Supercruise in LP 532-63" src="screenshots/example6.png" />
  <img width="250" alt="Discord Rich Presence showing Jumping to Weywoth with fuel hover tooltip" src="screenshots/example7.png" />
  <img width="250" alt="Discord Rich Presence showing Landed in Weywoth" src="screenshots/example8.png" />
</p>

<p align="center">
  <strong>Fleet Carrier Jump Webhooks</strong><br>
  <img width="320" alt="Fleet Carrier webhook showing Frame Shift Drive charging before jump" src="screenshots/fcprep.png" />
  &nbsp;&nbsp;
  <img width="320" alt="Fleet Carrier webhook showing arrival confirmed after jump" src="screenshots/fcjumped.png" />
</p>

<p align="center">
  A standalone Windows companion app for <strong>Elite Dangerous</strong> built with Python and <strong>PySide6</strong>.<br>
  Real-time Discord Rich Presence, tiered sound and Windows Toast alerts, Fleet Carrier jump webhooks, and built-in health checks.
</p>

---

## Download & Install

Grab the latest build from the **Releases** page on this repository:

* **Portable ZIP:** `EDSP.zip` — Extract the `.exe`, `assets/`, and `sounds/` folder anywhere and launch directly. `config.json` is intentionally excluded so updates won't overwrite your settings.

> All user configuration lives in `config.json` inside the app's executable directory.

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
