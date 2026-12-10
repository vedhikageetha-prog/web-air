# Web-Air (AirType Studio) — Finger Air Typing & Touchable Pad

A local-first and GitHub Pages-ready **finger air typing**, **touchable pad**, and **notepad** web application powered by browser-side **MediaPipe Hands** and an optional **Python Flask** local file backend.

## Live Web App (GitHub Pages)
Open the GitHub Pages site (`https://vedhikageetha-prog.github.io/web-air/`) in Chrome or Edge over HTTPS:
- **Webcam Hand Tracking**: Click **Enable camera**, point your index finger to steer the reticle across the virtual keyboard and emojis, and **pinch** thumb + index (or switch to **⏱ Hold** mode) to type.
- **Touchable Pad**: Tap or slide your finger directly across the keys/emojis, or glide inside the **Touchable Finger Pad** below the keys and tap to type.
- **Browser Workspace**: Notes automatically persist in browser `localStorage` and can be exported as `.txt`.

## Run Locally with Python (Optional File Persistence)
When running locally via Flask, notes save as real UTF-8 JSON files inside `SavedNotes/`.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```
Then open `http://127.0.0.1:5000` in Chrome or Edge.

## Tests
```powershell
node tests/test_gesture_engine.js
python -m pytest -v
```
