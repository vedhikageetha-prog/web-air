"""Theme management (Light, Dark, System) and QSS styling for AirType."""

from __future__ import annotations

from dataclasses import dataclass
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication


@dataclass(frozen=True)
class ThemePalette:
    """Color tokens for a cohesive, calm desktop UI."""

    name: str
    is_dark: bool
    bg_app: str
    bg_surface: str
    bg_elevated: str
    bg_hover: str
    bg_keyboard: str
    bg_key: str
    bg_key_mod: str
    bg_key_hover: str
    bg_key_pressed: str
    bg_key_active: str
    bg_key_gesture: str
    border_subtle: str
    border_strong: str
    text_primary: str
    text_secondary: str
    text_muted: str
    accent: str
    accent_hover: str
    accent_text: str
    accent_soft: str
    danger: str
    warning: str
    success: str
    selection_bg: str


LIGHT_PALETTE = ThemePalette(
    name="light",
    is_dark=False,
    bg_app="#F3F5F8",
    bg_surface="#FFFFFF",
    bg_elevated="#FAFBFD",
    bg_hover="#EAEEF4",
    bg_keyboard="#E8ECF2",
    bg_key="#FFFFFF",
    bg_key_mod="#DCE1EA",
    bg_key_hover="#F4F6FA",
    bg_key_pressed="#D3E2FA",
    bg_key_active="#2563EB",
    bg_key_gesture="#DBEAFE",
    border_subtle="#E0E4EC",
    border_strong="#C8CFD9",
    text_primary="#181C24",
    text_secondary="#525B6B",
    text_muted="#858E9E",
    accent="#2563EB",
    accent_hover="#1D4ED8",
    accent_text="#FFFFFF",
    accent_soft="#EFF6FF",
    danger="#DC2626",
    warning="#D97706",
    success="#16A34A",
    selection_bg="#BFDBFE",
)

DARK_PALETTE = ThemePalette(
    name="dark",
    is_dark=True,
    bg_app="#13151A",
    bg_surface="#1A1D24",
    bg_elevated="#171920",
    bg_hover="#252934",
    bg_keyboard="#14171D",
    bg_key="#252933",
    bg_key_mod="#1E222B",
    bg_key_hover="#2E3340",
    bg_key_pressed="#283C5E",
    bg_key_active="#3B82F6",
    bg_key_gesture="#223757",
    border_subtle="#282D38",
    border_strong="#39404F",
    text_primary="#ECEFF4",
    text_secondary="#9DA6B6",
    text_muted="#6E7787",
    accent="#3B82F6",
    accent_hover="#60A5FA",
    accent_text="#FFFFFF",
    accent_soft="#1D2B42",
    danger="#F87171",
    warning="#FBBF24",
    success="#4ADE80",
    selection_bg="#264F78",
)


def detect_system_dark_mode() -> bool:
    """Detect whether the operating system currently prefers dark mode."""
    app = QGuiApplication.instance()
    if app is not None:
        hints = app.styleHints()
        if hasattr(hints, "colorScheme"):
            scheme = hints.colorScheme()
            if scheme == Qt.ColorScheme.Dark:
                return True
            if scheme == Qt.ColorScheme.Light:
                return False

    try:
        import winreg  # type: ignore

        key_path = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
            return int(value) == 0
    except OSError:
        return False


def resolve_palette(theme_setting: str) -> ThemePalette:
    """Resolve 'light', 'dark', or 'system' into a concrete ThemePalette."""
    if theme_setting == "dark":
        return DARK_PALETTE
    if theme_setting == "light":
        return LIGHT_PALETTE
    return DARK_PALETTE if detect_system_dark_mode() else LIGHT_PALETTE


