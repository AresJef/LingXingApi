"""Published complete real Shipments fixtures; synthetic nulls live in separate tests."""
from __future__ import annotations

from support.collections import checked_request_bindings, check_public_relationships
from support.collections.fba_shipments import evaluate as evaluate_public
from copy import deepcopy
import hashlib
from pathlib import Path
import re
import pytest
from pydantic import TypeAdapter
from lingxingapi.fields import IntOrNone2Zero,StrOrNone2Blank
from fba_shipments_contract import validate_shipments_response
from response_contract import load_json_bytes

FIXTURE_LABELS: tuple[str, ...] = ('reference',
 'page-first',
 'page-second',
 'page-beyond',
 'shipment-id',
 'status-known',
 'updated-window',
 'account-B',
 'control-end')
NOT_RUN: list[str] = ['all-accounts-history',
 'other-statuses',
 'live-network-failure-and-cancellation']
DIRECTORY=Path(__file__).parent/'fixtures/fba/shipments'


def load_collection() -> tuple[dict[str, object], dict[str, object]]:
    p=DIRECTORY/'shipments-manifest.json'
    assert p.is_file() and not p.is_symlink()
    manifest=load_json_bytes(p.read_bytes())
    assert manifest['format']=='api-fixtures-v1' and manifest['source']=='local_raw'
    assert re.fullmatch('[0-9a-f]{64}',manifest['source_sha256'])
    raws={}
    for record in manifest['samples']:
        assert record['fixture']==f"shipments-{record['label']}.json"
        path=DIRECTORY/record['fixture']
        assert path.is_file() and not path.is_symlink()
        data=path.read_bytes()
        assert hashlib.sha256(data).hexdigest()==record['sha256']
        fixture=load_json_bytes(data)
        assert set(fixture)=={'source','endpoint','response'}
        assert fixture['source']=='local_raw' and fixture['endpoint']=='fba.Shipments'
        raws[record['label']]=fixture['response']
    return manifest,raws


def test_real_full_collection_has_complete_pages_filters_and_repeat() -> None:
    manifest,raws=load_collection()
    before=deepcopy((manifest,raws))
    bodies = checked_request_bindings(manifest, raws, "18210aa0b2eefacf76df44b6f99ac643e147a15066e8b07ea7c99f5a5aa674be")
    checks, coverage = evaluate_public(raws, bodies)
    check_public_relationships(manifest, checks, coverage)
    ref = raws["reference"]["data"]["list"]
    assert ref == raws["page-first"]["data"]["list"] + raws["page-second"]["data"]["list"]
    assert all(raws[label]["total"] == len(ref) for label in ("reference", "page-first", "page-second", "page-beyond", "control-end"))
    assert raws["page-beyond"]["data"]["list"] == []
    for sample in manifest["samples"]:
        label, body = sample["label"], sample["request"]
        if label in {"shipment-id", "status-known"}:
            field = "shipment_id" if label == "shipment-id" else "shipment_status"
            expected = [row for row in ref if row[field] in body[field].split(",")]
            assert expected == raws[label]["data"]["list"]
            assert raws[label]["total"] == len(expected) > 0
        elif label == "updated-window":
            expected = [row for row in ref if body["start_date"] <= row["gmt_modified"][:10] < body["end_date"]]
            assert expected == raws[label]["data"]["list"]
            assert raws[label]["total"] == len(expected)
    assert (manifest,raws)==before
    assert list(raws)==list(FIXTURE_LABELS)
    assert raws['reference']['data']==raws['control-end']['data']


@pytest.mark.parametrize('label',FIXTURE_LABELS)
def test_every_real_record_keeps_full_aliases_types_counts_and_ignored_wire_zid(label: str) -> None:
    manifest,raws=load_collection()
    raw=raws[label]
    before=deepcopy(raw)
    parsed=validate_shipments_response(raw,scenario="empty_expected" if not raw["data"]["list"] else None)
    assert raw==before and parsed.response_count==len(raw["data"]["list"])
    assert parsed.total_count==raw['total']
    for row,model in zip(raw["data"]["list"],parsed.data,strict=True):
        assert type(model.is_awd) is int and model.is_awd==TypeAdapter(IntOrNone2Zero).validate_python(row['is_awd'])
        assert type(model.remark) is str and model.remark==TypeAdapter(StrOrNone2Blank).validate_python(row['remark'])
        assert model.creator_id==row['uid'] and model.seller_name==row['seller']
        assert len(model.items)==len(row['item_list']) and len(model.tracking_numbers)==len(row['tracking_number_list'])
        for item,product in zip(row['item_list'],model.items,strict=True):
            assert type(product.asin) is str and product.asin==TypeAdapter(StrOrNone2Blank).validate_python(item['asin'])
            for by_alias in (False,True):
                for mode in ('python','json'):
                    output=product.model_dump(mode=mode,by_alias=by_alias)
                    assert not {'zid','parent_id'}&output.keys()
            assert product.lsku==item['sku'] and product.label_owner==item['prep_labelowner']


def test_observed_coverage_is_recomputed_without_claiming_synthetic_null_as_live() -> None:
    manifest,raws=load_collection()
    bodies = {record["label"]: record["request"] for record in manifest["samples"]}
    assert bodies.keys() == raws.keys()
    rows = raws["reference"]["data"]["list"] + raws["account-B"]["data"]["list"]
    items = [item for row in rows for item in row["item_list"]]
    coverage = {
        "shipment_rows": len(rows), "item_rows": len(items),
        "statuses": sorted({row["shipment_status"] for row in rows}),
        "tracking_rows": sum(len(row["tracking_number_list"]) for row in rows),
        "shipment_plan_values": sum(len(item["shipment_plan_list"]) for item in items),
        "is_awd_null_rows": sum(row["is_awd"] is None for row in rows),
        "remark_null_rows": sum(row["remark"] is None for row in rows),
        "asin_null_rows": sum(item["asin"] is None for item in items),
        "nonempty_remark_rows": sum(bool(row["remark"]) for row in rows),
        "zid_ignored_rows": sum("zid" in item for item in items),
    }
    assert coverage==manifest['coverage']
    assert coverage['zid_ignored_rows']<=coverage['item_rows']
    assert manifest['not_run']==NOT_RUN
