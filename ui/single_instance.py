# **************************************************************************** #
#                                                                              #
#                                                    ▒▓              ▓▒        #
#    single_instance.py                             ▒▒ ▓▓▓        ▓▓▓ ▒▒       #
#                                                   ▒▒▒░░▒▒░▓░░▓░▒▒░░▒▒▒       #
#    By: Mapache <luis.torcate@huellatina.org>       █░  ░░░ ░░ ░░░  ░█        #
#                                                    ███████░░░░███████        #
#    Created: 2026/12/26 19:09:05 by Mapache        ░▒▒██ ▓  ██  ▓ ██▒▒░       #
#    Updated: 2026/12/26 19:31:52 by Mapache            ▒ ░██  ██░ ▒           #
#                                                          ██████              #
#                                                                              #
# **************************************************************************** #

from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import QObject
from PySide6.QtNetwork import QLocalServer, QLocalSocket


class SingleInstanceGuard(QObject):
    """
    Ensures only one LESI window runs at a time on Linux and Windows.
    If a second launch is attempted, notifies the running instance to raise itself.
    """

    def __init__(
        self,
        app_key: str = "lesi_desktop_single_instance_v1",
        on_activate: Optional[Callable[[], None]] = None,
    ) -> None:
        super().__init__()
        self._app_key = app_key
        self._on_activate = on_activate
        self._server: Optional[QLocalServer] = None

    def try_lock(self) -> bool:
        """Return True if this process owns the lock, False if another instance is active."""
        probe = QLocalSocket(self)
        probe.connectToServer(self._app_key)
        if probe.waitForConnected(250):
            probe.write(b"RAISE")
            probe.flush()
            probe.waitForBytesWritten(250)
            probe.disconnectFromServer()
            return False

        # Remove any stale socket left behind after an unclean crash
        QLocalServer.removeServer(self._app_key)

        server = QLocalServer(self)
        if not server.listen(self._app_key):
            return False

        server.newConnection.connect(self._handle_incoming)
        self._server = server
        return True

    def _handle_incoming(self) -> None:
        if self._server is None:
            return
        while self._server.hasPendingConnections():
            sock = self._server.nextPendingConnection()
            if sock is not None:
                sock.waitForReadyRead(100)
                sock.close()
                sock.deleteLater()
        if self._on_activate is not None:
            self._on_activate()

    def release(self) -> None:
        if self._server is not None:
            self._server.close()
            self._server = None
            QLocalServer.removeServer(self._app_key)
