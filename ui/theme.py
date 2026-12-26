# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    theme.py                                       ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 19:07:12 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 19:07:22 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

import platform
from dataclasses import dataclass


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

    # Base canvas gradients (desaturated dark charcoal -> deep nocturnal blue)
    bg_top: str
    bg_mid: str
    bg_bottom: str
    nebula_tint: str

    # Frosted glass surfaces (RGBA hex or tuple strings for QSS & QPainter)
    glass_bg: str
    glass_bg_strong: str
    glass_border: str
    glass_border_hover: str
    input_bg: str

    # Typography
    text_primary: str
    text_secondary: str
    text_muted: str

    # Brand & decorative accents (used sparingly for flare)
    accent_purple: str
    accent_purple_soft: str
    accent_ochre: str
    accent_gold: str
    accent_blue_muted: str
    accent_blue_fire: str

    # Semantic status
    status_safe: str
    status_warn: str
    status_error: str

    # Button variants (desaturated rest -> bright near-neon hover)
    btn_violet: ButtonPalette
    btn_aquamarine: ButtonPalette
    btn_magenta: ButtonPalette
    btn_subtle: ButtonPalette


MIDNIGHT_SLATE = ThemeSpec(
    id="midnight_slate",
    display_name="Midnight Archive (Default)",
    description="Desaturated twilight slate & deep nocturnal blue with subtle ochre trim and arcane purple flare.",
    bg_top="#0C1018",
    bg_mid="#121A29",
    bg_bottom="#151324",
    nebula_tint="#2A1845",
    glass_bg="rgba(22, 29, 44, 178)",
    glass_bg_strong="rgba(19, 25, 39, 226)",
    glass_border="rgba(130, 148, 184, 58)",
    glass_border_hover="rgba(178, 128, 255, 145)",
    input_bg="rgba(12, 16, 26, 175)",
    text_primary="#ECEFF4",
    text_secondary="#B8C2D6",
    text_muted="#7E8AA4",
    accent_purple="#9D00FF",
    accent_purple_soft="#C084FC",
    accent_ochre="#D2B47C",
    accent_gold="#E8C97E",
    accent_blue_muted="#263752",
    accent_blue_fire="#38BDF8",
    status_safe="#10B981",
    status_warn="#F59E0B",
    status_error="#EF4444",
    btn_violet=ButtonPalette(
        rest_bg="#261D3B",
        rest_border="#533B7E",
        rest_text="#E4DBFA",
        hover_bg="#9D00FF",
        hover_border="#D7A1FF",
        hover_glow="#B347FF",
        hover_text="#FFFFFF",
    ),
    btn_aquamarine=ButtonPalette(
        rest_bg="#143336",
        rest_border="#28646A",
        rest_text="#C8F2EE",
        hover_bg="#0EE6B7",
        hover_border="#8CFFE7",
        hover_glow="#10F5C4",
        hover_text="#071B19",
    ),
    btn_magenta=ButtonPalette(
        rest_bg="#3A1A2B",
        rest_border="#703052",
        rest_text="#F5D3E3",
        hover_bg="#FF2E7E",
        hover_border="#FF94BE",
        hover_glow="#FF3D8B",
        hover_text="#FFFFFF",
    ),
    btn_subtle=ButtonPalette(
        rest_bg="#1B2336",
        rest_border="#344261",
        rest_text="#C9D3E6",
        hover_bg="#2A3959",
        hover_border="#6E8BC4",
        hover_glow="#5C85D6",
        hover_text="#FFFFFF",
    ),
)

THEMES: dict[str, ThemeSpec] = {
    MIDNIGHT_SLATE.id: MIDNIGHT_SLATE,
}


def get_theme(theme_id: str) -> ThemeSpec:
    return THEMES.get(theme_id, MIDNIGHT_SLATE)


def list_themes() -> list[ThemeSpec]:
    return list(THEMES.values())


def get_font_families() -> tuple[str, str, str]:
    """Return (display_serif, ui_sans, monospace) font families tailored to the OS."""
    system = platform.system()
    if system == "Windows":
        return ("Georgia", "Segoe UI", "Consolas")
    if system == "Darwin":
        return ("Georgia", "Helvetica Neue", "Menlo")
    return ("Georgia", "DejaVu Sans", "DejaVu Sans Mono")


def build_global_stylesheet(theme: ThemeSpec) -> str:
    """Base Qt stylesheet for frosted inputs, dropdowns, scrollbars, and hover tooltips."""
    _, sans, mono = get_font_families()
    return f"""
    QWidget {{
        font-family: "{sans}";
        color: {theme.text_primary};
    }}
    QToolTip {{
        background-color: rgba(16, 22, 35, 242);
        color: {theme.text_primary};
        border: 1px solid {theme.accent_ochre};
        border-radius: 8px;
        padding: 7px 10px;
        font-size: 12px;
    }}
    QLineEdit {{
        background-color: {theme.input_bg};
        color: {theme.text_primary};
        border: 1px solid {theme.glass_border};
        border-radius: 10px;
        padding: 8px 12px;
        font-family: "{mono}";
        font-size: 12px;
        selection-background-color: {theme.accent_purple};
    }}
    QLineEdit:focus {{
        border: 1px solid {theme.accent_purple_soft};
    }}
    QComboBox {{
        background-color: {theme.input_bg};
        color: {theme.text_primary};
        border: 1px solid {theme.glass_border};
        border-radius: 9px;
        padding: 6px 12px;
        font-size: 12px;
    }}
    QComboBox:hover {{
        border: 1px solid {theme.accent_ochre};
    }}
    QComboBox::drop-down {{
        border: none;
        width: 24px;
    }}
    QComboBox QAbstractItemView {{
        background-color: #141B2B;
        color: {theme.text_primary};
        border: 1px solid {theme.glass_border};
        selection-background-color: #2B2145;
        outline: 0;
    }}
    QCheckBox {{
        spacing: 8px;
        color: {theme.text_secondary};
    }}
    QCheckBox::indicator {{
        width: 17px;
        height: 17px;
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
        background: rgba(130, 148, 184, 75);
        border-radius: 4px;
        min-height: 28px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: rgba(192, 132, 252, 145);
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    """
