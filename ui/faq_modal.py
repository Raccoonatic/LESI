# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    faq_modal.py                                   ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 21:13:00 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/28 01:43:32 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #
from __future__ import annotations

import html
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QEasingCurve, QPoint, QRect, QRectF, QSize, Qt, QUrl, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QDesktopServices, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLayout,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from ui.assets import get_faq_dir
from ui.theme import ThemeSpec, get_font_families
from ui.widgets import GlassCard, GlowingTitleLabel, MagicButton, enable_smooth_scroll

_TAG_COMMENT_RE = re.compile(r"<!--\s*tags\s*:\s*([^>]+?)\s*-->", re.IGNORECASE)


@dataclass(frozen=True)
class FaqArticle:
    title: str
    path: Path
    is_html: bool
    excerpt: str = ""
    tags: tuple[str, ...] = ()
    raw_text: str = ""


def _strip_markdown(text: str) -> str:
    cleaned = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", text)
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cleaned)
    cleaned = re.sub(r"[`*_~>#]", "", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def _parse_article(path: Path) -> FaqArticle:
    is_html = path.suffix.lower() in (".html", ".htm")
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError:
        raw = ""

    # 1. Extract Title
    title = ""
    if not is_html:
        for line in raw.splitlines():
            s = line.strip()
            if s.startswith("# "):
                title = s[2:].strip()
                break
    else:
        m = re.search(r"<h1[^>]*>(.*?)</h1>", raw, re.IGNORECASE | re.DOTALL)
        if m:
            title = re.sub(r"<[^>]+>", "", m.group(1)).strip()

    if not title:
        title = re.sub(r"^\d+[_-]+", "", path.stem).replace("_", " ").replace("-", " ").title()

    # 2. Extract #tags from <!-- tags: drive, oauth, setup --> or auto-derive from filename/content
    tags: list[str] = []
    tag_match = _TAG_COMMENT_RE.search(raw)
    if tag_match:
        for part in tag_match.group(1).split(","):
            t = part.strip().lstrip("#").lower()
            if t and t not in tags:
                tags.append(t)
    else:
        stem_words = re.sub(r"^\d+[_-]+", "", path.stem).lower().replace("-", "_").split("_")
        stop = {"to", "and", "the", "of", "in", "a", "for"}
        tags = [w for w in stem_words if w and w not in stop][:5]

    # 3. Extract short plain-text excerpt from first body paragraph
    excerpt = ""
    if not is_html:
        body_lines: list[str] = []
        for line in raw.splitlines():
            s = line.strip()
            if not s or s.startswith("#") or s.startswith("<!--") or s.startswith(">") or s.startswith("- ") or re.match(r"^\d+\.\s", s):
                if body_lines:
                    break
                continue
            body_lines.append(s)
        excerpt = _strip_markdown(" ".join(body_lines))
    else:
        pm = re.search(r"<p[^>]*>(.*?)</p>", raw, re.IGNORECASE | re.DOTALL)
        if pm:
            excerpt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", pm.group(1))).strip()

    if len(excerpt) > 155:
        excerpt = excerpt[:152].rstrip() + "…"

    return FaqArticle(
        title=title,
        path=path,
        is_html=is_html,
        excerpt=excerpt or "Open this guide to read the full walkthrough.",
        tags=tuple(tags),
        raw_text=raw,
    )


def discover_faq_articles(faq_dir: Optional[Path] = None) -> list[FaqArticle]:
    """Scan docs/faq/ for Markdown and HTML articles, sorted alphabetically."""
    folder = faq_dir if faq_dir is not None else get_faq_dir()
    if not folder.exists():
        return []
    return [
        _parse_article(p)
        for p in sorted(folder.iterdir())
        if p.is_file() and p.suffix.lower() in (".md", ".html", ".htm")
    ]


class _FlowLayout(QLayout):
    """Lightweight wrapping flow layout so #tag pills wrap cleanly across rows."""

    def __init__(self, spacing: int = 6, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._items: list[object] = []
        self._spacing = spacing
        self.setContentsMargins(0, 0, 0, 0)

    def addItem(self, item) -> None:  # type: ignore[override]
        self._items.append(item)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index: int):  # type: ignore[override]
        if 0 <= index < len(self._items):
            return self._items[index]
        return None

    def takeAt(self, index: int):  # type: ignore[override]
        if 0 <= index < len(self._items):
            return self._items.pop(index)
        return None

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self._do_layout(QRect(0, 0, width, 0), test_only=True)

    def setGeometry(self, rect: QRect) -> None:  # type: ignore[override]
        super().setGeometry(rect)
        self._do_layout(rect, test_only=False)

    def sizeHint(self) -> QSize:
        return self.minimumSize()

    def minimumSize(self) -> QSize:
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())  # type: ignore[attr-defined]
        return size

    def _do_layout(self, rect: QRect, *, test_only: bool) -> int:
        x = rect.x()
        y = rect.y()
        line_h = 0
        for item in self._items:
            sz = item.sizeHint()  # type: ignore[attr-defined]
            next_x = x + sz.width() + self._spacing
            if next_x - self._spacing > rect.right() and line_h > 0:
                x = rect.x()
                y = y + line_h + self._spacing
                next_x = x + sz.width() + self._spacing
                line_h = 0
            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), sz))  # type: ignore[attr-defined]
            x = next_x
            line_h = max(line_h, sz.height())
        return y + line_h - rect.y()


