# AirType Studio — Finger Air Typing & Touchable Pad

A local-first gesture keyboard, touchable pad, and notepad built with Python (Flask) and browser-side MediaPipe Hands.

## Run It
1. Ensure Python 3.9+ is installed.
2. Open a terminal in `airtype_studio`.
3. Create and activate the virtual environment:
   - Windows:
     ```powershell
     python -m venv --system-site-packages .venv
     .\.venv\Scripts\Activate.ps1
     ```
   - macOS/Linux:
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```
4. Install dependencies (if not already installed):
   ```powershell
   pip install -r requirements.txt
   ```
5. Start the app:
   ```powershell
   python app.py
   ```
6. Open `http://127.0.0.1:5000` in Chrome or Edge.

## Input Modes
- **Finger Air Typing (Webcam)**: Click **Enable camera**, point your index finger to glide the reticle directly over any key or quick emoji on the pad, then **pinch** thumb + index to type (or switch to **Hold to type** dwell mode).
- **Direct Touchable Pad**: Tap or slide your finger directly across the virtual keys and quick emojis; lifting your finger activates the highlighted key without stealing editor cursor focus.
- **Finger Trackpad Surface**: Glide your finger inside the **Touchable Finger Pad** below the keys to steer the reticle across the keyboard and tap/release to type.
- **Physical Keyboard**: Type directly in the note editor anytime.

## Notes
- Notes are stored locally as UTF-8 JSON files in `SavedNotes/` beside `app.py` and can be exported as `.txt`.
- Camera processing runs strictly in-browser; video frames are never uploaded or saved.
- Webcam access requires `http://127.0.0.1:5000` (`localhost`) or HTTPS, and MediaPipe Hands loads from CDN on first camera start.
