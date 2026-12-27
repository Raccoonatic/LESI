# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    main.py                                        ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 17:12:36 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/27 20:27:09 by Mapache            ▒ ░██  ██░ ▒           #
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

    app = QApplication(sys.argv)
    app.setApplicationName("LESI")
    tooltip_filter = FogTooltipFilter(app)
    app.installEventFilter(tooltip_filter)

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
    window.show()

    exit_code = app.exec()
    guard.release()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
