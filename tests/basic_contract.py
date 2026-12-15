"""基础数据样本选择与店铺改名专用契约。"""

from __future__ import annotations

from pathlib import Path

from response_contract import (
    ContractError,
    _validate_response,
    load_json_bytes,
    validate_response,
)

from lingxingapi.basic.schema import Marketplaces, RenameSellers, RenameSellersResult

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FIXTURE = ROOT / "tests/fixtures/basic/marketplaces.json"

RENAME_SELLERS_CONTRACT_NOTICE = (
    "RenameSellers 明确契约：仅忽略原始顶层 total；模型验证失败数为 0 时允许空 failure_detail。"
    "真实失败明细已观察到 sid=0、TEST 的店铺记录不存在；不代表其他失败原因已覆盖。"
)


def select_fixture_path(dataset: str | Path | None = None) -> Path:
    return DEFAULT_FIXTURE if dataset is None else Path(dataset).expanduser().resolve()


def rename_empty_detail(model: type, name: str, value: dict) -> bool:
    return (
        model is RenameSellers
        and name == "failure_detail"
        and value.get("success") == 1
        and value.get("failure") == 0
        and value[name] == []
    )


def _rename_exception(raw: object, parsed: RenameSellersResult) -> str | None:
    # 完整模型验证后才可豁免成功响应的空列表，null 明细仍须拒绝。
    if (
        type(raw) is dict
        and type(raw.get("data")) is dict
        and type(raw["data"].get("failure_detail")) is list
        and not raw["data"]["failure_detail"]
        and parsed.data.failure == 0
    ):
        return "$.data.failure_detail: 覆盖不足，空列表无法观察元素结构"
    return None


def check_rename_sellers_scenario(parsed: RenameSellersResult, scenario: str | None) -> None:
    """区分固定单项成功与 sid=0/TEST 的预期单项失败，不改变字段或类型规则。"""
    if scenario is None:
        return
    data = parsed.data
    if scenario == "success":
        valid = data.success == 1 and data.failure == 0 and not data.failure_detail
    elif scenario == "failure":
        valid = (
            data.success == 0
            and data.failure == 1
            and len(data.failure_detail) == 1
            and data.failure_detail[0].sid == 0
            and data.failure_detail[0].name == "TEST"
        )
    else:
        raise ContractError("input_error", ["未知 RenameSellers 场景"])
    if not valid:
        raise ContractError(
            "difference", [f"RenameSellers 场景不符：{scenario}；成功/失败计数或失败目标与固定请求不符"]
        )


def validate_rename_sellers_response(
    raw: object, *, direction: str = "input", scenario: str | None = None
) -> RenameSellersResult:
    """已确认的专用契约；可额外要求固定成功/失败场景。"""
    # total 是此接口获准忽略的原始字段；只构造核验视图，不修改 caller 或保存的数据。
    view = (
        {key: value for key, value in raw.items() if key != "total"}
        if direction == "input" and type(raw) is dict
        else raw
    )
    parsed = _validate_response(view, RenameSellersResult, direction=direction, exception=_rename_exception)
    check_rename_sellers_scenario(parsed, scenario)
    return parsed


def validate_fixture(path: Path) -> Marketplaces:
    fixture = load_json_bytes(path.read_bytes())
    if type(fixture) is not dict or fixture.get("source") not in {"live", "local_raw"}:
        raise ContractError("input_error", ["mock/synthetic 不能作为样本验收输入；local_raw 不证明真实来源"])
    if fixture.get("endpoint") != "basic.Marketplaces":
        raise ContractError("input_error", ["fixture 不是 basic.Marketplaces 响应"])
    return validate_response(fixture.get("response"), Marketplaces)


def validate_rename_sellers_fixture(path: Path, *, scenario: str | None = None) -> RenameSellersResult:
    """独立 RenameSellers fixture 入口，复用相同专用契约，不写样本。"""
    path = Path(path)
    if path.suffix != ".json" or path.is_symlink() or not path.is_file():
        raise ContractError("input_error", [f"RenameSellers fixture 不存在或不是普通 JSON 文件：{path}"])
    try:
        fixture = load_json_bytes(path.read_bytes())
    except OSError:
        raise ContractError("input_error", ["RenameSellers fixture 无法读取"]) from None
    if type(fixture) is not dict or fixture.get("source") not in {"live", "local_raw"}:
        raise ContractError("input_error", ["mock/synthetic 不能作为样本验收输入；local_raw 不证明真实来源"])
    if fixture.get("endpoint") != "basic.RenameSellers":
        raise ContractError("input_error", ["fixture 不是 basic.RenameSellers 响应"])
    return validate_rename_sellers_response(fixture.get("response"), scenario=scenario)
