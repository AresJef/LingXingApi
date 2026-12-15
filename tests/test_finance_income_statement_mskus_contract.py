"""MSKU endpoint synthetic contract boundaries; no private fixture publication."""
from __future__ import annotations

from lingxingapi.finance.schema import IncomeStatementMskus
from copy import deepcopy

import pytest
from lingxingapi.finance.schema import IncomeStatement, IncomeStatementMsku
from response_contract import ContractError
from finance_income_statement_mskus_contract import (
    ABSENT_DEFAULT_FIELDS, RAW_FIELDS, WIRE_FIELDS,
    validate_income_statement_mskus_response, validate_income_statement_mskus_output,
)


def complete() -> dict[str, object]:
    row = {field.validation_alias or field.alias or name: deepcopy(field.examples[0])
           for name, field in IncomeStatement.model_fields.items()}
    for key in ABSENT_DEFAULT_FIELDS | {"exchangeGainLoss"}:
        row.pop(key)
    row.update(id="synthetic-record", sid="10001",
               storeName="示例店铺", country="美国",
               countryCode="US", asin="B000000001", parentAsin="B000000002",
               msku="SKU0001", exchangeRate=1.0, cgPriceDetails=None,
               cgTransportCostsDetails="[]", cgOtherCostsDetails="null,", reportDateMonth="2026-10", localSku=None, localName=None,
               model=None, categoryName=None, brandName=None, itemName=None,
               smallImageUrl="", productDeveloperRealname=None,
               principalRealname="示例甲,示例乙", listingTagIds="101,102",
               isDisplayDetail=None, totalFbaAndFbmAmount=row["totalSalesAmount"],
               totalFbaAndFbmQuantity=row["totalSalesQuantity"])
    assert set(row) == RAW_FIELDS
    return {"code": 0, "msg": None, "data": {
        "records": [row, deepcopy(row)], "total": 2, "size": 20,
        "current": 1, "pages": 1, "orders": [], "optimizeCountSql": True,
        "hitCount": False, "countId": None, "maxLimit": None, "searchCount": True,
    }}


def diagnostic(raw: object) -> IncomeStatementMskus:
    return validate_income_statement_mskus_response(raw)


def test_approved_ignored_fields_remain_raw_without_public_fields_or_forced_equality() -> None:
    raw = complete()
    raw["data"]["records"][0].update(totalFbaAndFbmAmount=999.0, totalFbaAndFbmQuantity=999)
    before = deepcopy(raw)
    result = validate_income_statement_mskus_response(raw)
    assert raw == before
    assert not {"isDisplayDetail", "totalFbaAndFbmAmount", "totalFbaAndFbmQuantity", "reportDateMonth"} & result.data[0].model_dump().keys()


def test_all_fields_original_untouched_defaults_not_claimed_as_observed_zero() -> None:
    raw = complete()
    before = deepcopy(raw)
    parsed = diagnostic(raw)
    assert raw == before
    assert len(WIRE_FIELDS) == 216 and len(RAW_FIELDS) == 216
    assert len([f for f in IncomeStatementMsku.model_fields.values() if f.is_required()]) == 212
    for key in ABSENT_DEFAULT_FIELDS:
        assert key not in raw["data"]["records"][0]
        assert getattr(parsed.data[0], WIRE_FIELDS[key]) == 0.0
    assert parsed.response_count == parsed.total_count == 2
    assert list(parsed.model_dump()["data"][0]) == list(WIRE_FIELDS.values())
    validate_income_statement_mskus_output(parsed.model_dump())


@pytest.mark.parametrize("key", sorted(RAW_FIELDS))
def test_every_observed_wire_key_required_in_full_observation(key: str) -> None:
    raw = complete()
    del raw["data"]["records"][-1][key]
    with pytest.raises(ContractError):
        diagnostic(raw)


@pytest.mark.parametrize("scope", ["root", "page", "row"])
def test_unknown_key_is_not_ignored(scope: str) -> None:
    raw = complete()
    obj = {"root": raw, "page": raw["data"], "row": raw["data"]["records"][0]}[scope]
    obj["unapproved_unknown"] = None
    with pytest.raises(ContractError):
        diagnostic(raw)


@pytest.mark.parametrize("key", sorted(ABSENT_DEFAULT_FIELDS))
def test_filling_missing_wire_default_is_not_a_real_source_observation(key: str) -> None:
    raw = complete()
    raw["data"]["records"][0][key] = 0.0
    with pytest.raises(ContractError):
        diagnostic(raw)


@pytest.mark.parametrize("key", ["principalRealname", "listingTagIds"])
@pytest.mark.parametrize("value", [None, ""])
def test_four_csv_empty_normalization_and_requiredness(key: str, value: str | None) -> None:
    raw = complete()
    raw["data"]["records"][0][key] = value
    parsed = diagnostic(raw)
    assert getattr(parsed.data[0], WIRE_FIELDS[key]) == []
    assert raw["data"]["records"][0][key] == value


@pytest.mark.parametrize("key", ["principalRealname", "listingTagIds"])
def test_raw_csv_does_not_accept_public_list_inputs(key: str) -> None:
    raw = complete()
    raw["data"]["records"][0][key] = []
    with pytest.raises(ContractError):
        diagnostic(raw)