class _FaqArticleCard(QWidget):
    """BRAW-inspired matte dark FAQ card with mint title, short excerpt, and clickable #tag pills."""

    articleClicked = Signal(object)  # FaqArticle
    tagClicked = Signal(str)         # tag text

    def __init__(self, article: FaqArticle, theme: ThemeSpec, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._article = article
        self._theme = theme
        self._hover_t = 0.0
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(188)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(190)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_hover)

        _, sans, _ = get_font_families()

        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(8)

        title = QLabel(article.title)
        title.setWordWrap(True)
        t_font = QFont(sans, 13)
        t_font.setWeight(QFont.Weight.Bold)
        title.setFont(t_font)
        # Crisp mint-teal accent inspired by BRAW cards
        title.setStyleSheet("color: #2DD4BF; background: transparent;")
        lay.addWidget(title)

        excerpt = QLabel(article.excerpt)
        excerpt.setWordWrap(True)
        excerpt.setStyleSheet(f"color: {theme.text_secondary}; font-size: 13px; background: transparent;")
        lay.addWidget(excerpt)

        lay.addStretch(1)

        if article.tags:
            tags_host = QWidget()
            tags_host.setStyleSheet("background: transparent;")
            flow = _FlowLayout(spacing=6, parent=tags_host)
            for tag in article.tags[:6]:
                pill = QPushButton(f"#{tag}")
                pill.setCursor(Qt.CursorShape.PointingHandCursor)
                pill.setStyleSheet(
                    """
                    QPushButton {
                        background-color: rgba(34, 46, 70, 210);
                        color: #9FB2CE;
                        border: 1px solid rgba(110, 134, 175, 55);
                        border-radius: 10px;
                        padding: 3px 9px;
                        font-size: 11px;
                        font-weight: 600;
                    }
                    QPushButton:hover {
                        background-color: rgba(45, 212, 191, 45);
                        color: #A7F3D0;
                        border: 1px solid rgba(45, 212, 191, 160);
                    }
                    """
                )
                pill.clicked.connect(lambda _c=False, t=tag: self.tagClicked.emit(t))
                flow.addWidget(pill)
            lay.addWidget(tags_host)

    def _on_hover(self, v: float) -> None:
        self._hover_t = float(v)
        self.update()

    def enterEvent(self, event) -> None:  # type: ignore[override]
        self._anim.stop()
        self._anim.setStartValue(self._hover_t)
        self._anim.setEndValue(1.0)
        self._anim.start()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # type: ignore[override]
        self._anim.stop()
        self._anim.setStartValue(self._hover_t)
        self._anim.setEndValue(0.0)
        self._anim.start()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            self.articleClicked.emit(self._article)
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(self.rect()).adjusted(2.0, 2.0, -2.0, -2.0)
        radius = 15.0
        t = self._hover_t

        path = QPainterPath()
        path.addRoundedRect(rect, radius, radius)

        grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
        grad.setColorAt(0.0, QColor(int(20 + 8 * t), int(27 + 10 * t), int(44 + 12 * t), 220))
        grad.setColorAt(1.0, QColor(int(14 + 6 * t), int(19 + 8 * t), int(33 + 10 * t), 232))
        painter.fillPath(path, grad)

        border_c = QColor(45, 212, 191, int(48 + 135 * t)) if t > 0.05 else QColor(125, 145, 185, 48)
        painter.setPen(QPen(border_c, 1.1 + 0.5 * t))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)


