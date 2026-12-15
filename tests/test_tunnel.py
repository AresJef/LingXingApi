"""Offline SSH policy checks with synthetic host files and no socket access."""

from __future__ import annotations

import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest
from pydantic import ValidationError

from lingxingapi import AsyncSshSocksTunnel as Tunnel
from lingxingapi import AsyncSshSocksTunnelConfig as Config
from lingxingapi import tunnel


@pytest.mark.parametrize("policy", ["default", "custom", "disabled", "missing"])
def test_host_verification_policy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, policy: str
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    directory = tmp_path / ".ssh"
    directory.mkdir()
    (directory / "config").write_text("Host *\n    UserKnownHostsFile none\n")
    hosts = directory / ("custom" if policy == "custom" else "known_hosts")
    if policy != "missing":
        hosts.touch()
    config = Config(
        "example.invalid",
        "synthetic",
        verify_host_key=policy != "disabled",
        known_hosts="~/.ssh/custom" if policy == "custom" else None,
    )
    assert all(url.startswith("https://") for url in config.health_check_urls)
    connect = AsyncMock(side_effect=tunnel.asyncssh.HostKeyNotVerifiable("untrusted"))
    monkeypatch.setattr(tunnel.asyncssh, "connect", connect)
    if policy == "missing":
        with pytest.raises(FileNotFoundError):
            asyncio.run(Tunnel(config).start())
        connect.assert_not_awaited()
        return
    with pytest.raises(tunnel.asyncssh.HostKeyNotVerifiable):
        asyncio.run(Tunnel(config).start())
    assert connect.await_args.kwargs["known_hosts"] == (
        None if policy == "disabled" else str(hosts)
    )

    # 让 AsyncSSH 实际解析冲突配置，验证 connect 收到的参数优先于配置文件。
    options = tunnel.asyncssh.SSHClientConnectionOptions(
        host=config.server_host,
        username=config.server_user,
        client_keys=None,
        config=[directory / "config"],
        known_hosts=connect.await_args.kwargs["known_hosts"],
    )
    assert options.known_hosts == (None if policy == "disabled" else str(hosts))


def test_host_policy_conflicts() -> None:
    assert Config("example.invalid", "synthetic").verify_host_key is True
    with pytest.raises(ValidationError):
        Config(
            "example.invalid", "synthetic", verify_host_key=False, known_hosts="hosts"
        )
    with pytest.raises(ValidationError):
        Config("example.invalid", "synthetic", verify_host_key=0)


def test_health_check_disables_redirects(monkeypatch: pytest.MonkeyPatch) -> None:
    instance = Tunnel(Config("example.invalid", "synthetic"))
    monkeypatch.setattr(Tunnel, "proxy_url", "socks5://example.invalid:1080")
    monkeypatch.setattr(tunnel.ProxyConnector, "from_url", MagicMock())
    factory = MagicMock()
    monkeypatch.setattr(tunnel.aiohttp, "ClientSession", factory)
    session = factory.return_value.__aenter__.return_value
    session.get = MagicMock()
    response = session.get.return_value.__aenter__.return_value
    response.raise_for_status = MagicMock()
    response.text = AsyncMock(return_value="192.0.2.10")
    url = "https://example.invalid"
    assert asyncio.run(instance._fetch_outbound_ip(url, 1)) == "192.0.2.10"
    session.get.assert_called_once_with(url, allow_redirects=False)
