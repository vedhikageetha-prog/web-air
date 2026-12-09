"""Active document metadata and dirty-state tracking."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class DocumentState:
    """Tracks current document file association, name, encoding, and dirty status."""

    file_path: Path | None = None
    is_modified: bool = False
    untitled_title: str = "Untitled.txt"
    encoding: str = "UTF-8"
    format_name: str = "TXT"

    @property
    def display_name(self) -> str:
        """Return filename if backed by disk, otherwise Untitled.txt."""
        return self.file_path.name if self.file_path is not None else self.untitled_title

    @property
    def format_badge(self) -> str:
        """Return compact format string for status bar."""
        return f"{self.encoding} • {self.format_name}"


class DocumentManager:
    """Coordinates document lifecycle transitions."""

    def __init__(self) -> None:
        self.state = DocumentState()

    def new_document(self) -> DocumentState:
        """Reset state for a fresh untitled document."""
        self.state = DocumentState()
        return self.state

    def mark_opened(self, path: Path) -> DocumentState:
        """Update state after opening an existing document."""
        self.state = DocumentState(
            file_path=path,
            is_modified=False,
        )
        return self.state

    def mark_saved(self, path: Path) -> DocumentState:
        """Update state after saving to path."""
        self.state.file_path = path
        self.state.is_modified = False
        return self.state

    def set_modified(self, modified: bool) -> DocumentState:
        """Set dirty state flag."""
        self.state.is_modified = modified
        return self.state
