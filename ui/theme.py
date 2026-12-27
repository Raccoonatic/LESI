# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    theme.py                                       ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 19:07:12 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/27 02:02:29 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

import platform
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class ButtonPalette:
    rest_bg: str
    rest_border: str
    rest_text: str
    hover_bg: str
    hover_border: str
    hover_glow: str
    hover_text: str


@dataclass(frozen=True)
class ThemeSpec:
    id: str
    display_name: str
    description: str

    bg_top: str
    bg_mid: str
    bg_bottom: str
    nebula_tint: str

    glass_bg: str
    glass_bg_strong: str
    glass_border: str
    glass_border_hover: str
    input_bg: str

    text_primary: str
    text_secondary: str
    text_muted: str

    accent_purple: str
    accent_purple_soft: str
    accent_ochre: str           # Luminous pale gold (#FFED91)
    accent_gold: str            # Bright magical yellow (#FFE100)
    accent_blue_muted: str
    accent_blue_fire: str

    status_safe: str
    status_warn: str
    status_error: str

    btn_violet: ButtonPalette
    btn_aquamarine: ButtonPalette
    btn_magenta: ButtonPalette
    btn_subtle: ButtonPalette


MIDNIGHT_SLATE = ThemeSpec(
    id="midnight_slate",
    display_name="Midnight Archive (Default)",
    description="Calm dark slate & deep nocturnal blue with bright starlight yellow trim and arcane purple flare.",
    bg_top="#0C1018",
    bg_mid="#121A29",
    bg_bottom="#171228",
    nebula_tint="#2F184E",
    glass_bg="rgba(22, 29, 44, 178)",
    glass_bg_strong="rgba(24, 21, 44, 232)",
    glass_border="rgba(145, 150, 195, 58)",
    glass_border_hover="rgba(186, 128, 255, 150)",
    input_bg="rgba(12, 16, 26, 185)",
    text_primary="#F2F5FA",
    text_secondary="#C9D3E6",
    text_muted="#95A2BD",
    accent_purple="#9D00FF",
    accent_purple_soft="#C792FF",
    accent_ochre="#F0E2B6",
    accent_gold="#E8D5A3",
    accent_blue_muted="#263752",
    accent_blue_fire="#38BDF8",
    status_safe="#10B981",
    status_warn="#F59E0B",
    status_error="#EF4444",
    btn_violet=ButtonPalette(
        rest_bg="#2B1F47",
        rest_border="#2B1F47",
        rest_text="#F0E8FF",
        hover_bg="#A61CFF",
        hover_border="#A61CFF",
        hover_glow="#C04DFF",
        hover_text="#FFFFFF",
    ),
    btn_aquamarine=ButtonPalette(
        rest_bg="#14373B",
        rest_border="#14373B",
        rest_text="#D4FAF5",
        hover_bg="#0EF0BF",
        hover_border="#0EF0BF",
        hover_glow="#14FFC9",
        hover_text="#061D1A",
    ),
    btn_magenta=ButtonPalette(
        rest_bg="#3D1A2D",
        rest_border="#3D1A2D",
        rest_text="#F9DCEB",
        hover_bg="#FF2E82",
        hover_border="#FF2E82",
        hover_glow="#FF4090",
        hover_text="#FFFFFF",
    ),
    btn_subtle=ButtonPalette(
        rest_bg="#1D263A",
        rest_border="#1D263A",
        rest_text="#DCE5F4",
        hover_bg="#26528B",
        hover_border="#1141A0",
        hover_glow="#68DEEB",
        hover_text="#FFFFFF",
    ),
)


THEMES: dict[str, ThemeSpec] = {
    MIDNIGHT_SLATE.id: MIDNIGHT_SLATE,
}

_CACHED_SERIF: Optional[str] = None


def get_theme(theme_id: str) -> ThemeSpec:
    return THEMES.get(theme_id, MIDNIGHT_SLATE)


def list_themes() -> list[ThemeSpec]:
    return list(THEMES.values())


def _pick_eldritch_serif() -> str:
    """Pick the most atmospheric eldritch/classical serif font installed on the system."""
    global _CACHED_SERIF
    if _CACHED_SERIF is not None:
        return _CACHED_SERIF

    candidates = (
        "Cinzel",
        "Cormorant Garamond",
        "IM FELL English",
        "EB Garamond",
        "Palatino Linotype",
        "Book Antiqua",
        "URW Bookman",
        "TeX Gyre Pagella",
        "Garamond",
        "Times New Roman",
        "Noto Serif",
        "Liberation Serif",
        "Georgia",
        "DejaVu Serif",
        "FreeSerif",
    )
    try:
        from PySide6.QtGui import QFontDatabase
        from PySide6.QtWidgets import QApplication

        if QApplication.instance() is not None:
            installed = set(QFontDatabase.families())
            for name in candidates:
                if name in installed:
                    _CACHED_SERIF = name
                    return name
    except Exception:
        pass

    _CACHED_SERIF = "Times New Roman"
    return _CACHED_SERIF


def get_font_families() -> tuple[str, str, str]:
    """Return (eldritch_serif, ui_sans, monospace) font families tailored to the OS."""
    serif = _pick_eldritch_serif()
    system = platform.system()
    if system == "Windows":
        return (serif, "Segoe UI", "Consolas")
    if system == "Darwin":
        return (serif, "Helvetica Neue", "Menlo")
    return (serif, "DejaVu Sans", "DejaVu Sans Mono")


def build_global_stylesheet(theme: ThemeSpec) -> str:
    """Global stylesheet: larger readable typography + borderless dark-purple fog tooltips."""
    _, sans, mono = get_font_families()
    return f"""
    QWidget {{
        color: {theme.text_primary};
    }}
    QToolTip {{
        background-color: rgba(46, 20, 78, 208);
        color: #F8F3FF;
        border: none;
        border-radius: 14px;
        padding: 7px 12px;
        margin: 0px;
        font-family: "{sans}";
        font-size: 14px;
    }}
    QLineEdit {{
        background-color: {theme.input_bg};
        color: {theme.text_primary};
        border: 1px solid {theme.glass_border};
        border-radius: 10px;
        padding: 9px 14px;
        font-family: "{mono}";
        font-size: 14px;
        selection-background-color: {theme.accent_purple};
    }}
    QLineEdit:focus {{
        border: 1px solid {theme.accent_purple_soft};
    }}
    QComboBox {{
        background-color: {theme.input_bg};
        color: {theme.text_primary};
        border: 1px solid {theme.glass_border};
        border-radius: 10px;
        padding: 8px 14px;
        font-size: 14px;
    }}
    QComboBox:hover {{
        border: 1px solid {theme.accent_purple_soft};
    }}
    QComboBox::drop-down {{
        border: none;
        width: 28px;
    }}
    QComboBox QAbstractItemView {{
        background-color: #18162C;
        color: {theme.text_primary};
        border: 1px solid {theme.glass_border};
        selection-background-color: #36225C;
        font-size: 14px;
        outline: 0;
    }}
    QScrollArea {{
        background: transparent;
        border: none;
    }}
    QScrollBar:vertical {{
        background: transparent;
        width: 8px;
        margin: 2px;
    }}
    QScrollBar::handle:vertical {{
        background: rgba(155, 130, 210, 90);
        border-radius: 4px;
        min-height: 28px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: rgba(199, 146, 255, 175);
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    """
