"""按改名前的字段声明独立解析相同 wire 数据，逐条核对当前公开值。"""

from __future__ import annotations

import json
from pathlib import Path

from documentation_contract import documentation_example, validate_output_structure
from lingxingapi.warehouse.api import WarehouseAPI
from pydantic import Field, create_model

from lingxingapi.ads import schema as ads
from lingxingapi.fba import schema as fba
from lingxingapi.fields import IntOrNone2Zero, StrOrNone2Blank
from lingxingapi.finance import schema as finance
from lingxingapi.product import schema as product
from lingxingapi.source import schema as source
from lingxingapi.tools import schema as tools
from lingxingapi.warehouse import schema as warehouse

# 响应、条目、旧名、新名、原键、旧类型。仅投影需要比较的旧字段。
RENAMES = (
    (fba.Shipments, fba.Shipment, "remark", "note", "remark", StrOrNone2Blank),
    (
        fba.ShipmentReceiptRecords,
        fba.ShipmentReceiptRecord,
        "received_time_local",
        "received_time_loc",
        "received_date_locale",
        StrOrNone2Blank,
    ),
    (
        finance.Transactions,
        finance.Transaction,
        "create_time_cnt",
        "create_time_cn",
        "gmtCreate",
        str,
    ),
    (
        finance.Transactions,
        finance.Transaction,
        "update_time_cnt",
        "update_time_cn",
        "gmtModified",
        str,
    ),
    (
        finance.ShipmentSettlements,
        finance.ShipmentSettlement,
        "update_time_cnt",
        "update_time_cn",
        "gmtModified",
        str,
    ),
    (
        source.FbaReturnOrders,
        source.FbaReturnOrder,
        "update_time_cnt",
        "update_time_cn",
        "gmt_modified",
        str,
    ),
    (
        tools.ProductAlerts,
        tools.ProductAlert,
        "skus",
        "items",
        "sku_list",
        list[tools.ProductAlertSku],
    ),
    (
        warehouse.WarehouseBins,
        warehouse.WarehouseBin,
        "skus",
        "items",
        "sku_fnsku",
        list[warehouse.WarehouseBinItem],
    ),
    (
        fba.PlacementOptions,
        fba.PlacementOptionExpirationOffsetRules,
        "fixed_offset",
        "is_fixed_offset",
        "fixedOffset",
        bool,
    ),
    (ads.Portfolios, ads.Portfolio, "in_budget", "is_in_budget", "in_budget", int),
    (
        ads.SpCampaigns,
        ads.SpCampaign,
        "premium_bid_adjustment",
        "has_premium_bid_adjustment",
        "premium_bid_adjustment",
        int,
    ),
    (
        ads.SbCampaigns,
        ads.SbCampaign,
        "bid_optimization",
        "is_bid_optimization_enabled",
        "bid_optimization",
        IntOrNone2Zero,
    ),
    (
        ads.SbCreatives,
        ads.SbCreativeConfig,
        "consent_to_translate",
        "has_translation_consent",
        "consentToTranslate",
        bool,
    ),
    (
        product.AuxiliaryMaterials,
        product.AuxiliaryQuote,
        "can_view_purchase_cost",
        "has_purchase_cost_permission",
        "has_cg_permission",
        int,
    ),
    (
        source.FbaInventory,
        source.FbaInventoryItem,
        "mfn_listing_exists",
        "has_mfn_listing",
        "mfn_listing_exists",
        str,
    ),
    (
        source.FbaInventory,
        source.FbaInventoryItem,
        "afn_listing_exists",
        "has_afn_listing",
        "afn_listing_exists",
        str,
    ),
)


def test_response_field_migration() -> None:
    endpoints = {}
    projections = {}
    counts = {}
    for response, model, old, new, wire, annotation in RENAMES:
        module = response.__module__.split(".")[-2]
        endpoint = f"{module}.{response.__name__}"
        endpoints[endpoint] = response
        assert old not in model.model_fields
        assert model.model_fields[new].validation_alias == wire
        default = False if model is ads.SbCreativeConfig else ...
        legacy = create_model(
            "Legacy", **{old: (annotation, Field(default, validation_alias=wire))}
        )
        projections.setdefault(endpoint, []).append((legacy, old, new))
        counts[new, model] = 0

    for path in sorted((Path(__file__).parent / "fixtures").rglob("*.json")):
        sample = json.loads(path.read_bytes())
        if not isinstance(sample, dict) or "response" not in sample:
            continue
        endpoint = sample.get("endpoint")
        if endpoint not in endpoints:
            continue
        raw = sample["response"]
        parsed = endpoints[endpoint].model_validate(raw)
        rows = raw["data"]
        if isinstance(rows, dict):
            rows = rows[parsed._flatten_key]
        for wire_row, row in zip(rows, parsed.data, strict=True):
            if endpoint == "fba.PlacementOptions":
                wire_row = wire_row["expiration"]["offset"]["rules"]
                row = row.expiration.offset.rules
            elif endpoint == "ads.SbCreatives":
                wire_row = wire_row["creative"]
                row = row.creative_config
            elif endpoint == "product.AuxiliaryMaterials":
                wire_row = wire_row.get("purchase_supplier_quote")
                if wire_row is None or wire_row == []:
                    assert row.aux_quote is None
                    continue
                row = row.aux_quote
            for legacy, old, new in projections[endpoint]:
                before = legacy.model_validate(wire_row)
                expected = getattr(before, old)
                actual = getattr(row, new)
                assert type(actual) is type(expected) and actual == expected, path
                assert row.model_dump()[new] == before.model_dump()[old]
                counts[new, type(row)] += 1

    # 仓位实采只有空页，另以官方形态的非空示例核对列表元素。
    _, shown = documentation_example(WarehouseAPI.WarehouseBins)
    wire_bin = validate_output_structure(shown, warehouse.WarehouseBins)["data"][0]
    [(legacy, old, new)] = projections["warehouse.WarehouseBins"]
    before = legacy.model_validate(wire_bin)
    current = warehouse.WarehouseBin.model_validate(wire_bin)
    assert current.items and current.items == before.skus
    assert current.model_dump()[new] == before.model_dump()[old]
    counts[new, type(current)] += 1
    assert all(counts.values())
