# Elite Dangerous Discord Rich Presence (GUI)

A Python desktop application featuring a `customtkinter` GUI, a Windows system tray, real-time Elite Dangerous Journal and `Status.json` monitoring, Fleet Carrier support, and an ED Companion-style template editor.

## Key Features

- **Live Discord Card Preview:** Click *Top line*, *Second line*, *Big picture*, or *Small picture* to edit each slot directly. Use the **Test Trigger** dropdown to simulate activities without launching the game.
- **Pick a Style & Share (Privacy):** Choose from seven quick presets: *Default, Explorer, Trader, Miner, Combat, Minimal,* and *Private*. You can also hide your location, ship, or Commander name.
- **Activity-Specific LINES FOR Editor:** Set *Every activity* as the default, then create overrides for 14 specific activities. This includes *Docked on a fleet carrier* and detection of your own Fleet Carrier through `CarrierStats`.
- **Token / Chip Builder + `+ Text`:** Build text from the *Where, Ship & You, This Session, Ship Status, Route,* and *Fleet Carrier* categories. Reorder items with `◀/▶` or remove them with `✕`.
- **Rotating Lines:** Select **`+ another line (they take turns)`** to rotate between text variations at each update interval.
- **Empty Image Defaults (`""`):** The application works without uploaded image assets. After uploading assets to the Discord Developer Portal, enter their asset keys in the GUI.
- **System Tray:** Minimize the application to the Windows system tray. Available actions include *Show Window, Start/Stop RPC,* and *Quit*.
<img width="240" height="228" alt="example1" src="https://github.com/user-attachments/assets/884bc8cd-d196-404a-97ad-ec2edc739a90" />
<img width="265" height="158" alt="example2" src="https://github.com/user-attachments/assets/28e5048b-9792-446b-9d88-7c50836c3ac5" />
<img width="267" height="133" alt="example3" src="https://github.com/user-attachments/assets/c4bbf1ab-07b3-4f52-972c-6074d7b18e62" />
<img width="1920" height="1011" alt="example4" src="https://github.com/user-attachments/assets/8d176539-f1a5-43e8-9ab2-8a2e164d2402" />
<img width="475" height="541" alt="example5" src="https://github.com/user-attachments/assets/84e81337-93c0-48d1-a222-8b985725feba" />

---

## 1. Installation and Launch

Make sure Python 3.10 or later is installed. Then run these commands from the project folder:

```bash
pip install -r requirements.txt
python main.py
```

---

## 2. Discord Developer Portal Setup

1. Open the [Discord Developer Portal](https://discord.com/developers/applications) and select **New Application**.
2. Enter an application name, such as `Elite Dangerous`. Discord displays this name in the *Playing ...* status.
3. Copy the **Application ID / Client ID** from the **General Information** page.
4. Open this application, go to **Settings**, paste the **Client ID**, then select **Save & Connect**.

### Uploading Images (Optional)

In the **Discord Developer Portal**, open **Rich Presence → Art Assets** and upload your images. Then enter each image's asset key in the GUI's **Editor** tab, under **Big picture (hover)** or **Small picture (hover)**.

Suggested asset keys:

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

If an activity has no image assigned, the application automatically falls back to the `every` asset. If both image fields are empty, the application omits the image parameters when communicating with Discord, preventing errors.

---

## 3. Building the Windows Executable

### Quick Build (One Click)

Run:

```cmd
build_exe.bat
```

The executable will be created at `dist\\ED_Discord_RPC.exe`, with `config.json` alongside it.

### Manual Build

```cmd
pip install -r requirements.txt
pyinstaller --noconfirm --onefile --windowed ^
  --name "ED_Discord_RPC" ^
  --collect-all customtkinter ^
  --hidden-import pystray._win32 ^
  --hidden-import PIL._tkinter_finder ^
  main.py
```

To add a custom `.ico` icon to the executable, add the `--icon=app_icon.ico` option to the PyInstaller command above.
