"""Current full formal fixtures; no binding to static documentation values."""

from __future__ import annotations

from support.collections import check_finance_collection, finance_fixture_path
from support.collections.finance_ledger_detail import (
    collection_evidence,
    rows as response_rows,
)
from lingxingapi.finance import param

import hashlib
import json
from pathlib import Path
import warnings

import pytest

from finance_ledger_detail_contract import validate_ledger_detail_response


class LedgerDetailPaginationWarning(UserWarning):
    """已验证窗口中的特殊分页语义提示，不代替真实契约失败。"""


def test_all_current_fixtures_sha_complete_contract_and_collection() -> None:
    manifest_path = (
        Path(__file__).parent
        / "fixtures/finance/ledger_detail/ledger_detail-manifest.json"
    )
    manifest = json.loads(manifest_path.read_bytes())
    responses = {}
    for entry in manifest["samples"]:
        data = finance_fixture_path(manifest_path, entry).read_bytes()
        assert hashlib.sha256(data).hexdigest() == entry["sha256"]
        source = json.loads(data)
        assert set(source) == {"source", "endpoint", "response"}
        assert (
            source["source"] == "local_raw"
            and source["endpoint"] == "finance.LedgerDetail"
        )
        validate_ledger_detail_response(source["response"])
        responses[entry["label"]] = source["response"]
    check_finance_collection(
        manifest,
        responses,
        collection_evidence,
        "dcb658e07ef4fa106bc6b50ffc7d7df4d15b179fcaffcc5bcfe65bf3e23cc107",
        parameter=param.LedgerDetail,
        rows=response_rows,
    )
    assert len(responses) == len(manifest["samples"])
    records = {label: raw["data"]["records"] for label, raw in responses.items()}
    assert records["baseline-before"] == records["baseline-after"]
    assert (
        records["pagination-expanded-baseline-before"]
        == records["pagination-expanded-baseline-after"]
    )
    assert tuple(responses) == tuple(entry["label"] for entry in manifest["samples"])
    warnings.warn(
        "finance.LedgerDetail：分页语义提示，offset 不是精确行偏移；"
        "服务端结合 offset 与 length 确定整页。请保持 length 不变，"
        "并按 length 的倍数递增 offset；改变 length 或使用非整页 offset 可能重复读取，"
        "offset 达到 total 不一定为空页。当前固定窗口的固定页长完整拼接及复读已通过；"
        "此提示不将实际契约错误降级为警告，也不保证所有账号、日期或未来服务端行为。",
        LedgerDetailPaginationWarning,
        stacklevel=1,
    )


def test_formal_fixture_collection_emits_one_pagination_semantics_warning() -> None:
    with warnings.catch_warnings(record=True) as emitted:
        warnings.simplefilter("always")
        test_all_current_fixtures_sha_complete_contract_and_collection()
    assert len(emitted) == 1
    assert emitted[0].category is LedgerDetailPaginationWarning
    message = str(emitted[0].message)
    for text in (
        "finance.LedgerDetail",
        "offset 不是精确行偏移",
        "保持 length 不变",
        "按 length 的倍数递增 offset",
        "offset 达到 total 不一定为空页",
        "固定页长完整拼接及复读已通过",
        "不将实际契约错误降级为警告",
    ):
        assert text in message


@pytest.mark.parametrize(
    "change",
    [
        "fixture-sha",
        "response-schema",
        "page-relation",
        "reference-drift",
        "original-page-order",
    ],
)
def test_invalid_fixture_collection_fails_before_pagination_warning(
    monkeypatch: pytest.MonkeyPatch,
    change: str,
) -> None:
    """Mutate read copies only; each actual validation failure must still escape."""
    from response_contract import ContractError

    manifest_path = (
        Path(__file__).parent
        / "fixtures/finance/ledger_detail/ledger_detail-manifest.json"
    )
    manifest = json.loads(manifest_path.read_bytes())
    label = "baseline-after" if change == "reference-drift" else "length50-offset50"
    if change == "original-page-order":
        label = "0022-mapping-baseline-p2"
    entry = next(item for item in manifest["samples"] if item["label"] == label)
    fixture_path = finance_fixture_path(manifest_path, entry)
    content = fixture_path.read_bytes()
    if change == "fixture-sha":
        content += b"\n"
    else:
        source = json.loads(content)
        records = source["response"]["data"]["records"]
        record = records[0]
        if change == "response-schema":
            del record["quantity"]
        elif change == "original-page-order":
            assert records[0] != records[1]
            records[0], records[1] = records[1], records[0]
        else:
            record["quantity"] += 1
        content = json.dumps(source, ensure_ascii=False).encode()
        entry["sha256"] = hashlib.sha256(content).hexdigest()
    replacements = {
        manifest_path: json.dumps(manifest, ensure_ascii=False).encode(),
        fixture_path: content,
    }
    original_read = Path.read_bytes

    def read_copy(path: Path) -> bytes:
        return replacements[path] if path in replacements else original_read(path)

    monkeypatch.setattr(Path, "read_bytes", read_copy)
    error = AssertionError if change == "fixture-sha" else ContractError
    with warnings.catch_warnings(record=True) as emitted:
        warnings.simplefilter("always")
        with pytest.raises(error):
            test_all_current_fixtures_sha_complete_contract_and_collection()
    assert emitted == []


def test_historical_reference_id_cannot_be_coerced_to_current_parameter(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from response_contract import ContractError

    manifest_path = (
        Path(__file__).parent
        / "fixtures/finance/ledger_detail/ledger_detail-manifest.json"
    )
    read = Path.read_bytes
    manifest = json.loads(read(manifest_path))
    target = next(
        item
        for item in manifest["targets"]
        if item["label"] == "0013-reference-adjustment-int-p1"
    )
    wire = target["historical_wire_request"]
    assert type(wire["referenceId"]) is int
    wire["referenceId"] = str(wire["referenceId"])

    def read_copy(path: Path) -> bytes:
        return json.dumps(manifest).encode() if path == manifest_path else read(path)

    monkeypatch.setattr(Path, "read_bytes", read_copy)
    with warnings.catch_warnings(record=True) as emitted:
        warnings.simplefilter("always")
        with pytest.raises(ContractError, match="历史 referenceId 必须保留整数类型"):
            test_all_current_fixtures_sha_complete_contract_and_collection()
    assert not emitted
