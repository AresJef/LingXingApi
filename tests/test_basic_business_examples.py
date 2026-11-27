"""基础接口业务数值的静态原文投影；不依赖可覆盖 fixtures 或私有 raw。"""
from __future__ import annotations

from lingxingapi.base.api import _JSONValue
from typing import NoReturn
import json
from pathlib import Path

import pytest

from documentation_contract import documentation_example
from lingxingapi.ads.api import AdsAPI
from lingxingapi.ads import schema as ads_schema
from lingxingapi.basic.api import BasicAPI
from lingxingapi.basic import schema as basic_schema


LEDGER = json.loads(Path(__file__).with_name("basic_business_examples_metrics.json").read_bytes())




def canonical(value: _JSONValue) -> str:
    return json.dumps(value, sort_keys=True, allow_nan=False)


@pytest.mark.parametrize("endpoint,item", LEDGER["methods"].items())
def test_business_numeric_groups_in_api_and_collection_examples_share_real_row(
    endpoint: str,
    item: dict[str, dict[str, dict[str, float | int | str | None]] | int | list[str] | str],
) -> None:
    module, name = endpoint.split(".")
    api, schema = (BasicAPI, basic_schema) if module == "basic" else (AdsAPI, ads_schema)
    _, shown = documentation_example(getattr(api, name))
    data = getattr(schema, item["wrapper"]).model_fields["data"].examples[0]
    if endpoint == "basic.RenameSellers":
        assert shown["data"] == {"success": 1, "failure": 0, "failure_detail": []}
        # The frozen business-row ledger continues to verify the distinct failure example.
        surfaces = (data,)
    else:
        surfaces = (shown["data"], data)
    for surface in surfaces:
        row = surface[0] if type(surface) is list else surface
        assert canonical({field: row[field] for field in item["business_fields"]}) == canonical(item["row"]["values"])


@pytest.mark.parametrize("key,item", LEDGER["fields"].items())
def test_independent_business_field_examples_have_representative_original_source(
    key: str,
    item: dict[str, bool | dict[str, int | str] | float | int | str | None],
) -> None:
    schema = basic_schema if item["endpoint"].startswith("basic.") else ads_schema
    field = getattr(schema, item["model"]).model_fields[item["field"]]
    assert canonical(field.examples) == canonical([item["value"]])


def test_business_example_contract_does_not_read_overwritable_raw_or_fixtures(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbid_read(path: Path) -> NoReturn:
        raise AssertionError("static business examples cannot read current raw/fixtures")

    monkeypatch.setattr(Path, "read_bytes", forbid_read)
    for endpoint, item in LEDGER["methods"].items():
        test_business_numeric_groups_in_api_and_collection_examples_share_real_row(endpoint, item)
    for key, item in LEDGER["fields"].items():
        test_independent_business_field_examples_have_representative_original_source(key, item)
