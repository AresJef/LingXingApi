from __future__ import annotations

import pytest
from pydantic import ValidationError

from lingxingapi.warehourse.schema import (
    SellerInventoryBinItem,
    SellerInventoryItem,
    ThirdPartyInventory,
)


def test_both_inventory_items_share_the_same_third_party_model() -> None:
    for item in (SellerInventoryItem, SellerInventoryBinItem):
        field = item.model_fields["third_party_inventory"]
        assert field.annotation is ThirdPartyInventory
        assert field.validation_alias == "third_inventory"


def test_missing_inventory_comparisons_use_independent_empty_lists() -> None:
    first = ThirdPartyInventory.model_validate({"qty_sellable": 3})
    second = ThirdPartyInventory.model_validate({"qty_sellable": 3})
    assert first.fulfillable_qty == 3
    assert first.model_dump()["inventory_comparisons"] == []
    assert second.inventory_comparisons == []
    assert first.inventory_comparisons is not second.inventory_comparisons


def test_inventory_comparisons_preserve_a_provided_list_but_reject_null() -> None:
    supplied = {
        "name": "可用量",
        "local": 9,
        "third": "7",
        "diff": 2,
        "support_box": False,
        "product_third": 7,
        "box_third": "0",
        "children": [],
    }
    result = ThirdPartyInventory.model_validate(
        {"third_inventory_data": [supplied]}
    )
    assert len(result.inventory_comparisons) == 1
    assert result.inventory_comparisons[0].diff_qty == 2
    assert result.inventory_comparisons[0].third_party_qty == 7
    with pytest.raises(ValidationError) as exc:
        ThirdPartyInventory.model_validate({"third_inventory_data": None})
    assert exc.value.errors()[0]["loc"] == ("third_inventory_data",)
