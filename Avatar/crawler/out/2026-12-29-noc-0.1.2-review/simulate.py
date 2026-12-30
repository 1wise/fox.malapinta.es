#!/usr/bin/env python3
"""Run synthetic unit tests with Python network entry points blocked."""
import socket
import unittest
from pathlib import Path
from unittest.mock import patch


def blocked(*args, **kwargs):
    raise AssertionError('SIMULATION: network access forbidden')

if __name__ == '__main__':
    with patch.object(socket, 'getaddrinfo', blocked), patch.object(socket, 'create_connection', blocked), patch.object(socket.socket, 'connect', blocked), patch.object(socket.socket, 'connect_ex', blocked), patch.object(socket.socket, 'sendto', blocked):
        suite = unittest.defaultTestLoader.discover(str(Path(__file__).parent / 'tests'))
        result = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)