def build_stylesheet(p: ThemePalette) -> str:
    """Generate clean, modern Qt Style Sheet for the entire AirType window."""
    return f"""
    QWidget {{
        color: {p.text_primary};
    }}

    #TopAppBar, #MenuToolbarBar, #StatusBar, #EmojiPanel, QMenu, QMenuBar, QDialog {{
        font-family: "Segoe UI Variable", "Segoe UI", "Inter", sans-serif;
    }}

    #AirTypeShell {{
        background-color: {p.bg_app};
        border: 1px solid {p.border_strong};
        border-radius: 10px;
    }}

    #AirTypeShell[maximized="true"] {{
        border: none;
        border-radius: 0px;
    }}

    #TopAppBar {{
        background-color: {p.bg_elevated};
        border-bottom: 1px solid {p.border_subtle};
        border-top-left-radius: 10px;
        border-top-right-radius: 10px;
    }}

    #AppTitleLabel {{
        font-size: 13px;
        font-weight: 600;
        color: {p.text_primary};
    }}

    #DocNameLabel {{
        font-size: 13px;
        font-weight: 500;
        color: {p.text_primary};
    }}

    #ModifiedBadge {{
        font-size: 11px;
        font-weight: 600;
        color: {p.warning};
        background-color: transparent;
        padding: 1px 6px;
        border-radius: 9px;
    }}

    QPushButton.TopIconBtn {{
        background-color: transparent;
        border: 1px solid transparent;
        border-radius: 6px;
        padding: 4px 8px;
        font-size: 12px;
        color: {p.text_secondary};
    }}
    QPushButton.TopIconBtn:hover {{
        background-color: {p.bg_hover};
        color: {p.text_primary};
    }}
    QPushButton.TopIconBtn[active="true"] {{
        background-color: {p.accent_soft};
        border: 1px solid {p.accent};
        color: {p.accent};
    }}

    QPushButton.WindowCtrlBtn {{
        background-color: transparent;
        border: none;
        border-radius: 6px;
        min-width: 30px;
        min-height: 26px;
        max-width: 30px;
        max-height: 26px;
    }}
    QPushButton.WindowCtrlBtn:hover {{
        background-color: {p.bg_hover};
    }}
    QPushButton#CloseWindowBtn:hover {{
        background-color: {p.danger};
    }}

    #MenuToolbarBar {{
        background-color: {p.bg_elevated};
        border-bottom: 1px solid {p.border_subtle};
    }}

    QMenuBar {{
        background-color: transparent;
        border: none;
        padding: 2px 6px;
        font-size: 12px;
        color: {p.text_secondary};
    }}
    QMenuBar::item {{
        background: transparent;
        padding: 4px 9px;
        border-radius: 5px;
    }}
    QMenuBar::item:selected {{
        background-color: {p.bg_hover};
        color: {p.text_primary};
    }}

    QMenu {{
        background-color: {p.bg_surface};
        border: 1px solid {p.border_strong};
        border-radius: 8px;
        padding: 4px;
        font-size: 12px;
    }}
    QMenu::item {{
        padding: 6px 24px 6px 12px;
        border-radius: 5px;
    }}
    QMenu::item:selected {{
        background-color: {p.accent_soft};
        color: {p.accent};
    }}
    QMenu::separator {{
        height: 1px;
        background: {p.border_subtle};
        margin: 4px 8px;
    }}

    QPushButton.ToolbarBtn {{
        background-color: transparent;
        border: 1px solid transparent;
        border-radius: 6px;
        padding: 4px 9px;
        font-size: 12px;
        color: {p.text_secondary};
    }}
    QPushButton.ToolbarBtn:hover {{
        background-color: {p.bg_hover};
        color: {p.text_primary};
    }}
    QPushButton.ToolbarBtn:disabled {{
        color: {p.text_muted};
    }}

    QComboBox.FontPickerCombo {{
        background-color: {p.bg_surface};
        border: 1px solid {p.border_subtle};
        border-radius: 6px;
        padding: 3px 8px;
        font-size: 12px;
        color: {p.text_primary};
        min-width: 128px;
    }}
    QComboBox.FontPickerCombo:hover {{
        border-color: {p.border_strong};
    }}
    QComboBox.FontPickerCombo::drop-down {{
        border: none;
        width: 18px;
    }}
    QComboBox QAbstractItemView {{
        background-color: {p.bg_surface};
        border: 1px solid {p.border_strong};
        selection-background-color: {p.accent_soft};
        selection-color: {p.accent};
        color: {p.text_primary};
    }}

    #EditorWorkspace {{
        background-color: {p.bg_app};
    }}

    #NotepadContainer {{
        background-color: {p.bg_surface};
        border: 1px solid {p.border_subtle};
        border-radius: 8px;
    }}

    QTextEdit#NotepadEditor {{
        background-color: {p.bg_surface};
        border: none;
        border-radius: 8px;
        padding: 18px 24px;
        color: {p.text_primary};
        selection-background-color: {p.selection_bg};
    }}

    #FindReplaceBar {{
        background-color: {p.bg_elevated};
        border-bottom: 1px solid {p.border_subtle};
        border-top-left-radius: 8px;
        border-top-right-radius: 8px;
    }}

    QLineEdit.CompactInput {{
        background-color: {p.bg_surface};
        border: 1px solid {p.border_strong};
        border-radius: 6px;
        padding: 4px 8px;
        font-size: 12px;
        color: {p.text_primary};
    }}
    QLineEdit.CompactInput:focus {{
        border-color: {p.accent};
    }}

    QPushButton.CompactActionBtn {{
        background-color: {p.bg_key};
        border: 1px solid {p.border_subtle};
        border-radius: 6px;
        padding: 4px 10px;
        font-size: 12px;
        color: {p.text_primary};
    }}
    QPushButton.CompactActionBtn:hover {{
        background-color: {p.bg_hover};
        border-color: {p.border_strong};
    }}

    #KeyboardSection {{
        background-color: {p.bg_keyboard};
        border-top: 1px solid {p.border_subtle};
    }}

    QPushButton.VKey {{
        background-color: {p.bg_key};
        border: 1px solid {p.border_subtle};
        border-bottom: 2px solid {p.border_strong};
        border-radius: 7px;
        color: {p.text_primary};
        font-family: "Segoe UI Variable", "Segoe UI", sans-serif;
        font-size: 14px;
        font-weight: 500;
    }}
    QPushButton.VKey[role="modifier"] {{
        background-color: {p.bg_key_mod};
        font-size: 12px;
        font-weight: 600;
        color: {p.text_secondary};
    }}
    QPushButton.VKey:hover {{
        background-color: {p.bg_key_hover};
        border-color: {p.border_strong};
    }}
    QPushButton.VKey[gestureHover="true"] {{
        background-color: {p.bg_key_gesture};
        border: 2px solid {p.accent};
    }}
    QPushButton.VKey[pressedVisual="true"], QPushButton.VKey:pressed {{
        background-color: {p.bg_key_pressed};
        border: 1px solid {p.accent};
    }}
    QPushButton.VKey[activeToggle="true"] {{
        background-color: {p.bg_key_active};
        border: 1px solid {p.accent};
        color: {p.accent_text};
    }}

    #EmojiPanel {{
        background-color: {p.bg_surface};
        border: 1px solid {p.border_strong};
        border-radius: 10px;
    }}
    QPushButton.EmojiCatBtn {{
        background-color: transparent;
        border: 1px solid transparent;
        border-radius: 6px;
        padding: 4px 6px;
        font-family: "Segoe UI Emoji", "Segoe UI", sans-serif;
        font-size: 14px;
    }}
    QPushButton.EmojiCatBtn:hover {{
        background-color: {p.bg_hover};
    }}
    QPushButton.EmojiCatBtn[selected="true"] {{
        background-color: {p.accent_soft};
        border: 1px solid {p.accent};
    }}
    QPushButton.EmojiCellBtn {{
        background-color: transparent;
        border: 1px solid transparent;
        border-radius: 6px;
        font-family: "Segoe UI Emoji", "Segoe UI", sans-serif;
        font-size: 19px;
        padding: 2px;
    }}
    QPushButton.EmojiCellBtn:hover {{
        background-color: {p.bg_hover};
        border-color: {p.border_subtle};
    }}
    QPushButton.EmojiCellBtn[gestureHover="true"] {{
        background-color: {p.bg_key_gesture};
        border: 2px solid {p.accent};
    }}

    #WebcamMiniCard {{
        background-color: {p.bg_surface};
        border: 1px solid {p.border_strong};
        border-radius: 8px;
    }}

    #StatusBar {{
        background-color: {p.bg_elevated};
        border-top: 1px solid {p.border_subtle};
        border-bottom-left-radius: 10px;
        border-bottom-right-radius: 10px;
    }}
    QLabel.StatusText {{
        font-size: 11px;
        color: {p.text_secondary};
        padding: 0 6px;
    }}
    QLabel.StatusDivider {{
        font-size: 11px;
        color: {p.border_strong};
    }}

    QDialog {{
        background-color: {p.bg_surface};
    }}
    QTabWidget::pane {{
        border: 1px solid {p.border_subtle};
        border-radius: 8px;
        background-color: {p.bg_surface};
    }}
    QTabBar::tab {{
        background: transparent;
        padding: 7px 14px;
        border-radius: 6px;
        margin-right: 4px;
        color: {p.text_secondary};
        font-size: 12px;
        font-weight: 500;
    }}
    QTabBar::tab:selected {{
        background-color: {p.accent_soft};
        color: {p.accent};
    }}

    QScrollBar:vertical {{
        background: transparent;
        width: 10px;
        margin: 4px 2px;
    }}
    QScrollBar::handle:vertical {{
        background: {p.border_strong};
        border-radius: 4px;
        min-height: 28px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    """
