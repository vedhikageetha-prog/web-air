"""Local automatic draft recovery without touching original user documents."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from core.settings_manager import default_app_data_dir


@dataclass
class DraftData:
    """Recovered local draft payload."""

    text: str
    file_path: str | None
    cursor_position: int
    updated_at: str


class AutosaveManager:
    """Saves and restores temporary recovery drafts in local app storage."""

    def __init__(self, storage_dir: Path | None = None) -> None:
        self.storage_dir = storage_dir or (default_app_data_dir() / "drafts")
        self.draft_file = self.storage_dir / "recovery_draft.json"

    def save_draft(
        self,
        text: str,
        file_path: Path | str | None,
        cursor_position: int = 0,
    ) -> bool:
        """Persist a local recovery draft. Never modifies the target user document."""
        if not text and file_path is None:
            self.clear_draft()
            return True

        payload = {
            "text": text,
            "file_path": str(file_path) if file_path is not None else None,
            "cursor_position": max(0, int(cursor_position)),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

        try:
            self.storage_dir.mkdir(parents=True, exist_ok=True)
            tmp_path = self.draft_file.with_suffix(".json.tmp")
            tmp_path.write_text(
                json.dumps(payload, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            os.replace(tmp_path, self.draft_file)
            return True
        except OSError:
            return False

    def load_draft(self) -> DraftData | None:
        """Load a recovery draft if one exists and is valid."""
        if not self.draft_file.exists():
            return None

        try:
            raw = json.loads(self.draft_file.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            return None

        if not isinstance(raw, dict):
            return None

        text = raw.get("text")
        if not isinstance(text, str):
            return None

        file_path = raw.get("file_path")
        if file_path is not None and not isinstance(file_path, str):
            file_path = None

        cursor_pos = raw.get("cursor_position", 0)
        if not isinstance(cursor_pos, int) or isinstance(cursor_pos, bool) or cursor_pos < 0:
            cursor_pos = 0

        updated_at = raw.get("updated_at", "")
        if not isinstance(updated_at, str):
            updated_at = ""

        if not text and file_path is None:
            return None

        return DraftData(
            text=text,
            file_path=file_path,
            cursor_position=cursor_pos,
            updated_at=updated_at,
        )

    def clear_draft(self) -> None:
        """Remove the stored recovery draft after an explicit save or discard."""
        try:
            self.draft_file.unlink(missing_ok=True)
        except OSError:
            pass
