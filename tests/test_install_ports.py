"""The installer's port check, with the tools a machine may lack or that show too little."""
from __future__ import annotations

import socket
import subprocess
from pathlib import Path

import pytest

INSTALL = Path(__file__).resolve().parents[1] / "install.sh"


@pytest.fixture
def in_use(tmp_path):
    """Runs port_in_use. *silent* tools answer nothing, as lsof does about other users' programs."""
    def check(port: int, *silent: str) -> bool:
        for tool in silent:
            (tmp_path / tool).write_text("#!/bin/sh\nexit 1\n")
            (tmp_path / tool).chmod(0o755)
        script = f'PATH="{tmp_path}:$PATH"; eval "$(sed -n "/^port_in_use/,/^}}/p" "{INSTALL}")"; port_in_use {port}'
        return subprocess.run(["bash", "-c", script]).returncode == 0

    return check


@pytest.mark.parametrize("silent", [(), ("lsof",), ("lsof", "ss")])
def test_an_occupied_port_is_noticed(in_use, silent):
    with socket.create_server(("127.0.0.1", 0)) as server:
        port = server.getsockname()[1]
        assert in_use(port, *silent)
    assert not in_use(port, *silent)
