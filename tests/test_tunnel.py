"""Offline SSH policy checks with synthetic host files and no socket access."""

from __future__ import annotations

import asyncio
import gc
import traceback
import warnings
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest
from pydantic import SecretStr, ValidationError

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


@pytest.mark.parametrize("positional", [True, False])
@pytest.mark.parametrize(
    "options, error_type",
    [
        ({"verify_host_key": False, "known_hosts": "hosts"}, "value_error"),
        ({"server_user": None}, "missing"),
        ({"server_port": 65536}, "less_than_equal"),
        ({"verify_host_key": 0}, "bool_type"),
        ({"unexpected": True}, "extra_forbidden"),
        ({"server_password": ["synthetic-password-marker"]}, "string_type"),
        ({"server_password": "   "}, "too_short"),
    ],
)
def test_password_validation_diagnostics(
    positional: bool, options: dict[str, object], error_type: str
) -> None:
    marker = "synthetic-password-marker"
    values = {"server_user": "synthetic", "server_password": marker, **options}
    with pytest.raises(ValidationError) as caught:
        if positional:
            Config(
                "example.invalid",
                values.pop("server_user"),
                values.pop("server_password"),
                **values,
            )
        else:
            Config(server_host="example.invalid", **values)
    error = caught.value
    assert error.errors()[0]["type"] == error_type
    assert marker not in str(error)
    assert marker not in repr(error)
    assert marker not in "".join(traceback.format_exception(error))
    assert marker not in repr(error.errors())


def test_password_and_custom_probe() -> None:
    url = "http://example.invalid/check"
    config = Config(
        "example.invalid",
        "synthetic",
        "  synthetic-password-marker  ",
        health_check_urls=url,
    )
    assert isinstance(config.server_password, SecretStr)
    assert config.server_password.get_secret_value() == "synthetic-password-marker"
    assert "server_password" not in repr(config)
    assert config.health_check_urls == (url,)


def test_invalid_local_port_timeout_leaves_no_unawaited_coroutine() -> None:
    instance = Tunnel(Config("example.invalid", "synthetic"))
    cases = (
        (0, ValueError),
        (-1, ValueError),
        (True, TypeError),
        (float("inf"), ValueError),
        (10**400, OverflowError),
    )
    with warnings.catch_warnings(record=True) as recorded:
        warnings.simplefilter("always")
        for timeout, expected in cases:
            with pytest.raises(expected) as caught:
                asyncio.run(instance.check_local_port(timeout))
            assert caught.type is expected
            del caught
        gc.collect()
    leaks = [
        warning.message
        for warning in recorded
        if issubclass(warning.category, RuntimeWarning)
        and "was never awaited" in str(warning.message)
    ]
    assert leaks == []


def test_outbound_probe_owns_separate_connector(monkeypatch: pytest.MonkeyPatch) -> None:
    class SharedTunnel(Tunnel):
        shared: tunnel.ProxyConnector

        def create_connector(self) -> tunnel.ProxyConnector:
            return self.shared

    url = "https://example.invalid/check"
    instance = SharedTunnel(Config("example.invalid", "synthetic", health_check_urls=url))
    instance._local_port = 1080
    get = MagicMock()
    response = get.return_value.__aenter__.return_value
    response.raise_for_status = MagicMock()
    response.text = AsyncMock(return_value="192.0.2.10")
    monkeypatch.setattr(tunnel.aiohttp.ClientSession, "get", get)

    async def check() -> None:
        instance.shared = Tunnel.create_connector(instance)
        connector = instance.create_connector()
        async with tunnel.aiohttp.ClientSession(connector=connector) as session:
            assert await instance.check_outbound_ip() == "192.0.2.10"
            get.assert_called_once_with(url, allow_redirects=False)
            assert instance.shared.closed is False
            assert session.closed is False
        assert instance.shared.closed is True
        assert session.closed is True

    asyncio.run(check())
