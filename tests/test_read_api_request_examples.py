"""Offline verification of the public filtering and cursor guides."""
from __future__ import annotations

import ast
import asyncio
import hashlib
import inspect
import json
import re
import textwrap
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from lingxingapi.ads.api import AdsAPI
from lingxingapi.fba.api import FbaAPI
from lingxingapi.finance.api import FinanceAPI
from lingxingapi.product.api import ProductAPI
from lingxingapi.purchase.api import PurchaseAPI
from read_api_request_example_cases import CASES

ROOT = Path(__file__).resolve().parents[1]
CLASSES = {"ads": AdsAPI, "fba": FbaAPI, "finance": FinanceAPI, "product": ProductAPI, "purchase": PurchaseAPI}



DISPLAY_NOTES: dict[str, str] = {
    "purchase.Purchasers": "下方只展示一个主体，计数为完整响应的原值。",
    **dict.fromkeys((
        "finance.Transactions",
        "finance.Settlements",
        "finance.ShipmentSettlements",
        "finance.IncomeStatementParentAsins",
        "finance.IncomeStatementMskus",
        "finance.IncomeStatementLskus",
    ), "示例仅展示一条记录，保留原响应计数。"),
}


def _load_fixture(path: Path, digest: str) -> dict[str, object]:
    data = path.read_bytes()
    assert hashlib.sha256(data).hexdigest() == digest
    return json.loads(data)["response"]


def _guide_examples(title: str) -> list[str]:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    section = text.split(f"### {title}\n", 1)[1].split("\n##", 1)[0]
    return re.findall(r"```python\n(.*?)\n```", section, re.DOTALL)


@pytest.mark.parametrize("case", CASES, ids=[case["endpoint"] for case in CASES])
def test_filter_example_executes_and_sends_expected_arguments(case: dict[str, object]) -> None:
    module, name = case["endpoint"].split(".")
    method = getattr(CLASSES[module], name)
    intro, invocation, preview = inspect.getdoc(method).split(".. code-block:: python")
    assert DISPLAY_NOTES.get(case["endpoint"], "下方为返回结构示例") in intro
    example = textwrap.dedent(invocation).strip()
    shown = ast.literal_eval(textwrap.dedent(preview).strip())
    assert isinstance(shown, dict)
    call = ast.parse(example).body[0].value.value
    assert [ast.literal_eval(value) for value in call.args] == case["args"]
    assert {kw.arg: ast.literal_eval(kw.value) for kw in call.keywords} == case["kwargs"]
    for value in case["kwargs"].values():
        if isinstance(value, list):
            assert len(value) == 1
    fixture = ROOT / case["fixture"]
    raw = _load_fixture(fixture, case["sha256"])
    if case["paired_receipt"]:
        entries = [
            row
            for path in fixture.parent.glob("*manifest.json")
            for row in json.loads(path.read_bytes()).get("samples", [])
            if row.get("fixture") == fixture.name and row.get("sha256") == case["sha256"]
        ]
        assert any(row["request"] == case["request"] for row in entries)
    request = AsyncMock(return_value=raw)
    sdk = SimpleNamespace(_request_with_sign=request, _request_with_bearer=request)
    setattr(sdk, name, method.__get__(sdk))
    printed = []
    namespace = {"client": SimpleNamespace(**{module: sdk}), "print": printed.append}
    asyncio.run(eval(compile(example, "<read API guide>", "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT), namespace))
    request.assert_awaited_once()
    sent = request.await_args.kwargs
    assert sent.get("body", sent.get("params", sent.get("query"))) == case["request"]
    assert len(printed) == 1
    if case["paired_receipt"]:
        assert printed[0]["data"]
    if case["endpoint"] in DISPLAY_NOTES:
        assert len(shown["data"]) == 1
    if case["endpoint"] == "purchase.Purchasers":
        assert all(shown[key] == printed[0][key] for key in ("response_count", "total_count"))
        assert shown["data"][0] in printed[0]["data"]
    # Finance request fixtures check filtering; the historical document previews
    # preserve counts from their own examples, not from these request fixtures.


def test_ads_cursor_guide_replays_first_and_next_pages() -> None:
    directory = Path(__file__).parent / "fixtures/ads/basic/common"
    samples = {
        row["label"]: row
        for row in json.loads((directory / "portfolios-manifest.json").read_bytes())["samples"]
    }
    first = samples["account-A-profile-only"]
    second = samples["token-second"]
    assert second["next_token_from"] == first["label"]
    pages = [_load_fixture(directory / row["fixture"], row["sha256"]) for row in (first, second)]
    expected_next = second["request"] | {"next_token": pages[0]["next_token"]}
    request = AsyncMock(side_effect=pages)
    sdk = SimpleNamespace(_request_with_sign=request)
    sdk.Portfolios = AdsAPI.Portfolios.__get__(sdk)
    out = []
    example, = _guide_examples("用游标读取下一页广告数据")
    namespace = {"client": SimpleNamespace(ads=sdk), "print": out.append}
    asyncio.run(eval(compile(example, "<ads pagination guide>", "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT), namespace))
    assert [call.kwargs["body"] for call in request.await_args_list] == [first["request"], expected_next]
    assert out[0]["data"]
    assert "offset" not in expected_next
