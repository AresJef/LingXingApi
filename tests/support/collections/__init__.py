"""Offline relationships between checked-in, sanitized SDK fixtures."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from hashlib import sha256
from pathlib import Path
from typing import cast
import json
import re

from lingxingapi.base.param import Parameter
from lingxingapi.finance import param

from response_contract import ContractError
from sample_collection import same_data
from support.json_types import JSONObject

# Only these saved requests predate the current Parameter normalization.
_LEDGER_INTEGER_REFERENCES: frozenset[str] = frozenset(
    {"0013-reference-adjustment-int-p1", "0017-reference-numeric-receipt-int-p1"}
)
_CAMPAIGN_HISTORICAL_FIELDS: Mapping[str, str] = {
    "raw-ads-short-list": "ads_type",
    "raw-ads-lower-list": "ads_type",
    "raw-ads-space-short": "ads_type",
    "raw-ads-mixed-short": "ads_type",
    "raw-search-campaign-space": "search_type",
}


def _finance_wire(
    parameter: type[Parameter],
    label: str,
    target: JSONObject,
) -> JSONObject:
    historical = parameter is param.LedgerDetail and label in _LEDGER_INTEGER_REFERENCES
    expected_key = "historical_wire_request" if historical else "arguments"
    if set(target) != {"label", expected_key} or not isinstance(
        arguments := target[expected_key], dict
    ):
        raise ContractError("difference", [f"查询目标结构不符：{label}"])
    if historical:
        if type(arguments.get("referenceId")) is not int:
            raise ContractError(
                "difference", [f"历史 referenceId 必须保留整数类型：{label}"]
            )
        return arguments
    try:
        current = cast(JSONObject, parameter.model_validate_params(arguments))
    except (TypeError, ValueError):
        raise ContractError(
            "difference", [f"查询目标不符合当前 Parameter：{label}"]
        ) from None
    field = (
        _CAMPAIGN_HISTORICAL_FIELDS.get(label)
        if parameter is param.AdsCampaignInvoices
        else None
    )
    if field is None:
        return current
    # Same public argument values as captured on the wire, with the old search key.
    historical_wire = {
        "search_type" if key == "search_field" else key: value
        for key, value in arguments.items()
    }
    if (
        field not in current
        or field not in historical_wire
        or same_data(current[field], historical_wire[field])
        or not same_data(current, {**historical_wire, field: current[field]})
    ):
        raise ContractError("difference", [f"历史请求超出批准的单字段差异：{label}"])
    return historical_wire


def finance_fixture_path(manifest_path: Path, sample: JSONObject) -> Path:
    """Reject noncanonical fixture references before opening a sample file."""
    label, filename = sample.get("label"), sample.get("fixture")
    prefix = manifest_path.name.removesuffix("-manifest.json")
    if (
        not isinstance(label, str)
        or not isinstance(filename, str)
        or filename != f"{prefix}-{label}.json"
        or Path(filename).name != filename
    ):
        raise ContractError("difference", ["公开样本文件名与标签不符"])
    location = manifest_path.parent / filename
    if location.is_symlink() or not location.is_file():
        raise ContractError("difference", ["公开样本不是普通文件"])
    return location


def check_finance_collection(
    manifest: JSONObject,
    raws: Mapping[str, JSONObject],
    evaluate: Callable[
        [Mapping[str, JSONObject], Mapping[str, JSONObject]],
        tuple[dict[str, JSONObject], JSONObject],
    ],
    manifest_digest: str,
    *,
    parameter: type[Parameter],
    rows: Callable[[JSONObject], list[JSONObject]],
) -> None:
    """Bind targets and public record metadata, then recompute business evidence."""
    samples, targets = manifest.get("samples"), manifest.get("targets")
    if (
        not isinstance(samples, list)
        or not isinstance(targets, list)
        or len(samples) != len(targets)
    ):
        raise ContractError("difference", ["公开样本与查询目标数量不符"])
    endpoint = manifest.get("endpoint")
    if not isinstance(endpoint, str) or not endpoint.startswith("finance."):
        raise ContractError("difference", ["公开清单接口不符"])
    prefix = re.sub(r"(?<!^)(?=[A-Z])", "_", endpoint.split(".")[1]).lower()
    bodies: dict[str, JSONObject] = {}
    metadata: list[JSONObject] = []
    fields = {
        "label",
        "request",
        "next_token_from",
        "http_status",
        "scenario",
        "fixture",
        "sha256",
    }
    for sample, target in zip(samples, targets, strict=True):
        if (
            not isinstance(sample, dict)
            or set(sample) != fields
            or not isinstance(target, dict)
        ):
            raise ContractError("difference", ["公开样本或查询目标字段不符"])
        label, recorded = sample["label"], sample["request"]
        if (
            not isinstance(label, str)
            or label in bodies
            or label not in raws
            or target.get("label") != label
        ):
            raise ContractError("difference", ["公开查询目标与样本标签不一一对应"])
        if type(sample["http_status"]) is not int or sample["http_status"] != 200:
            raise ContractError("difference", [f"成功集合必须为 HTTP 200：{label}"])
        if sample["next_token_from"] is not None:
            raise ContractError("difference", [f"该财务集合不使用游标：{label}"])
        if sample["scenario"] != (None if rows(raws[label]) else "empty_expected"):
            raise ContractError("difference", [f"公开样本场景与响应不符：{label}"])
        if sample["fixture"] != f"{prefix}-{label}.json":
            raise ContractError("difference", [f"公开样本文件名与标签不符：{label}"])
        if not isinstance(recorded, dict) or not same_data(
            _finance_wire(parameter, label, target), recorded
        ):
            raise ContractError("difference", [f"公开查询目标与实际请求不符：{label}"])
        bodies[label] = recorded
        metadata.append(
            {key: value for key, value in sample.items() if key != "sha256"}
        )

    if tuple(raws) != tuple(bodies):
        raise ContractError("difference", ["公开请求与响应标签或顺序不符"])
    # Sample bytes and recomputable outcomes have their own independent validators.
    frozen = {
        key: value
        for key, value in manifest.items()
        if key not in {"samples", "checks", "coverage"}
    }
    frozen["samples"] = metadata
    encoded = json.dumps(
        frozen,
        sort_keys=True,
        ensure_ascii=True,
        allow_nan=False,
        separators=(",", ":"),
    ).encode()
    if sha256(encoded).hexdigest() != manifest_digest:
        raise ContractError("difference", ["公开证据元数据与冻结矩阵不符"])
    checks, coverage = evaluate(raws, bodies)
    if not same_data(checks, manifest["checks"]) or not same_data(
        coverage, manifest["coverage"]
    ):
        raise ContractError(
            "difference", ["公开样本重算的业务关系或覆盖摘要与清单不符"]
        )


def checked_request_bindings(
    manifest: JSONObject,
    raws: Mapping[str, JSONObject],
    digest: str,
    *,
    receipt_metadata: bool = False,
) -> dict[str, JSONObject]:
    """Check the frozen sanitized matrix without trusting its own recorded checks."""
    samples = manifest["samples"]
    bindings = [[sample["label"], sample["request"]] for sample in samples]
    summaries = (
        [
            [
                sample["label"],
                sample["request"],
                sample.get("scenario"),
                sample["fixture"],
                sample["http_status"],
            ]
            for sample in samples
        ]
        if receipt_metadata
        else bindings
    )
    public = [summaries, manifest.get("targets"), manifest.get("diagnostics")]
    encoded = json.dumps(
        public,
        sort_keys=True,
        ensure_ascii=True,
        allow_nan=False,
        separators=(",", ":"),
    ).encode()
    if sha256(encoded).hexdigest() != digest:
        raise ContractError("difference", ["公开请求、目标或诊断摘要与冻结矩阵不符"])
    bodies = {label: request for label, request in bindings}
    if set(raws) != bodies.keys() or len(bodies) != len(bindings):
        raise ContractError("difference", ["公开请求与响应标签不一一对应"])
    return bodies


def check_public_relationships(
    manifest: JSONObject,
    checks: Mapping[str, JSONObject],
    coverage: JSONObject | None,
) -> None:
    """Business outcomes are recomputed. Private-only diagnostic records are not reread."""
    diagnostic_labels = {item["label"] for item in manifest.get("diagnostics", [])}
    expected = {
        label: outcome
        for label, outcome in manifest["checks"].items()
        if label not in diagnostic_labels
    }
    if not same_data(checks, expected) or (
        coverage is not None and not same_data(coverage, manifest["coverage"])
    ):
        raise ContractError("difference", ["公开响应重算的业务关系或覆盖与清单不符"])
