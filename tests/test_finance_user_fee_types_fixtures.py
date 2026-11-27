"""Complete real fixture; synthetic null/missing boundaries live in a separate test module."""
from __future__ import annotations

from pathlib import Path

from finance_user_fee_types_contract import validate_user_fee_types_response
from response_contract import load_json_bytes

ROOT = Path(__file__).resolve().parents[1]


def test_complete_fixture_keeps_original_wire_shape_and_zero_sort() -> None:
    fixture = load_json_bytes((ROOT / "tests/fixtures/finance/user_fee_types.json").read_bytes())
    assert set(fixture) == {"source", "endpoint", "response"}
    assert fixture["source"] == "local_raw"
    assert fixture["endpoint"] == "finance.UserFeeTypes"
    response = fixture["response"]
    assert set(response) == {"code", "msg", "data"}
    assert len(response["data"]) == 1
    assert response["data"][0] == {
        "id": 1000001, "sort": 0, "name": "示例费用类型", "fpoft_id": "300000000000000001",
    }
    parsed = validate_user_fee_types_response(response)
    assert parsed.message == "操作成功" and parsed.data[0].seq == 0
    assert parsed.response_count == parsed.total_count == len(response["data"])
