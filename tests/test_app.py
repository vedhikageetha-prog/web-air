from __future__ import annotations

import json
from pathlib import Path
import sys

import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import app as airtype_app  # noqa: E402


@pytest.fixture
def client(tmp_path: Path, monkeypatch):
    save_dir = tmp_path / "SavedNotes"
    save_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(airtype_app, "SAVE_DIR", save_dir)
    airtype_app.app.config["TESTING"] = True
    with airtype_app.app.test_client() as test_client:
        yield test_client, save_dir


def test_index_renders_air_pad_and_touchable_surface(client) -> None:
    test_client, _ = client
    res = test_client.get("/")
    assert res.status_code == 200
    html = res.get_data(as_text=True)
    for required_id in (
        'id="airPad"',
        'id="padOverlay"',
        'id="fingerTrackpad"',
        'id="trackpadSurface"',
        'id="modePinchBtn"',
        'id="modeDwellBtn"',
        'id="cameraHudState"',
        'id="pinchMeterFill"',
        'id="aimedKeyBadge"',
        'id="mirrorToggleBtn"',
        'id="soundToggleBtn"',
        'static/gesture_engine.js',
    ):
        assert required_id in html


def test_notes_crud_and_txt_export(client) -> None:
    test_client, save_dir = client

    # Reject non-JSON payload cleanly
    bad = test_client.post("/api/notes", data="not json", content_type="text/plain")
    assert bad.status_code == 400

    # Create note with Unicode/emoji
    res = test_client.post(
        "/api/notes",
        json={"title": "Air Note ✨", "content": "Typed in the air 🚀"},
    )
    assert res.status_code == 200
    created = res.get_json()
    note_id = created["id"]
    assert (save_dir / f"{note_id}.json").is_file()

    # List & read back
    listed = test_client.get("/api/notes").get_json()
    assert len(listed) == 1
    assert listed[0]["title"] == "Air Note ✨"

    fetched = test_client.get(f"/api/notes/{note_id}").get_json()
    assert fetched["content"] == "Typed in the air 🚀"

    # Export as .txt
    exported = test_client.get(f"/api/notes/{note_id}/export")
    assert exported.status_code == 200
    assert "Typed in the air 🚀" in exported.get_data(as_text=True)

    # Delete
    deleted = test_client.delete(f"/api/notes/{note_id}")
    assert deleted.status_code == 200
    assert not (save_dir / f"{note_id}.json").exists()


def test_invalid_ids_and_traversal_rejected(client) -> None:
    test_client, _ = client
    assert test_client.get("/api/notes/../../app").status_code in (400, 404)
    assert test_client.post("/api/notes", json={"id": "../evil", "content": "x"}).status_code == 400
    assert test_client.get("/files/../../app.py").status_code == 404
