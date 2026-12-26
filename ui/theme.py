# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    theme.py                                       ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 19:07:12 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 20:53:52 by Mapache            ▒ ░██  ██░ ▒           #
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

    # Base canvas gradients (desaturated dark slate -> deep nocturnal blue)
    bg_top: str
    bg_mid: str
    bg_bottom: str
    nebula_tint: str

    # Frosted glass surfaces
    glass_bg: str
    glass_bg_strong: str
    glass_border: str
    glass_border_hover: str
    input_bg: str

    # Typography
    text_primary: str
    text_secondary: str
    text_muted: str

    # Brand & decorative accents
    accent_purple: str
    accent_purple_soft: str
    accent_ochre: str           # Luminous pale gold (#FFED91)
    accent_gold: str            # Bright magical yellow (#FFE100)
    accent_blue_muted: str
    accent_blue_fire: str

    # Semantic status
    status_safe: str
    status_warn: str
    status_error: str

    # Button variants (borderless desaturated rest -> bright near-neon hover)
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
    bg_bottom="#151324",
    nebula_tint="#2A1845",
    glass_bg="rgba(22, 29, 44, 178)",
    glass_bg_strong="rgba(19, 25, 39, 232)",
    glass_border="rgba(130, 148, 184, 58)",
    glass_border_hover="rgba(178, 128, 255, 145)",
    input_bg="rgba(12, 16, 26, 180)",
    text_primary="#F1F4F9",
    text_secondary="#C3CDE0",
    text_muted="#8A97B2",
    accent_purple="#9D00FF",
    accent_purple_soft="#C792FF",
    accent_ochre="#FFED91",
    accent_gold="#FFE100",
    accent_blue_muted="#263752",
    accent_blue_fire="#38BDF8",
    status_safe="#10B981",
    status_warn="#F59E0B",
    status_error="#EF4444",
    btn_violet=ButtonPalette(
        rest_bg="#281E40",
        rest_border="#281E40",
        rest_text="#ECE4FF",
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
        rest_bg="#1C2538",
        rest_border="#1C2538",
        rest_text="#D5DFEE",
        hover_bg="#2E4166",
        hover_border="#2E4166",
        hover_glow="#6895EB",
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


def _pick_magical_serif() -> str:
    """Pick the most ornate/whimsical serif font installed on the user's OS."""
    global _CACHED_SERIF
    if _CACHED_SERIF is not None:
        return _CACHED_SERIF

    candidates = (
        "Cinzel",
        "EB Garamond",
        "Palatino Linotype",
        "Book Antiqua",
        "URW Bookman",
        "URW Palladio L",
        "TeX Gyre Pagella",
        "Baskerville",
        "Garamond",
        "Georgia",
        "Liberation Serif",
        "DejaVu Serif",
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

    _CACHED_SERIF = "Georgia"
    return _CACHED_SERIF


def get_font_families() -> tuple[str, str, str]:
    """Return (magical_serif, ui_sans, monospace) font families tailored to the OS."""
    serif = _pick_magical_serif()
    system = platform.system()
    if system == "Windows":
        return (serif, "Segoe UI", "Consolas")
    if system == "Darwin":
        return (serif, "Helvetica Neue", "Menlo")
    return (serif, "DejaVu Sans", "DejaVu Sans Mono")


def build_global_stylesheet(theme: ThemeSpec) -> str:
    """Base Qt stylesheet with larger readable fonts, frosted inputs, and golden tooltips."""
    _, sans, mono = get_font_families()
    return f"""
    QWidget {{
        font-family: "{sans}";
        font-size: 13px;
        color: {theme.text_primary};
    }}
    QToolTip {{
        background-color: rgba(15, 21, 34, 245);
        color: {theme.text_primary};
        border: 1px solid {theme.accent_ochre};
        border-radius: 9px;
        padding: 8px 12px;
        font-size: 13px;
    }}
    QLineEdit {{
        background-color: {theme.input_bg};
        color: {theme.text_primary};
        border: 1px solid {theme.glass_border};
        border-radius: 10px;
        padding: 8px 13px;
        font-family: "{mono}";
        font-size: 13px;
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
        padding: 8px 13px;
        font-size: 13px;
    }}
    QComboBox:hover {{
        border: 1px solid {theme.accent_ochre};
    }}
    QComboBox::drop-down {{
        border: none;
        width: 26px;
    }}
    QComboBox QAbstractItemView {{
        background-color: #141B2B;
        color: {theme.text_primary};
        border: 1px solid {theme.glass_border};
        selection-background-color: #2B2145;
        font-size: 13px;
        outline: 0;
    }}
    QCheckBox {{
        spacing: 8px;
        font-size: 13px;
        color: {theme.text_secondary};
    }}
    QCheckBox::indicator {{
        width: 19px;
        height: 19px;
        border-radius: 5px;
        border: 1px solid {theme.glass_border};
        background-color: {theme.input_bg};
    }}
    QCheckBox::indicator:checked {{
        background-color: {theme.accent_purple};
        border: 1px solid {theme.accent_purple_soft};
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
        background: rgba(130, 148, 184, 80);
        border-radius: 4px;
        min-height: 28px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: rgba(199, 146, 255, 160);
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    """
