"""正式测试只使用当前项目 SDK，并禁止外部连接。"""

from __future__ import annotations

from collections.abc import Generator
from pluggy import Result
from typing import NoReturn
import socket
import sys
from pathlib import Path

import pytest

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(
    item: pytest.Item,
    call: pytest.CallInfo[None],
) -> Generator[None, Result[pytest.TestReport], None]:
    """正式 pytest 的失败报告只保留安全诊断；原异常仍供受控 runner 分类。"""
    from response_contract import ContractError

    report = (yield).get_result()
    if report.failed and call.excinfo:
        error = call.excinfo.value
        if isinstance(error, ContractError):
            report.longrepr = f"ContractError[{error.status}]:\n" + "\n".join(error.issues)
        elif item.name == "test_api_contract":
            report.longrepr = f"契约核验运行错误：{type(error).__name__}；未显示原始响应或异常输入"
        else:
            return
        # 捕获输出同样可能含输入；不把它附到失败报告。
        report.sections = []


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--marketplace-fixture",
        default=None,
        metavar="PATH",
        help="指定 Marketplace 脱敏样本；默认读取公开测试样本",
    )


@pytest.fixture
def contract_case(request: pytest.FixtureRequest) -> dict[str, object]:
    if hasattr(request.config, "_contract_case"):
        return request.config._contract_case
    from response_contract import select_fixture_path
    return {"fixture": select_fixture_path(request.config.getoption("--marketplace-fixture"))}


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    def blocked(*args: object, **kwargs: object) -> NoReturn:
        pytest.fail("正式回归禁止网络和 DNS")

    for target, name in (
        (socket.socket, "connect"),
        (socket.socket, "connect_ex"),
        (socket, "create_connection"),
        (socket, "getaddrinfo"),
    ):
        monkeypatch.setattr(target, name, blocked)
