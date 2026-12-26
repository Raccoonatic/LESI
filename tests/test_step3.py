# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    test_step3.py                                  ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 19:38:37 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 19:38:45 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

from ui.assets import resource_path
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
    assert store.items()[0].id == second.id  # Newest first

    store.dismiss(first.id)
    assert len(store.items()) == 1

    store.clear_all()
    assert store.items() == []
    assert store.has_unread() is False


def test_brand_assets_and_default_dark_theme_present() -> None:
    expected = ("banner.jpeg", "main.png", "silhouette.png", "favicon.png", "favicon.ico", "bw.png")
    for name in expected:
        assert resource_path(f".assets/{name}").exists(), f"Missing asset: {name}"

    themes = list_themes()
    assert len(themes) >= 1
    default = get_theme("midnight_slate")
    assert default.btn_aquamarine.hover_bg != default.btn_aquamarine.rest_bg
    assert default.btn_magenta.hover_bg != default.btn_magenta.rest_bg
