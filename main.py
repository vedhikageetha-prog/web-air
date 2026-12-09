"""AirType — Professional Virtual Keyboard & Smart Notepad entry point."""

from __future__ import annotations

import sys
import traceback
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox

from ui.main_window import AirTypeMainWindow


def _install_exception_hook() -> None:
    """Prevent silent crashes on unhandled exceptions by displaying a friendly notice."""

    def handle_exception(exc_type, exc_value, exc_tb) -> None:
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_tb)
            return
        details = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        sys.stderr.write(details)
        if QApplication.instance() is not None:
            QMessageBox.critical(
                None,
                "Unexpected AirType Error",
                f"An unexpected error occurred:\n{exc_value}\n\nYour unsaved draft is protected.",
            )

    sys.excepthook = handle_exception


def main() -> int:
    """Initialize Qt high-DPI application and launch AirType."""
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("AirType")
    app.setOrganizationName("AirType")
    _install_exception_hook()

    window = AirTypeMainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
