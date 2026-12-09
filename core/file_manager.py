"""Safe UTF-8 file operations and friendly error types for AirType."""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path


SUPPORTED_EXTENSIONS = {".txt"}


class FileManagerError(Exception):
    """Base error with user-friendly message for file operations."""


class FileNotFoundCustomError(FileManagerError):
    """Raised when the requested file does not exist."""


class UnsupportedFileFormatError(FileManagerError):
    """Raised when attempting to open a non-TXT or binary/non-UTF-8 file."""


class FilePermissionCustomError(FileManagerError):
    """Raised when OS file permissions prevent reading or writing."""


class FileSaveError(FileManagerError):
    """Raised when writing a document fails."""


@dataclass
class FileReadResult:
    """Result returned when loading a UTF-8 text document."""

    path: Path
    content: str
    encoding: str = "UTF-8"
    is_empty: bool = False


class FileManager:
    """Handles safe local UTF-8 text file reading, writing, and validation."""

    @staticmethod
    def validate_open_path(path: Path) -> None:
        """Verify that path exists, is a regular file, and uses a supported format."""
        if not path.exists():
            raise FileNotFoundCustomError(f"The file '{path.name}' could not be found.")
        if path.is_dir():
            raise UnsupportedFileFormatError(f"'{path.name}' is a folder, not a text document.")
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            ext = path.suffix or "(none)"
            raise UnsupportedFileFormatError(
                f"Unsupported file format '{ext}'. AirType supports UTF-8 .txt text files."
            )

    @classmethod
    def read_text_file(cls, path: Path | str) -> FileReadResult:
        """Read a UTF-8 .txt file with full Unicode and emoji preservation."""
        target = Path(path)
        cls.validate_open_path(target)

        try:
            raw_bytes = target.read_bytes()
        except PermissionError as exc:
            raise FilePermissionCustomError(
                f"Permission denied while opening '{target.name}'."
            ) from exc
        except OSError as exc:
            raise FileManagerError(f"Could not read '{target.name}': {exc}") from exc

        if b"\x00" in raw_bytes:
            raise UnsupportedFileFormatError(
                f"'{target.name}' appears to be a binary file and cannot be opened as plain text."
            )

        try:
            text = raw_bytes.decode("utf-8-sig" if raw_bytes.startswith(b"\xef\xbb\xbf") else "utf-8")
        except UnicodeDecodeError as exc:
            raise UnsupportedFileFormatError(
                f"'{target.name}' is not valid UTF-8 text and could not be decoded safely."
            ) from exc

        # Normalize Windows CRLF to LF for internal QTextDocument consistency
        normalized = text.replace("\r\n", "\n").replace("\r", "\n")
        return FileReadResult(
            path=target,
            content=normalized,
            encoding="UTF-8",
            is_empty=(len(normalized) == 0),
        )

    @staticmethod
    def ensure_txt_extension(path: Path | str) -> Path:
        """Ensure a save path ends with .txt when no extension was provided."""
        target = Path(path)
        if not target.suffix:
            return target.with_suffix(".txt")
        return target

    @classmethod
    def write_text_file(
        cls,
        path: Path | str,
        content: str,
        *,
        overwrite: bool = True,
    ) -> Path:
        """Write UTF-8 text atomically to target path."""
        target = cls.ensure_txt_extension(path)

        if target.suffix.lower() not in SUPPORTED_EXTENSIONS:
            raise UnsupportedFileFormatError(
                f"Unsupported file extension '{target.suffix}'. Please save as a .txt file."
            )

        if target.exists() and not overwrite:
            raise FileSaveError(f"File '{target.name}' already exists.")

        parent = target.parent
        if not parent.exists():
            raise FileNotFoundCustomError(f"Destination folder '{parent}' does not exist.")

        tmp_path: Path | None = None
        try:
            fd, tmp_name = tempfile.mkstemp(
                prefix=f".{target.stem}_",
                suffix=".tmp",
                dir=str(parent),
            )
            tmp_path = Path(tmp_name)
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(content)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_path, target)
            return target
        except PermissionError as exc:
            if tmp_path and tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
            raise FilePermissionCustomError(
                f"Permission denied while saving '{target.name}'."
            ) from exc
        except OSError as exc:
            if tmp_path and tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
            raise FileSaveError(f"Could not save '{target.name}': {exc}") from exc