class FaqDialogCard(GlassCard):
    """
    BRAW-inspired borderless frosted FAQ hub:
      - Page 0: Header card with Search bar + 3-column grid of excerpt & #tag cards
      - Page 1: Full-footprint article reader with '← Back to FAQ'
    """

    closed = Signal()

    def __init__(
        self,
        theme: ThemeSpec,
        *,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(theme, radius=18, strong=True, border_override=None, parent=parent)
        self._theme = theme
        self._articles = discover_faq_articles()
        self._current_cols = 0
        self.setMinimumSize(640, 440)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        serif, sans, mono = get_font_families()

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(12)

        self._stack = QStackedWidget()
        self._stack.setStyleSheet("background: transparent;")
        root.addWidget(self._stack, stretch=1)

        # ==================== PAGE 0: HEADER + SEARCH + 3-COL GRID ====================
        grid_page = QWidget()
        grid_page.setStyleSheet("background: transparent;")
        g_root = QVBoxLayout(grid_page)
        g_root.setContentsMargins(0, 0, 0, 0)
        g_root.setSpacing(14)

        # Top header card (matches BRAW top search block)
        header_card = GlassCard(theme, radius=15, strong=False)
        h_lay = QVBoxLayout(header_card)
        h_lay.setContentsMargins(20, 14, 20, 16)
        h_lay.setSpacing(6)

        title_row = QHBoxLayout()
        faq_title = GlowingTitleLabel(
            "FAQ",
            color="#A4E0D8",
            glow_color="#0EF0BF",
            font_size=26,
            align_left=True,
        )
        title_row.addWidget(faq_title, stretch=1)

        close_btn = MagicButton("Close", theme, variant="magenta", height=34)
        close_btn.setFixedWidth(104)
        close_btn.clicked.connect(self.closed.emit)
        title_row.addWidget(close_btn)
        h_lay.addLayout(title_row)

        sub = QLabel("Plain-language guides and troubleshooting stored offline inside LESI.")
        sub.setStyleSheet(f"color: {theme.text_muted}; font-size: 13px; background: transparent;")
        h_lay.addWidget(sub)

        search_row = QHBoxLayout()
        search_row.setSpacing(10)

        self._search_edit = QLineEdit()
        self._search_edit.setPlaceholderText("Search topics (e.g., drive, amulet, templates, undo, uncharted)…")
        self._search_edit.setFixedHeight(42)
        self._search_edit.textChanged.connect(self._render_grid)
        search_row.addWidget(self._search_edit, stretch=1)

        search_btn = MagicButton("Search", theme, variant="aquamarine", height=36)
        search_btn.setFixedWidth(110)
        search_btn.clicked.connect(lambda: self._render_grid(self._search_edit.text()))
        search_row.addWidget(search_btn)
        h_lay.addLayout(search_row)

        g_root.addWidget(header_card)

        # Scrollable 3-column grid
        grid_scroll = QScrollArea()
        grid_scroll.setWidgetResizable(True)
        self._grid_host = QWidget()
        self._grid_host.setStyleSheet("background: transparent;")
        self._grid_layout = QGridLayout(self._grid_host)
        self._grid_layout.setContentsMargins(2, 2, 6, 4)
        self._grid_layout.setSpacing(14)
        self._grid_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        grid_scroll.setWidget(self._grid_host)
        enable_smooth_scroll(grid_scroll)
        g_root.addWidget(grid_scroll, stretch=1)

        self._stack.addWidget(grid_page)

        # ==================== PAGE 1: FULL ARTICLE READER ====================
        reader_page = QWidget()
        reader_page.setStyleSheet("background: transparent;")
        r_root = QVBoxLayout(reader_page)
        r_root.setContentsMargins(0, 0, 0, 0)
        r_root.setSpacing(12)

        r_head = QHBoxLayout()
        back_btn = MagicButton("←  Back to FAQ", theme, variant="violet", height=36)
        back_btn.setFixedWidth(164)
        back_btn.clicked.connect(lambda: self._stack.setCurrentIndex(0))
        r_head.addWidget(back_btn)

        r_head.addStretch(1)

        r_close_btn = MagicButton("Close", theme, variant="magenta", height=36)
        r_close_btn.setFixedWidth(104)
        r_close_btn.clicked.connect(self.closed.emit)
        r_head.addWidget(r_close_btn)
        r_root.addLayout(r_head)

        self._browser = QTextBrowser()
        self._browser.setOpenExternalLinks(False)
        self._browser.setOpenLinks(False)
        self._browser.anchorClicked.connect(self._on_anchor_clicked)
        self._browser.setSearchPaths([str(get_faq_dir())])
        self._browser.setStyleSheet(
            f"""
            QTextBrowser {{
                background-color: rgba(13, 18, 32, 215);
                color: {theme.text_primary};
                border: none;
                border-radius: 14px;
                padding: 22px;
                font-family: "{sans}";
                font-size: 15px;
            }}
            """
        )
        self._browser.document().setDefaultStyleSheet(
            f"""
            h1 {{ color: #2DD4BF; font-family: "{serif}"; font-size: 24px; margin-bottom: 12px; }}
            h2 {{ color: {theme.accent_ochre}; font-family: "{serif}"; font-size: 18px; margin-top: 16px; }}
            h3 {{ color: {theme.accent_purple_soft}; font-family: "{serif}"; font-size: 15px; }}
            a {{ color: {theme.accent_blue_fire}; }}
            code {{ background-color: rgba(34, 46, 70, 200); color: {theme.accent_ochre}; font-family: "{mono}"; padding: 2px 6px; }}
            blockquote {{ color: {theme.accent_ochre}; margin-left: 12px; padding-left: 12px; }}
            li {{ margin-bottom: 6px; }}
            table {{ border-collapse: collapse; margin: 12px 0; width: 100%; }}
            th {{ background-color: rgba(45, 212, 191, 35); color: #2DD4BF; text-align: left; padding: 8px 10px; border-bottom: 1px solid rgba(45, 212, 191, 90); }}
            td {{ padding: 7px 10px; border-bottom: 1px solid rgba(125, 145, 185, 40); }}
            """
        )
        enable_smooth_scroll(self._browser)
        r_root.addWidget(self._browser, stretch=1)
        self._stack.addWidget(reader_page)

        self._render_grid("")

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        w = self.width()
        target_cols = 4 if w >= 1280 else (3 if w >= 820 else 2)
        if target_cols != self._current_cols and hasattr(self, "_search_edit"):
            self._render_grid(self._search_edit.text())

    def _on_tag_clicked(self, tag: str) -> None:
        self._search_edit.setText(f"#{tag}")

    def _render_grid(self, query_text: str) -> None:
        while self._grid_layout.count() > 0:
            item = self._grid_layout.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()

        q = query_text.strip().lower().lstrip("#")
        if q:
            filtered = [
                a for a in self._articles
                if q in a.title.lower()
                or q in a.excerpt.lower()
                or any(q in t for t in a.tags)
                or q in a.raw_text.lower()
            ]
        else:
            filtered = list(self._articles)

        w = self.width()
        cols = 4 if w >= 1280 else (3 if w >= 820 else 2)
        self._current_cols = cols
        for c in range(4):
            self._grid_layout.setColumnStretch(c, 1 if c < cols else 0)

        if not filtered:
            empty = QLabel(f"No FAQ guides matched “{query_text.strip()}”.")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet(f"color: {self._theme.text_muted}; font-size: 15px; padding: 36px; background: transparent;")
            self._grid_layout.addWidget(empty, 0, 0, 1, cols)
            return

        for idx, art in enumerate(filtered):
            card = _FaqArticleCard(art, self._theme)
            card.articleClicked.connect(self._open_article)
            card.tagClicked.connect(self._on_tag_clicked)
            self._grid_layout.addWidget(card, idx // cols, idx % cols)

    def _on_anchor_clicked(self, url: QUrl) -> None:
        raw = url.toString()
        if raw.startswith(("http://", "https://", "mailto:")):
            QDesktopServices.openUrl(url)
            return
        target_name = Path(raw).name.lower()
        for art in self._articles:
            if art.path.name.lower() == target_name:
                self._open_article(art)
                return

    def _open_article(self, article: FaqArticle) -> None:
        try:
            content = article.path.read_text(encoding="utf-8")
            if article.is_html:
                self._browser.setHtml(content)
            else:
                self._browser.setHtml(markdown_to_html(content))
        except Exception as exc:
            self._browser.setPlainText(f"Could not open {article.path.name}: {exc}")
        self._stack.setCurrentIndex(1)


def _format_inline_md(text: str) -> str:
    """Convert inline Markdown (images, links, code, bold, italic) to safe HTML."""
    escaped = html.escape(text)
    escaped = re.sub(
        r"!\[([^\]]*)\]\(([^)]+)\)",
        r'<div style="margin:10px 0;"><img src="\2" alt="\1" style="max-width:100%;"></div>',
        escaped,
    )
    escaped = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', escaped)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", escaped)
    escaped = re.sub(r"\*([^*]+)\*", r"<i>\1</i>", escaped)
    return escaped


_STANDALONE_IMG_RE = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)$")


def _render_img_tag(alt_spec: str, src: str) -> str:
    """Parse ![Alt|width](src) into an <img> tag with optional width."""
    width_attr = ""
    alt_text = alt_spec
    if "|" in alt_spec:
        parts = alt_spec.rsplit("|", 1)
        if parts[1].strip().isdigit():
            alt_text = parts[0].strip()
            width_attr = f' width="{parts[1].strip()}"'
    return f'<img src="{html.escape(src.strip())}" alt="{html.escape(alt_text)}"{width_attr}>'


def markdown_to_html(md_text: str) -> str:
    """Convert a docs/faq/*.md article into clean HTML for QTextBrowser."""
    cleaned = _TAG_COMMENT_RE.sub("", md_text)

    out: list[str] = []
    in_ul = False
    in_ol = False
    in_quote = False
    pending_imgs: list[tuple[str, str]] = []

    table_rows: list[list[str]] = []

    def flush_table() -> None:
        if not table_rows:
            return
        header = table_rows[0]
        body_rows = table_rows[1:]
        th_cells = "".join(f"<th>{_format_inline_md(c)}</th>" for c in header)
        trs = [f"<tr>{th_cells}</tr>"]
        for row in body_rows:
            tds = "".join(f"<td>{_format_inline_md(c)}</td>" for c in row)
            trs.append(f"<tr>{tds}</tr>")
        out.append(f'<table>{"".join(trs)}</table>')
        table_rows.clear()

    def flush_images() -> None:
        if not pending_imgs:
            return
        if len(pending_imgs) == 1:
            alt_s, src = pending_imgs[0]
            out.append(f'<div align="center" style="margin: 12px 0;">{_render_img_tag(alt_s, src)}</div>')
        else:
            cells = "".join(
                f'<td align="center" valign="middle" style="padding: 6px;">{_render_img_tag(a, s)}</td>'
                for a, s in pending_imgs
            )
            out.append(
                f'<table align="center" cellspacing="8" style="margin: 12px auto;"><tr>{cells}</tr></table>'
            )
        pending_imgs.clear()

    def close_blocks() -> None:
        nonlocal in_ul, in_ol, in_quote
        flush_images()
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False
        if in_quote:
            out.append("</blockquote>")
            in_quote = False

    for raw_line in cleaned.splitlines():
        line = raw_line.strip()
        if not line:
            close_blocks()
            continue

        img_match = _STANDALONE_IMG_RE.match(line)
        if img_match:
            if in_ul or in_ol or in_quote:
                # Close list/quote without clearing pending_imgs
                if in_ul:
                    out.append("</ul>")
                    in_ul = False
                if in_ol:
                    out.append("</ol>")
                    in_ol = False
                if in_quote:
                    out.append("</blockquote>")
                    in_quote = False
            pending_imgs.append((img_match.group(1), img_match.group(2)))
            continue

        flush_images()

        if line.startswith("### "):
            close_blocks()
            out.append(f"<h3>{_format_inline_md(line[4:])}</h3>")
        elif line.startswith("## "):
            close_blocks()
            out.append(f"<h2>{_format_inline_md(line[3:])}</h2>")
        elif line.startswith("# "):
            close_blocks()
            out.append(f"<h1>{_format_inline_md(line[2:])}</h1>")
        elif line.startswith(">"):
            if in_ul or in_ol:
                close_blocks()
            if not in_quote:
                out.append("<blockquote>")
                in_quote = True
            out.append(f"<p>{_format_inline_md(line.lstrip('>').strip())}</p>")
        elif line.startswith("- ") or line.startswith("* "):
            if in_ol or in_quote:
                close_blocks()
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{_format_inline_md(line[2:].strip())}</li>")
        elif (ol_match := re.match(r"^(\d+)\.\s+(.+)$", line)):
            if in_ul or in_quote:
                close_blocks()
            if not in_ol:
                out.append(f'<ol start="{ol_match.group(1)}">')
                in_ol = True
            out.append(f"<li>{_format_inline_md(ol_match.group(2))}</li>")
        else:
            close_blocks()
            out.append(f"<p>{_format_inline_md(line)}</p>")

    close_blocks()
    return "\n".join(out)
