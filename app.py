from __future__ import annotations

from datetime import datetime
import json
import os
from pathlib import Path
import re
import tempfile
import uuid

from flask import Flask, Response, abort, jsonify, render_template, request, send_from_directory
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent
SAVE_DIR = BASE_DIR / "SavedNotes"
SAVE_DIR.mkdir(exist_ok=True)
NOTE_ID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$|^[0-9a-f-]{8,64}$", re.IGNORECASE)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024


def _validated_note_id(note_id: str) -> str:
    cleaned = (note_id or "").strip()
    if not cleaned or not NOTE_ID_RE.match(cleaned):
        abort(400)
    return cleaned


def note_path(note_id: str) -> Path:
    cleaned = _validated_note_id(note_id)
    path = (SAVE_DIR / f"{cleaned}.json").resolve()
    if path.parent != SAVE_DIR.resolve() or not path.is_file():
        abort(404)
    return path


def _atomic_write_json(target: Path, payload: dict) -> None:
    SAVE_DIR.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{target.stem}_", suffix=".tmp", dir=str(SAVE_DIR))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(payload, ensure_ascii=False, indent=2))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, target)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/notes")
def list_notes():
    notes = []
    for path in SAVE_DIR.glob("*.json"):
        try:
            item = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(item, dict):
                continue
            notes.append({
                "id": path.stem,
                "title": str(item.get("title", "Untitled note"))[:100] or "Untitled note",
                "updated": str(item.get("updated", "")),
            })
        except (OSError, json.JSONDecodeError):
            continue
    notes.sort(key=lambda n: n["updated"], reverse=True)
    return jsonify(notes)


@app.post("/api/notes")
def save_note():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Request body must be valid JSON."), 400

    title = str(data.get("title", "Untitled note")).strip()[:100] or "Untitled note"
    content = str(data.get("content", ""))[:100000]
    raw_id = data.get("id")
    note_id = str(raw_id).strip() if raw_id else str(uuid.uuid4())
    if not NOTE_ID_RE.match(note_id):
        return jsonify(error="Invalid note ID"), 400

    target = (SAVE_DIR / f"{note_id}.json").resolve()
    if target.parent != SAVE_DIR.resolve():
        return jsonify(error="Invalid note path"), 400

    now = datetime.now().astimezone().isoformat(timespec="seconds")
    payload = {"id": note_id, "title": title, "content": content, "updated": now}
    try:
        _atomic_write_json(target, payload)
    except OSError as exc:
        return jsonify(error=f"Could not save note: {exc}"), 500

    return jsonify({"ok": True, "id": note_id, "title": title, "updated": now})


@app.get("/api/notes/<note_id>")
def get_note(note_id: str):
    path = note_path(note_id)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return jsonify(error="Note file is unreadable or corrupted."), 500
    return jsonify(data)


@app.get("/api/notes/<note_id>/export")
def export_note_txt(note_id: str):
    path = note_path(note_id)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return jsonify(error="Note file is unreadable or corrupted."), 500
    title = str(data.get("title", "note")).strip() or "note"
    safe_name = secure_filename(title) or "note"
    body = f"{title}\n\n{data.get('content', '')}"
    return Response(
        body,
        mimetype="text/plain; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}.txt"'},
    )


@app.delete("/api/notes/<note_id>")
def delete_note(note_id: str):
    note_path(note_id).unlink()
    return jsonify(ok=True)


@app.get("/files/<path:filename>")
def download_file(filename: str):
    safe = secure_filename(filename)
    if safe != filename or not (SAVE_DIR / safe).is_file():
        abort(404)
    return send_from_directory(SAVE_DIR, safe, as_attachment=True)


if __name__ == "__main__":
    print("\nAirType Studio is running at http://127.0.0.1:5000")
    print(f"Saved notes folder: {SAVE_DIR}\n")
    app.run(host="127.0.0.1", port=5000, debug=False)