@pytest.mark.parametrize("key,value", [
    ("total", 1), ("size", False), ("current", -1), ("pages", "1"),
    ("orders", [{}]), ("countId", "unknown"), ("maxLimit", 1),
    ("optimizeCountSql", 1), ("hitCount", None), ("searchCount", "true"),
])
def test_page_boundaries(key: str, value: bool | int | list[dict[str, object]] | str | None) -> None:
    raw = complete()
    raw["data"][key] = value
    with pytest.raises(ContractError):
        diagnostic(raw)


def test_empty_records_preserve_nonzero_total() -> None:
    raw = complete()
    raw["data"]["records"] = []
    parsed = diagnostic(raw)
    assert parsed.response_count == 0 and parsed.total_count == 2


@pytest.mark.parametrize("key", ["sharedReceivablesDeductions", "sharedAmazonShippingChargeAdjustments"])
def test_approved_null_helper_preserves_null_source(key: str) -> None:
    raw = complete()
    raw["data"]["records"][0][key] = None
    parsed = diagnostic(raw)
    assert getattr(parsed.data[0], WIRE_FIELDS[key]) == 0.0
    assert raw["data"]["records"][0][key] is None


def test_invalid_currency_null_is_not_repaired() -> None:
    raw = complete()
    raw["data"]["records"][0].update(currencyCode=None, currencyIcon=None, totalSalesAmount=None)
    with pytest.raises(ContractError):
        diagnostic(raw)


@pytest.mark.parametrize("key,value", [
    ("sid", "10001"), ("product_sales", "1.0"),
    ("tag_ids", ["101", 102]), ("operator_names", "示例甲"),
])
def test_output_type_or_value_coercion_is_detected(key: str, value: list[int | str] | str) -> None:
    output = diagnostic(complete()).model_dump()
    output["data"][0][key] = value
    with pytest.raises(ContractError):
        validate_income_statement_mskus_output(output)


def test_output_missing_unknown_fields_and_bad_counts() -> None:
    output = diagnostic(complete()).model_dump()
    for key in WIRE_FIELDS.values():
        changed = deepcopy(output)
        del changed["data"][0][key]
        with pytest.raises(ContractError):
            validate_income_statement_mskus_output(changed)
    output["response_count"] = 1
    with pytest.raises(ContractError):
        validate_income_statement_mskus_output(output)



def test_msku_endpoint_and_model_are_explicit() -> None:
    from finance_income_statement_mskus_contract import ENDPOINT, ROUTE
    from lingxingapi.finance import route
    from lingxingapi.finance.schema import IncomeStatementMskus
    assert ENDPOINT == "finance.IncomeStatementMskus"
    assert ROUTE == route.INCOME_STATEMENT_MSKUS
    assert type(diagnostic(complete())) is IncomeStatementMskus


@pytest.mark.parametrize("scope,value", [
    ("root", []), ("page", []), ("records", {}), ("row", []),
    ("fees", {}), ("fees", [None]), ("fees", [{"fee_id": 1}]),
])
def test_full_container_and_nested_shape_are_checked(
    scope: str,
    value: dict[str, object] | list[dict[str, int] | None],
) -> None:
    raw = complete()
    if scope == "root":
        raw = value
    elif scope == "page":
        raw["data"] = value
    elif scope == "records":
        raw["data"]["records"] = value
    elif scope == "row":
        raw["data"]["records"][0] = value
    else:
        raw["data"]["records"][0]["otherFeeStr"] = value
    with pytest.raises(ContractError):
        diagnostic(raw)


@pytest.mark.parametrize("wire,public", [("cgPriceDetails", "purchase_cost_details"), ("cgTransportCostsDetails", "first_mile_cost_details"), ("cgOtherCostsDetails", "other_cost_details")])
@pytest.mark.parametrize("value", [None, "", "null,", "[{not-json}]"])
def test_cost_detail_strings_remain_opaque(wire: str, public: str, value: str | None) -> None:
    raw = complete()
    raw["data"]["records"][0][wire] = value
    parsed = diagnostic(raw)
    assert getattr(parsed.data[0], public) == ("" if value is None else value)
    assert raw["data"]["records"][0][wire] == value


@pytest.mark.parametrize(
    "msg, expected",
    [(None, "success"), ("success", "success"), ("操作成功", "操作成功"), ("", "")],
)
def test_response_message_round_trip(msg: str | None, expected: str) -> None:
    raw = complete()
    raw["msg"] = msg
    parsed = validate_income_statement_mskus_response(raw)
    output = parsed.model_dump()
    assert parsed.message == output["message"] == expected
    assert validate_income_statement_mskus_response(output, direction="output").message == expected


def test_reject_invalid_message_and_root_keys() -> None:
    raw = complete()
    for change in ({"msg": 123}, {"message": "success"}, {"unknown": 0}):
        with pytest.raises(ContractError):
            validate_income_statement_mskus_response({**raw, **change})
    output = validate_income_statement_mskus_response(raw).model_dump()
    for value in (None, 123):
        output["message"] = value
        with pytest.raises(ContractError):
            validate_income_statement_mskus_response(output, direction="output")
    del raw["msg"]
    with pytest.raises(ContractError):
        validate_income_statement_mskus_response(raw)
