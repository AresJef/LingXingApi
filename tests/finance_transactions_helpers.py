"""Synthetic boundary input only; real fixture provenance is checked separately."""

from __future__ import annotations

from copy import deepcopy

from lingxingapi.finance.schema import Transaction


def synthetic_response() -> dict[str, object]:
    row = {
        field.validation_alias or name: deepcopy(field.examples[0])
        for name, field in Transaction.model_fields.items()
    }
    for key in ("id", "settlementId", "orderItemId", "removalShipmentItemId"):
        # A public helper zero may represent an observed empty wire identifier;
        # do not invent a one-character business identity "0" from that output.
        row[key] = "" if key != "id" and row[key] == 0 else str(row[key])
    # Public integer examples have already lost the wire string's padding.
    # Synthetic lifecycle sources use realistic positive digit widths instead
    # of pretending that those display integers are original wire identities.
    row.update(
        id="10000001",
        settlementId="10000000001",
        orderItemId="10000000000001",
        removalShipmentItemId="100000000000001",
    )
    row["currencyAmount"] = str(row["currencyAmount"])
    row.update(
        level1Index=0,
        level2Index=0,
        groupBeginDate="",
        groupEndDate="",
        taxWithholdingPeriodStartDate="",
        taxWithholdingPeriodEndDate="",
    )
    return {
        "code": 0,
        "msg": None,
        "data": {
            "records": [row],
            "total": 1,
            "size": 20,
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
