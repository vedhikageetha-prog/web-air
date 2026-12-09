# AirType — Professional Virtual Keyboard & Smart Notepad

AirType is a local-first desktop writing application built with **Python 3.11** and **PySide6**. It combines a distraction-free Notepad workspace with an integrated compact virtual keyboard, categorized Unicode emoji picker, and optional webcam hand-gesture typing powered by **OpenCV** and **MediaPipe**.

## Key Features

- **Primary Smart Notepad Workspace**: Clean multiline editor with customizable font family, font size, proportional line spacing, word wrapping, inline Find & Replace, full UTF-8/Unicode/emoji support, and automatic local draft recovery.
- **Compact Virtual Keyboard**: Responsive 4-row QWERTY & dual-page Number/Symbol keyboard directly beneath the editor (`Shift`, `Caps Lock`, `Ctrl` shortcuts, `Tab`, `Delete`, `Backspace`, `Enter`, `Space`, and arrow navigation) that never steals focus or resets cursor position.
- **Professional Emoji Panel**: On-demand searchable emoji picker with 9 categories, Recently Used, Frequently Used, hover preview, click-to-insert, and webcam gesture selection.
- **Optional Webcam Hand-Gesture Input**: Runs in a background `QThread` using MediaPipe `HandLandmarker` offline. Tracks your index fingertip smoothly onto virtual keys and triggers a single debounced keypress per thumb-index pinch. Works completely without webcam hardware.
- **Themes & Settings**: Light, Dark, and Windows System theme detection, keyboard sizing, gesture sensitivity tuning, and persistent JSON settings.

## Project Structure

```text
AirType/
├── main.py
├── requirements.txt
├── README.md
├── core/
│   ├── autosave_manager.py
│   ├── document_manager.py
│   ├── emoji_data.py
│   ├── file_manager.py
│   ├── keyboard_controller.py
│   └── settings_manager.py
├── webcam/
│   ├── camera_manager.py
│   ├── gesture_controller.py
│   └── hand_tracker.py
├── ui/
│   ├── editor.py
│   ├── emoji_panel.py
│   ├── icons.py
│   ├── main_window.py
│   ├── settings_dialog.py
│   ├── status_bar.py
│   ├── theme_manager.py
│   ├── toolbar.py
│   ├── top_bar.py
│   ├── virtual_keyboard.py
│   └── webcam_preview.py
├── resources/
│   ├── icons/
│   ├── models/
│   └── styles/
└── tests/
    ├── test_editor.py
    ├── test_file_manager.py
    ├── test_keyboard.py
    └── test_webcam_gestures.py
```

## Installation

1. Ensure **Python 3.11+** is installed.
2. Create and activate the virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

3. Install dependencies:

```powershell
pip install -r requirements.txt
```

4. Ensure the offline MediaPipe hand landmark model is present at `resources/models/hand_landmarker.task` (included in the project workspace).

## Running AirType

```powershell
.\.venv\Scripts\python.exe main.py
```

## Running Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```
