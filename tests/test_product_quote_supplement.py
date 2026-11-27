"""Formal nonempty quote readbacks and verified cleanup, without vendor requests."""
from __future__ import annotations

from asyncio import run
from hashlib import sha256
from pathlib import Path

from product_quote_supplement_contract import verify_quote_supplement
from support.json_types import JSONObject

from response_contract import load_json_bytes


async def replay(endpoint: str, request: JSONObject, response: JSONObject, *, empty: bool = False) -> None:
    """Call the actual SDK entry point without a real transport and compare the wire."""
    from lingxingapi.product.api import ProductAPI

    sent: list[tuple[str,str,dict[str,object]]] = []
    class Stub:
        async def _request_with_sign(self, method: str, url: str, *, body: dict[str,object]) -> JSONObject:
            sent.append((method,url,body))
            return response

    if endpoint=="Products":
        args = {"lskus":request["sku_list"],"length":request["length"]}
    elif endpoint=="ProductDetails":
        args = {"lskus":request["skus"]}
    elif endpoint=="AuxiliaryMaterials":
        args = {"offset":request["offset"],"length":request["length"]}
    else:
        raise AssertionError("unknown SDK entry point")
    result = await getattr(ProductAPI,endpoint)(Stub(),**args)
    expected = verify_quote_supplement(endpoint,response,empty=empty)
    routes = {
        "Products": "/erp/sc/routing/data/local_inventory/productList",
        "ProductDetails": "/erp/sc/routing/data/local_inventory/batchGetProductInfo",
        "AuxiliaryMaterials": "/erp/sc/routing/data/local_inventory/productAuxList",
    }
    assert sent == [("POST", routes[endpoint], request)]
    assert result.model_dump() == expected.model_dump()


def test_published_nonempty_quotes_and_clear_replay() -> None:
    public = Path(__file__).parent / "fixtures/product/quote_supplement"

    manifest = load_json_bytes((public/"quote-supplement-manifest.json").read_bytes())
    assert manifest["format"] == "api-fixtures-v1" and manifest["source"] == "local_raw"
    assert len({r["label"] for r in manifest["samples"]}) == len(manifest["samples"])
    cases = {}
    for record in manifest["samples"]:
        data = (public/record["fixture"]).read_bytes()
        assert sha256(data).hexdigest() == record["sha256"]
        item = load_json_bytes(data)
        assert item["endpoint"] == record["endpoint"]
        endpoint = item["endpoint"].removeprefix("product.")
        label = record["label"]
        run(replay(endpoint,record["request"],item["response"],empty=label.endswith("cleared")))
        cases[label] = item["response"]
    quoted,cleared = (cases[k]["data"][0] for k in ("products-quote","products-quote-cleared"))
    assert (quoted["id"],quoted["sku"]) == (cleared["id"],cleared["sku"])
    assert cleared["supplier_quote"] == []
    q, = quoted["supplier_quote"]
    assert q["product_id"] == quoted["id"]
    assert set(v["currency"] for v in q["quotes"]) == {"CNY","USD"}
    assert {v["currency"]:{t["moq"]:float(t["price_with_tax"]) for t in v["step_prices"]} for v in q["quotes"]} == {
        "CNY": {1: 3.25, 10: 3.0}, "USD": {1: 0.5},
    }
    aux, = [row for row in cases["auxiliary-quote-two-currencies"]["data"] if row["purchase_supplier_quote"]]
    supplier_key, = aux["purchase_supplier_quote"]["suppliers"]
    supplier = aux["purchase_supplier_quote"]["suppliers"][supplier_key]
    assert str(supplier["supplier_id"]) == supplier_key
    assert supplier["supplier_id"] == aux["supplier_quote"][0]["supplier_id"]
    assert supplier["supplier_name"] == aux["supplier_quote"][0]["supplier_name"]
