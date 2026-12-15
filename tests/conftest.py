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


@pytest.fixture
def contract_case(request: pytest.FixtureRequest) -> dict[str, object]:
    if hasattr(request.config, "_contract_case"):
        return request.config._contract_case
    from basic_contract import select_fixture_path

    return {"fixture": select_fixture_path()}


def pytest_configure(config: pytest.Config) -> None:
    """在导入测试模块前封锁网络，并在会话清理阶段恢复原始函数。"""
    monkeypatch = pytest.MonkeyPatch()
    config.add_cleanup(monkeypatch.undo)

    def blocked(*args: object, **kwargs: object) -> NoReturn:
        pytest.fail("正式回归禁止网络和 DNS")

    for target, name in (
        (socket.socket, "connect"),
        (socket.socket, "connect_ex"),
        (socket, "create_connection"),
        (socket, "getaddrinfo"),
        (socket, "gethostbyname"),
        (socket, "gethostbyname_ex"),
        (socket, "gethostbyaddr"),
        (socket, "getnameinfo"),
        (socket.socket, "sendto"),
    ):
        monkeypatch.setattr(target, name, blocked)
