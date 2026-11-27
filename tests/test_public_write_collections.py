"""Frozen public write receipts. No endpoint is called here."""

from __future__ import annotations

from importlib import import_module
from pathlib import Path

import pytest

from sample_collection import load_collection, validate_fixture_inventory
from support.collections import checked_request_bindings

CASES: tuple[tuple[str, str, str, str], ...] = (
    (
        "purchase",
        "edit_supplier",
        "raws_first",
        "da38b3196f0c0a6eb8eed9e7a86b6e6029f6d940a175af8b9416b381f800a75f",
    ),
    (
        "product",
        "create_product_code",
        "wires_first",
        "cfad65ea0ceb61e8cb581987e015eda5698f2f202add4fc3e6559fd8e9d34cd4",
    ),
    (
        "product",
        "edit_product_brands",
        "raws_first",
        "98c73742f8b84e0b5a7dfedd308538a0d4bb2b5e18fe9c464624224e1ee8cec2",
    ),
    (
        "product",
        "edit_product_categories",
        "raws_first",
        "1fab25d5b8413d4deaf7c543237698a18a0b5dfc0cd562c6ffeef74458d4fdb3",
    ),
    (
        "product",
        "edit_product_global_attribute",
        "raws_first",
        "4db387ce4c61d346caaadf009e9b20fad57d481210f7ccb193e9aae2b86083b8",
    ),
    (
        "product",
        "create_product_global_tag",
        "receipt_only",
        "5ad15632c1022af1ceb7c0469c32863f85ad1ebedc78ddd415e0f222238eba74",
    ),
    (
        "product",
        "edit_product",
        "receipt_only",
        "f937a90b5e861f31d3507218d27daf21f05d69654cbeb251c0e5f580355045f2",
    ),
    (
        "product",
        "edit_spu_product",
        "receipt_only",
        "7232ee279a739bebdd934f74c5e2f35cc38ee2f51ad77637635731cec04246ce",
    ),
    (
        "product",
        "set_product_tag",
        "receipt_only",
        "44f4231d337e25f030e41aa4e06eb86f5ea5f0ef46644d4ad8c791255c14e2e4",
    ),
    (
        "product",
        "unset_product_tag",
        "receipt_only",
        "7f5ba21b01c1c084a11e60f513436fa55a7971697d32ede02e43ab0d88e437a4",
    ),
    (
        "product",
        "enable_products",
        "receipt_only",
        "03c314a42f7c1ab25fee970da41c84728f9631ea041e59f9bb3e5734d8616d61",
    ),
    (
        "product",
        "disable_products",
        "receipt_only",
        "94d09b75c9dd3b58e0dc76509a44aa7db4201f1a6c2c6f53241ac6434edf50e8",
    ),
)


@pytest.mark.parametrize(
    "section, name, kind, expected",
    CASES,
    ids=[case[1] for case in CASES],
)
def test_frozen_write_collection(
    section: str, name: str, kind: str, expected: str
) -> None:
    path = (
        Path(__file__).parent / "fixtures" / section / name / (name + "-manifest.json")
    )
    from response_contract import load_json_bytes

    header = load_json_bytes(path.read_bytes())
    manifest, records, raws = load_collection(
        path, header["endpoint"], format="api-fixtures-v1"
    )
    validate_fixture_inventory(manifest, raws, name)
    requests = checked_request_bindings(manifest, raws, expected, receipt_metadata=True)
    if kind != "receipt_only":
        validate = import_module("support.collections." + name).validate_receipts
        if kind == "wires_first":
            validate(requests, raws)
        else:
            validate(raws, requests)
    elif name == "create_product_global_tag":
        from create_product_global_tag_contract import (
            validate_create_product_global_tag_response,
        )

        assert requests["create"] == requests["duplicate"]
        for label in records:
            validate_create_product_global_tag_response(
                raws[label], scenario=records[label]["scenario"]
            )
        assert raws["create"]["data"]["label_name"] == requests["create"]["label"]
