"""Synthetic Settlement transport/collection inputs; never private captures."""

from __future__ import annotations
from collections.abc import Callable
from support.json_types import JSONObject
from support.json_types import JSONValue
import pytest
from copy import deepcopy
from pathlib import Path
import hashlib
from test_finance_settlements_reconciliation import (
    settlement_values,
    month_values,
    account_info_values,
)


def synthetic_response() -> dict[str, object]:
    row = settlement_values({"2026-11": month_values()})
    row.update(
        sid=10001,
        sellerId="A000000000001",
        id="SYNTHETIC000001",
        settlementId="10000000001",
        financialEventGroupId="10000000-0000-0000-0000-000000000001",
        accountTail="0123",
        traceId="SYNTHETIC_TRACE",
        bucket="synthetic-bucket",
        s3FileKey="synthetic/path.txt",
        customerCountryCode="",
    )
    row["accountInfo"] = account_info_values()
    return {
        "code": 0,
        "msg": None,
        "data": {
            "records": [row],
            "total": 1,
            "size": 200,
            "current": 1,
            "pages": 1,
            "orders": [],
            "optimizeCountSql": True,
            "hitCount": False,
            "countId": None,
            "maxLimit": None,
            "searchCount": True,
        },
    }




async def capture_collection(
    directory: Path,
    write: Callable[[Path, bytes], None],
    *,
    phase: Callable[[str], None]=lambda text: None,
    monkeypatch: pytest.MonkeyPatch,
) -> JSONObject:
    import finance_settlements as adapter

    install_collection_sources(
        directory.parent / "synthetic-settlement-sources", monkeypatch
    )
    return await adapter.import_saved(directory=directory, write=write, phase=phase)
