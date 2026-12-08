# Luna for Fakiah 💜🐾

A cozy, pastel-purple pixel-art virtual cat that lives right on your Windows desktop — keeping you company while you code, study, or work, with gentle motivation, break & hydration reminders, and unlockable pixel accessories.

---

## ✨ Features

- **Kawaii Pixel-Art Animated Cat**: Programmatically generated 32×32 pixel-art sprites (zero external assets needed) with **idle, walking, sleeping, eating, happy, and sad** animations.
- **Frameless & Transparent Floating Window**: Sits softly on your desktop with **Always-on-Top** (toggleable anytime).
- **Drag & Drop + Autonomous Wandering**: Drag Luna anywhere on your screen, or let her wander around within your screen boundaries.
- **Cozy Interactions**:
  - **Left-click**: Give Luna a headpat 💜
  - **Double-click**: Open Luna's minimalist **Care Card** (Hunger, Happiness, Energy & quick care buttons)
  - **Right-click**: Rounded pastel context menu (Feed, Pet, Play, Sleep/Wake, Care Card, Wardrobe, Settings, Pause, Hide, Quit)
- **Motivational Speech Bubbles**: Friendly bilingual encouragement (*"You got this! 💜"*, *"Jangan stress sangat tau!"*, *"Minum air dulu!"*, *"Rehat kejap, human!"*, and more).
- **Configurable Break & Hydration Reminders**: Set your own minute intervals in Settings; Luna will pop up a cozy reminder bubble (or a system tray notification if hidden).
- **Unlockable Pixel Accessories**: Care for your cat to automatically unlock and wear:
  - 🎀 Pastel Ribbon (3 interactions)
  - 🌸 Lavender Blossom (6 interactions)
  - 👓 Cozy Glasses (10 interactions)
  - 🧙 Starlight Hat (15 interactions)
  - 👑 Royal Crown (22 interactions)
- **Customizable Pet Name**: Rename your companion anytime.
- **Automatic Local JSON Saving**: Progress, stats, unlocked accessories, settings, and desktop position are automatically saved to `%LOCALAPPDATA%\LunaForFakiah\lunapet_save.json`.
- **System Tray Integration**: Hide Luna to the tray, pause animations, toggle Always-on-Top, or summon her back with a click.
- **Optional Launch on Windows Startup**: Toggleable right inside Settings.

### 🎓 Internship Survival Mode
- **Internship Countdown**: Days remaining until your configurable internship end date.
- **Salary / Allowance Countdown**: Days remaining until your monthly allowance payment date.
- **Work Timer + Overtime Detection**: Start, Pause, and Finish your workday — if you work past your configured daily hours, Luna pops up funny casual Malay-English overtime alerts (*"Eh dah lebih jam kerja ni! Balik la human, esok sambung! 😭💜"*).
- **Pomodoro Mode (25 / 5)**: 25-minute focus sessions and 5-minute breaks with cute transition messages.
- **Daily Mood Tracker**: Log how you're surviving each day (`Thriving`, `Okay`, `Sleepy`, `Stressed`, `Bug Crisis`) for supportive replies.
- **Stress Relief Hearts**: Clicking or petting Luna releases animated floating pastel-purple pixel hearts.
- **Survival Streak & Mini Achievements**: Build your daily work streak and unlock badges like **Bug Slayer**, **Deadline Survivor**, **Database Warrior**, **Intern Legend**, **Stress Buster**, and **Overtime Warrior** — 100% locally in JSON!

---

## 🛠️ Installation & Running from Source (Windows)

### Prerequisites
- Windows 10 or Windows 11
- Python 3.10+ (tested on Python 3.13)

### Setup Steps (PowerShell)

```powershell
# 1. Navigate to the LunaPet folder
cd D:\antigravity\scratch\LunaPet

# 2. Create a virtual environment
py -m venv .venv

# 3. Activate the virtual environment
.\.venv\Scripts\Activate.ps1

# 4. Install dependencies
pip install -r requirements.txt

# 5. Run LunaPet!
python main.py
```

> **Tip:** To launch without a console window in the background, run `pythonw main.py`.

---

## 🧪 Running Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

---

## 📦 Packaging into a Windows Executable (`.exe`) with PyInstaller

You can bundle LunaPet into a standalone single-file `.exe` that runs without requiring Python installed:

```powershell
# 1. Activate your virtual environment
.\.venv\Scripts\Activate.ps1

# 2. Install PyInstaller
pip install pyinstaller

# 3. Build the standalone windowed executable (no terminal popup)
pyinstaller --noconfirm --onefile --windowed --add-data "assets;assets" --name LunaPet main.py
```

Your executable will be created at:
```
dist\LunaForFakiah.exe
```

You can double-click `dist\LunaForFakiah.exe` to run it anywhere on Windows, and the **Launch on Windows startup** toggle in Settings will automatically register `LunaForFakiah.exe` in your Windows user startup registry!

---

## 📁 Project Structure

```text
LunaPet/
├── main.py                  # Application entry point
├── requirements.txt         # Python dependencies
├── README.md                # Documentation & packaging guide
├── lunapet/
│   ├── __init__.py
│   ├── constants.py         # Pastel color palette, speech bubbles, accessory catalog
│   ├── storage.py           # Local JSON persistence with graceful fallback
│   ├── pet_state.py         # Pet stats, mood logic, unlocks, auto-save
│   ├── sprites.py           # Programmatic 32x32 kawaii pixel-art sprite engine
│   ├── speech_bubble.py     # Floating pastel speech bubble with fade animation
│   ├── pet_window.py        # Main floating transparent desktop cat window
│   ├── ui_dialogs.py        # Care Card, Wardrobe, and Settings pastel popups
│   ├── tray.py              # System tray icon & quick menu
│   └── startup.py           # Windows HKCU Run registry helper
└── tests/
    ├── test_mvp.py          # MVP verification tests
    └── test_full.py         # Full feature test suite
```

## Focus, mood and tasks

Open **Focus Mode**, **Mood Tracker** or **My Tasks** from Luna's right-click menu or from the system tray. Focus Mode and the Internship panel show the same Pomodoro session. The Focus Mode popup can change the focus and break lengths and enable transition sounds.

The monthly mood calendar highlights days with saved entries. Select a highlighted date to read or edit that day's mood and note. In My Tasks, select **New** to start another entry, **Save** to keep it, or **Done / Undo** to toggle completion. The optional deadline is stored with the task.

Luna uses the original artwork in `assets/luna_base.png`. Walk, Eat and Sleep each use four illustrated frames in `assets/animations/luna-poses.png`. Other states animate the original illustration with transforms, props or effects.

Run `create-shortcuts.ps1` after building if you want Desktop and Start Menu shortcuts that point to the executable in `dist`.

A little purple companion for your everyday journey.

Made with ♡ by Fakiah.
