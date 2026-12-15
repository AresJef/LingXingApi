"""Synthetic Settlement transport/collection inputs; never private captures."""

from __future__ import annotations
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
