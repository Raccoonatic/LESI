# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    faq_modal.py                                   ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 21:13:00 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 21:13:24 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from ui.assets import get_faq_dir
from ui.theme import ThemeSpec, get_font_families
from ui.widgets import GlassCard, MagicButton


@dataclass(frozen=True)
class FaqArticle:
    title: str
    path: Path
    is_html: bool


def _extract_article_title(path: Path) -> str:
    try:
        text = path.read_text(encoding="utf-8")
        if path.suffix.lower() == ".md":
            for line in text.splitlines():
                stripped = line.strip()
                if stripped.startswith("# "):
                    return stripped[2:].strip()
        else:
            match = re.search(r"<h1[^>]*>(.*?)</h1>", text, re.IGNORECASE | re.DOTALL)
            if match:
                return re.sub(r"<[^>]+>", "", match.group(1)).strip()
    except OSError:
        pass
    cleaned = re.sub(r"^\d+[_-]+", "", path.stem).replace("_", " ").replace("-", " ")
    return cleaned.title()


def discover_faq_articles(faq_dir: Optional[Path] = None) -> list[FaqArticle]:
    """Scan docs/faq/ for Markdown and HTML articles, sorted alphabetically."""
    folder = faq_dir if faq_dir is not None else get_faq_dir()
    if not folder.exists():
        return []
    articles: list[FaqArticle] = []
    for p in sorted(folder.iterdir()):
        if p.is_file() and p.suffix.lower() in (".md", ".html", ".htm"):
            articles.append(
                FaqArticle(
                    title=_extract_article_title(p),
                    path=p,
                    is_html=p.suffix.lower() in (".html", ".htm"),
                )
            )
    return articles


class FaqDialogCard(GlassCard):
    """
    Frosted blocking popup that turns every Markdown/HTML file in docs/faq/
    into a clickable article button with rich reading & screenshot support.
    """

    closed = Signal()

    def __init__(
        self,
        theme: ThemeSpec,
        *,
        max_width: int = 860,
        max_height: int = 580,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(theme, radius=18, strong=True, border_override=theme.accent_gold, parent=parent)
        self._theme = theme
        self._articles = discover_faq_articles()
        self.setFixedSize(max(620, min(880, max_width)), max(440, min(620, max_height)))

        serif, sans, mono = get_font_families()

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 16)
        root.setSpacing(12)

        # Header
        head = QHBoxLayout()
        title = QLabel("✦  Aiuto — LESI Help & Guides")
        t_font = QFont(serif, 18)
        t_font.setWeight(QFont.Weight.Bold)
        title.setFont(t_font)
        title.setStyleSheet(f"color: {theme.accent_gold}; background: transparent;")
        head.addWidget(title)
        head.addStretch(1)

        close_btn = MagicButton("Close", theme, variant="magenta", height=34)
        close_btn.setFixedWidth(104)
        close_btn.clicked.connect(self.closed.emit)
        head.addWidget(close_btn)
        root.addLayout(head)

        # Split view: Article buttons on left, Markdown/HTML reader on right
        body = QHBoxLayout()
        body.setSpacing(14)

        sidebar_scroll = QScrollArea()
        sidebar_scroll.setWidgetResizable(True)
        sidebar_scroll.setFixedWidth(238)
        sb_host = QWidget()
        sb_host.setStyleSheet("background: transparent;")
        sb_lay = QVBoxLayout(sb_host)
        sb_lay.setContentsMargins(0, 0, 4, 0)
        sb_lay.setSpacing(8)
        sidebar_scroll.setWidget(sb_host)
        body.addWidget(sidebar_scroll)

        self._browser = QTextBrowser()
        self._browser.setOpenExternalLinks(True)
        self._browser.setSearchPaths([str(get_faq_dir())])
        self._browser.setStyleSheet(
            f"""
            QTextBrowser {{
                background-color: rgba(12, 16, 28, 195);
                color: {theme.text_primary};
                border: 1px solid rgba(135, 154, 194, 58);
                border-radius: 13px;
                padding: 16px;
                font-family: "{sans}";
                font-size: 14px;
            }}
            """
        )
        self._browser.document().setDefaultStyleSheet(
            f"""
            h1 {{ color: {theme.accent_gold}; font-family: "{serif}"; font-size: 21px; margin-bottom: 10px; }}
            h2 {{ color: {theme.accent_ochre}; font-family: "{serif}"; font-size: 16px; margin-top: 14px; }}
            h3 {{ color: {theme.accent_purple_soft}; font-family: "{serif}"; font-size: 14px; }}
            a {{ color: {theme.accent_blue_fire}; }}
            code {{ background-color: rgba(36, 48, 76, 180); color: {theme.accent_ochre}; font-family: "{mono}"; padding: 2px 5px; }}
            blockquote {{ color: {theme.accent_ochre}; margin-left: 10px; padding-left: 10px; }}
            li {{ margin-bottom: 4px; }}
            """
        )
        body.addWidget(self._browser, stretch=1)
        root.addLayout(body, stretch=1)

        if not self._articles:
            self._browser.setMarkdown(
                "# No FAQ Articles Yet\n\nAdd `.md` or `.html` guide files inside `docs/faq/` and they will appear here automatically."
            )
        else:
            for idx, art in enumerate(self._articles):
                variant = "aquamarine" if "drive" in art.path.stem.lower() else "violet"
                btn = MagicButton(art.title, theme, variant=variant, height=38)
                btn.clicked.connect(lambda _checked=False, a=art: self._open_article(a))
                sb_lay.addWidget(btn)
                if idx == 0:
                    self._open_article(art)
            sb_lay.addStretch(1)

    def _open_article(self, article: FaqArticle) -> None:
        try:
            content = article.path.read_text(encoding="utf-8")
            if article.is_html:
                self._browser.setHtml(content)
            else:
                self._browser.setMarkdown(content)
        except Exception as exc:
            self._browser.setPlainText(f"Could not open {article.path.name}: {exc}")
