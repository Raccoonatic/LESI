# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    main.py                                        ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 17:12:36 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/28 00:05:27 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #
from __future__ import annotations

import sys

from core.logger import get_logger, setup_logging


def main() -> None:
    setup_logging()
    logger = get_logger("main")

    def _log_unhandled(exc_type, exc_value, exc_tb) -> None:  # type: ignore[no-untyped-def]
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_tb)
            return
        logger.critical("Unhandled application error", exc_info=(exc_type, exc_value, exc_tb))
        sys.__excepthook__(exc_type, exc_value, exc_tb)

    sys.excepthook = _log_unhandled

    from PySide6.QtWidgets import QApplication

    from ui.app import LesiMainWindow
    from ui.single_instance import SingleInstanceGuard
    from ui.tooltips import FogTooltipFilter

    # Ensures Windows displays LESI's custom icon in the taskbar instead of Python's default icon
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Raccoonatic.LESI")
        except Exception:
            pass

    app = QApplication(sys.argv)
    app.setApplicationName("LESI")
    tooltip_filter = FogTooltipFilter(app)
    app.installEventFilter(tooltip_filter)

    def _on_quit() -> None:
        app.removeEventFilter(tooltip_filter)
        tooltip_filter.shutdown()

    app.aboutToQuit.connect(_on_quit)

    window: LesiMainWindow | None = None

    def _bring_to_front() -> None:
        if window is not None:
            window.showNormal()
            window.raise_()
            window.activateWindow()

    guard = SingleInstanceGuard(on_activate=_bring_to_front)
    if not guard.try_lock():
        logger.info("Another LESI window is already running; brought existing window to front.")
        sys.exit(0)

    logger.info("Launching LESI PySide6 desktop application.")
    window = LesiMainWindow()
    app.setWindowIcon(window.windowIcon())
    window.show()

    exit_code = app.exec()
    guard.release()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
