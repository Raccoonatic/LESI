# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    test_step3.py                                  ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 19:38:37 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/27 02:06:57 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

from pathlib import Path

from core.drive_keys import (
    clear_drive_keys,
    inspect_amulet_state,
    load_drive_key_fields,
    save_drive_key_fields,
)
from ui.assets import resource_path
from ui.faq_modal import discover_faq_articles, markdown_to_html
from ui.notifications import NotificationStore
from ui.theme import get_theme, list_themes


def test_notification_store_is_session_only_and_tracks_unread() -> None:
    store = NotificationStore()
    assert store.has_unread() is False
    assert store.items() == []

    first = store.add("Archive Complete", "Organized 12 files.", "Full log here.", kind="success")
    assert store.has_unread() is True
    assert len(store.items()) == 1

    store.mark_all_read()
    assert store.has_unread() is False

    second = store.add("Error", "Access denied.", "Detailed traceback.", kind="error")
    assert store.has_unread() is True
    assert store.items()[0].id == second.id

    store.dismiss(first.id)
    assert len(store.items()) == 1

    store.clear_all()
    assert store.items() == []
    assert store.has_unread() is False


def test_brand_assets_and_default_dark_theme_present() -> None:
    # silhouette.png was intentionally removed; main.png drives icons everywhere
    expected = ("banner.jpeg", "main.png", "favicon.png", "favicon.ico", "bw.png")
    for name in expected:
        assert resource_path(f".assets/{name}").exists(), f"Missing asset: {name}"
    assert not resource_path(".assets/silhouette.png").exists()

    themes = list_themes()
    assert len(themes) >= 1
    default = get_theme("midnight_slate")
    assert default.accent_gold == "#E8D5A3"
    assert default.btn_aquamarine.hover_bg != default.btn_aquamarine.rest_bg
    assert default.btn_magenta.hover_bg != default.btn_magenta.rest_bg


def test_drive_amulet_key_storage_and_states(tmp_path: Path) -> None:
    cred_file = tmp_path / "credentials.json"
    tok_file = tmp_path / "token.json"

    # 1. No keys -> dormant ("off")
    assert inspect_amulet_state(credentials_path=cred_file, token_path=tok_file).state == "off"

    # 2. Keys saved without token -> needs sign-in ("error" fiery orange-red)
    save_drive_key_fields(
        "12345.apps.googleusercontent.com",
        "super-secret",
        credentials_path=cred_file,
        token_path=tok_file,
    )
    cid, csec = load_drive_key_fields(cred_file)
    assert cid == "12345.apps.googleusercontent.com"
    assert csec == "super-secret"
    assert inspect_amulet_state(credentials_path=cred_file, token_path=tok_file).state == "error"

    # 3. Clearing keys returns Amulet to dormant ("off")
    clear_drive_keys(credentials_path=cred_file, token_path=tok_file)
    assert inspect_amulet_state(credentials_path=cred_file, token_path=tok_file).state == "off"


def test_faq_articles_discovered_from_docs_faq() -> None:
    articles = discover_faq_articles()
    assert len(articles) >= 4
    titles = [a.title.lower() for a in articles]
    assert any("google drive" in t for t in titles)

    # Confirm the Google Drive article renders into real HTML (no raw tag comments)
    drive_art = next(a for a in articles if "google drive" in a.title.lower())
    rendered = markdown_to_html(drive_art.path.read_text(encoding="utf-8"))
    assert "<h1>" in rendered
    assert "Google Drive" in rendered
    assert "<!-- tags:" not in rendered
