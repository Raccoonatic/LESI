# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    main.py                                        ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 17:12:36 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 17:13:37 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

import sys

from core.logger import get_logger, setup_logging


def main() -> None:
    setup_logging()
    logger = get_logger("main")

    # Log any uncaught desktop crash to ~/.lesi/logs/lesi.log
    def _log_unhandled(exc_type, exc_value, exc_tb) -> None:  # type: ignore[no-untyped-def]
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_tb)
            return
        logger.critical("Unhandled application error", exc_info=(exc_type, exc_value, exc_tb))
        sys.__excepthook__(exc_type, exc_value, exc_tb)

    sys.excepthook = _log_unhandled

    logger.info("Launching LESI desktop application.")
    from ui.app import LesiApp

    app = LesiApp()
    app.mainloop()


if __name__ == "__main__":
    main()
