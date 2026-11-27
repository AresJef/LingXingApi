"""PackingGroupBoxes parameters, public nested types and offline request boundary."""

from __future__ import annotations

from copy import deepcopy
import asyncio
from unittest.mock import AsyncMock

import pytest

from lingxingapi import errors
from lingxingapi.fba.api import FbaAPI
from lingxingapi.fba import param, route, schema
from packing_group_boxes_helpers import response


def test_nonempty_wire_products_have_their_own_model_instead_of_recursive_boxes() -> None:
    raw = response()
    result = schema.PackingGroupBoxes.model_validate(deepcopy(raw))
    assert type(result.data[0]) is schema.PackingGroupWithBoxes
    box = result.data[0].boxes[0]
    assert type(box) is schema.PackingGroupBox
    product = box.items[0]
    assert type(product) is schema.PackingGroupBoxProduct
    assert product.item_qty == box.box_item_qty == 85
    assert product.expiration_date == box.box_id == ""
    assert result.response_count == result.total_count == 1


@pytest.mark.parametrize(
    "groups,expected",
    [
        (" pg-one ", ["pg-one"]),
        ([" pg-one ", "pg-two", "pg-one"], ["pg-one", "pg-two", "pg-one"]),
        (("pg-one", " pg-two "), ["pg-one", "pg-two"]),
    ],
)
def test_group_ids_normalize_to_a_fresh_list_without_splitting_or_reordering(
    groups: list[str] | str | tuple[str, str], expected: list[str]
) -> None:
    before = deepcopy(groups)
    result = param.PackingGroupBoxes.model_validate_params(
        {"sid": 1, "inbound_plan_id": " plan ", "packing_group_ids": groups}
    )
    assert result == {"sid": 1, "inboundPlanId": "plan", "packingGroupIdList": expected}
    assert groups == before
    assert result["packingGroupIdList"] is not groups


@pytest.mark.parametrize("groups", [None, 1, {}, {"pg-one"}, [1], [""], ["  "], [None]])
def test_invalid_group_input_never_reaches_the_transport(
    groups: dict[str, object] | int | list[int | str | None] | set[str] | None,
) -> None:
    client = type("OfflineFba", (), {})()
    client._request_with_sign = AsyncMock()
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(
            FbaAPI.PackingGroupBoxes(
                client, sid=1, inbound_plan_id="plan", packing_group_ids=groups
            )
        )
    client._request_with_sign.assert_not_called()


def test_api_uses_the_existing_signed_post_and_parses_the_real_nested_schema() -> None:
    client = type("OfflineFba", (), {})()
    client._request_with_sign = AsyncMock(return_value=response())
    result = asyncio.run(
        FbaAPI.PackingGroupBoxes(
            client, sid=1, inbound_plan_id=" plan ", packing_group_ids=" group "
        )
    )
    client._request_with_sign.assert_awaited_once_with(
        "POST",
        route.PACKING_GROUP_BOXES,
        body={"sid": 1, "inboundPlanId": "plan", "packingGroupIdList": ["group"]},
    )
    assert result.data[0].boxes[0].items[0].item_qty == 85
