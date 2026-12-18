"""文档独立于可覆盖fixture；合成变化只在内存测试，不写真实来源文件。"""
from __future__ import annotations

from types import FunctionType
import ast
from copy import deepcopy
import json
from pathlib import Path
from typing import Annotated, get_type_hints

import pytest
from pydantic import AliasChoices, AliasPath, BaseModel, BeforeValidator, Field

from lingxingapi.basic.api import BasicAPI
from lingxingapi.ads.api import AdsAPI
from lingxingapi.ads import schema as ads_schema
from lingxingapi.basic import schema
from documentation_contract import (
    documentation_example,
    validate_documentation,
    validate_output_structure,
    validate_public_example,
)
import test_sp_campaigns
from basic_contract import rename_empty_detail
from sb_entities_contract import sb_creative_empty_default
from lingxingapi.product.schema import EditProductGlobalAttributeResult


def approved_empty(model: type, name: str, value: dict) -> bool:
    return (
        rename_empty_detail(model, name, value)
        or sb_creative_empty_default(model, name, value)
        or (model is EditProductGlobalAttributeResult and name == "data" and value[name] == [])
    )



BASIC_METHODS = ('Marketplaces', 'States', 'Sellers', 'ConceptSellers', 'Accounts', 'ExchangeRates', 'RenameSellers', 'EditExchangeRate')
ADS_METHODS = ('AdProfiles', 'Portfolios', 'SpCampaigns', 'SpAdGroups', 'SpProducts', 'SpKeywords', 'SpTargets', 'SpNegativeKeywords', 'SpNegativeTargets', 'SbCampaigns', 'SbAdGroups', 'SbCreatives', 'SbKeywords', 'SbTargets', 'SbNegativeKeywords', 'SbNegativeTargets', 'SdCampaigns', 'SdAdGroups', 'SdProducts', 'SdTargets', 'SdNegativeTargets', 'AdsOperationLogs')
METHODS = [*(getattr(BasicAPI, name) for name in BASIC_METHODS), *(getattr(AdsAPI, name) for name in ADS_METHODS)]


def test_output_rejects_lossy_same_type_conversion() -> None:
    class Child(BaseModel):
        label: Annotated[str, BeforeValidator(str.strip)]

    class Example(BaseModel):
        child: Child
        items: list

    shown = {"child": {"label": ""}, "items": [1, None, ""]}
    assert validate_output_structure(shown, Example) == shown
    with pytest.raises(AssertionError, match=r"child\.label: 必须使用模型输出值"):
        validate_output_structure({"child": {"label": " a "}, "items": []}, Example)


def test_nonempty_example_cannot_be_omitted_as_an_optional_default() -> None:
    class Example(BaseModel):
        note: str | None = Field(default=None, examples=["visible"])

    assert validate_output_structure({"note": None}, Example) == {"note": None}
    with pytest.raises(AssertionError, match="note: 已有非空静态示例"):
        validate_public_example({"note": None}, Example)


@pytest.mark.parametrize(
    "model, name",
    [
        (ads_schema.SbCreative, "landing_page"),
        (ads_schema.SbCreative, "asins"),
        (ads_schema.SbCreativeSubpage, "asin"),
        (ads_schema.SbCreativeSubpage, "page_title"),
    ],
)
def test_sb_default_exceptions_do_not_cover_other_optional_fields(model: type[BaseModel], name: str) -> None:
    shown = {key: field.examples[0] for key, field in model.model_fields.items()}
    validate_public_example(shown, model, allow_empty=approved_empty)
    shown[name] = None
    with pytest.raises(AssertionError, match=f"{name}: 已有非空静态示例"):
        validate_public_example(shown, model, allow_empty=approved_empty)


def test_string_alias_choices_replay_first_key_and_require_public_names() -> None:
    class Example(BaseModel):
        message: str = Field(validation_alias=AliasChoices("message", "msg"))
        key: int = Field(validation_alias=AliasChoices("primary_key", "fallback_key"))

    shown = {"message": "ok", "key": 7}
    assert validate_output_structure(shown, Example) == {"message": "ok", "primary_key": 7}
    assert validate_public_example(shown, Example) == shown

    for name, alias in (("message", "msg"), ("key", "primary_key"), ("key", "fallback_key")):
        invalid = shown.copy()
        invalid[alias] = invalid.pop(name)
        with pytest.raises(AssertionError, match="使用了输入别名"):
            validate_public_example(invalid, Example)


@pytest.mark.parametrize("alias", [
    AliasPath("nested", "key"),
    AliasChoices("primary_key", AliasPath("nested", "key")),
    AliasChoices("primary_key", ""),
])
def test_unsupported_input_aliases_are_rejected(alias: AliasChoices | AliasPath) -> None:
    class Example(BaseModel):
        key: int = Field(validation_alias=alias)

    with pytest.raises(AssertionError, match=r"Example\.key: 未支持的输入别名"):
        validate_output_structure({"key": 7}, Example)


def test_empty_alias_choices_are_rejected() -> None:
    class Example(BaseModel):
        key: int = Field(validation_alias=AliasChoices("primary_key"))

    # AliasChoices 构造时必须传入首项，建模后清空以覆盖空列表。
    Example.model_fields["key"].validation_alias.choices.clear()
    with pytest.raises(AssertionError, match=r"Example\.key: 未支持的输入别名"):
        validate_output_structure({"key": 7}, Example)


@pytest.mark.parametrize('method', METHODS, ids=lambda method: method.__name__)
def test_completed_response_data_metadata_and_single_element_example_match_public_docs(method: FunctionType) -> None:
    from lingxingapi.base.schema import ResponseResult

    model = get_type_hints(method)['return']
    shown = validate_documentation(method, model, allow_empty=approved_empty)
    if method is BasicAPI.EditExchangeRate:
        assert model is ResponseResult and model.model_fields['data'].annotation is object
        assert model.model_fields['data'].default is None and shown['data'] is None
        return  # 共享base不改；成功/失败均无集合，不补造列表。
    field = model.model_fields['data']
    assert field.description and '\n' not in field.description
    assert field.examples is not None and len(field.examples) == 1

    def concrete(value: object) -> dict[str, int | str] | int | list[dict[str, int | str]] | str:
        if type(value) is dict:
            return {key: concrete(item) for key, item in value.items()}
        if type(value) is list:
            return [concrete(item) for item in value if item is not Ellipsis]
        return value

    expected = concrete(shown['data'])
    if type(expected) is list:
        expected = expected[:1]
    if method is BasicAPI.RenameSellers:
        # The operation teaches success; the model's separate example still teaches failure.
        assert expected == {"success": 1, "failure": 0, "failure_detail": []}
        assert field.examples[0]["failure"] == len(field.examples[0]["failure_detail"]) == 1
    else:
        assert field.examples[0] == expected
    replay = deepcopy(shown)
    replay['data'] = deepcopy(expected)
    if 'response_count' in replay:
        replay['response_count'] = len(expected) if type(expected) is list else 1
    validate_public_example(replay, model, allow_empty=approved_empty)


@pytest.mark.parametrize('method', ('SpCampaigns', 'SbCampaigns', 'SdCampaigns'))
def test_campaign_budget_time_docs_share_confirmed_sp_description_and_nonempty_example(method: str) -> None:
    description = "上次超出预算的时间（YYYY-MM-DD HH:MM:SS） [原字段 'lastOverBudgetAt']"
    example = '2026-10-12 22:17:35'
    model = getattr(ads_schema, method[:-1])
    field = model.model_fields['last_over_budget_at']
    assert field.description == description
    assert field.examples == [example]
    function = getattr(AdsAPI, method)
    assert '# '+description in function.__doc__
    shown = validate_documentation(function, getattr(ads_schema, method))
    assert shown['data'][0]['last_over_budget_at'] == example


@pytest.mark.parametrize('method', METHODS, ids=lambda method: method.__name__)
def test_all_connected_documentation_has_valid_call_and_public_output(method: FunctionType) -> None:
    shown = validate_documentation(method, get_type_hints(method)['return'], allow_empty=approved_empty)
    call, _ = documentation_example(method)
    arguments = {item.arg: ast.literal_eval(item.value) for item in call.keywords}
    if method is BasicAPI.States:
        assert all(row['country_code'] == arguments['country_code'] for row in shown['data'] if row is not Ellipsis)
    elif method is BasicAPI.ExchangeRates:
        assert all(row['date'][:7] == arguments['date'] for row in shown['data'] if row is not Ellipsis)


@pytest.mark.parametrize('mutation', ['metadata', 'ids', 'record_order'])
def test_legal_fixture_changes_do_not_change_static_documentation_expectations(
    monkeypatch: pytest.MonkeyPatch,
    mutation: str,
) -> None:
    def forbid_fixture_read(path: Path) -> bytes:
        raise AssertionError('documentation must not read current fixtures')

    datasets = [
        ('basic/sellers.json', BasicAPI.Sellers),
        ('basic/concept_sellers.json', BasicAPI.ConceptSellers),
        ('basic/accounts.json', BasicAPI.Accounts),
        ('basic/exchange_rates.json', BasicAPI.ExchangeRates),
        ('basic/rename_sellers_failure.json', BasicAPI.RenameSellers),
        ('ads/basic/sp/sp_campaigns-account-A-profile-only.json', AdsAPI.SpCampaigns),
        *[(f'ads/basic/sp/{prefix}-account-A-profile-only.json', getattr(AdsAPI, name))
          for name, prefix in [('SpAdGroups', 'sp_ad_groups'), ('SpProducts', 'sp_products'),
              ('SpKeywords', 'sp_keywords'), ('SpTargets', 'sp_targets'),
              ('SpNegativeKeywords', 'sp_negative_keywords'), ('SpNegativeTargets', 'sp_negative_targets')]],
        *[(f'ads/basic/sb/{prefix}-account-A-profile-only.json', getattr(AdsAPI, name))
          for name, prefix in [('SbCampaigns', 'sb_campaigns'), ('SbCreatives', 'sb_creatives'), ('SbKeywords', 'sb_keywords'), ('SbTargets', 'sb_targets')]],
    ]
    for relative, method in datasets:
        wrapper = json.loads((Path(__file__).with_name('fixtures') / relative).read_bytes())
        # Only the unwrapped response is synthesized in memory; it has no source label.
        raw = deepcopy(wrapper['response'])
        model = get_type_hints(method)['return']
        shown_before = validate_documentation(method, model, allow_empty=approved_empty)
        if mutation == 'metadata':
            raw['request_id'] = 'synthetic-documentation-regression'
            raw['response_time'] = '2002-06-08 12:34:56'
        elif mutation == 'record_order' and isinstance(raw.get('data'), list):
            raw['data'].reverse()
        elif mutation == 'ids' and isinstance(raw.get('data'), list):
            for row in raw['data']:
                for key in ('sid', 'profile_id', 'campaign_id', 'ad_group_id'):
                    if key in row and type(row[key]) in {str, int} and str(row[key]).isdecimal():
                        shifted = int(row[key]) + 7
                        row[key] = str(shifted) if type(row[key]) is str else shifted
        # Actual models still parse legal changed data; documentation cannot read fixtures.
        model.model_validate(deepcopy(raw))
        with monkeypatch.context() as guard:
            guard.setattr(Path, 'read_bytes', forbid_fixture_read)
            assert validate_documentation(method, model, allow_empty=approved_empty) == shown_before


@pytest.mark.parametrize('change', ['wrong_type', 'input_alias', 'missing_field', 'extra_field', 'empty_role', 'invalid_count', 'invalid_ellipsis'])
def test_documentation_still_rejects_real_public_output_errors(change: str) -> None:
    _, shown = documentation_example(BasicAPI.Accounts)
    shown = deepcopy(shown)
    row = shown['data'][0]
    if change == 'wrong_type':
        row['user_id'] = str(row['user_id'])
    elif change == 'input_alias':
        row['uid'] = row.pop('user_id')
    elif change == 'missing_field':
        del row['user_id']
    elif change == 'extra_field':
        row['unexpected'] = 1
    elif change == 'empty_role':
        row['role'] = ''
    elif change == 'invalid_count':
        shown['response_count'] = 0
    else:
        shown['data'] = [Ellipsis, row]
    with pytest.raises((AssertionError, ValueError, TypeError)):
        validate_public_example(shown, schema.Accounts)


@pytest.mark.parametrize('change', ['parameter_alias', 'parameter_type', 'profile_relationship'])
def test_documented_campaign_call_rejects_wrong_parameters_and_ids(
    monkeypatch: pytest.MonkeyPatch,
    change: str,
) -> None:
    method = AdsAPI.SpCampaigns
    original = method.__doc__
    _, shown = documentation_example(method)
    profile = shown['data'][0]['profile_id']
    if change == 'parameter_alias':
        altered = original.replace(f'profile_id={profile}', f'profile={profile}', 1)
    elif change == 'parameter_type':
        altered = original.replace(f'profile_id={profile}', 'profile_id="bad"', 1)
    else:
        altered = original.replace(f'profile_id={profile}', f'profile_id={profile + 1}', 1)
    assert altered != original
    monkeypatch.setattr(method, '__doc__', altered)
    with pytest.raises((AssertionError, ValueError, TypeError)):
        test_sp_campaigns.test_sp_campaigns_google_docstring_call_and_output_are_internally_consistent()


def test_dynamic_dictionary_child_examples_use_public_names_and_replay_aliases() -> None:
    from pydantic import BaseModel, Field
    from documentation_contract import validate_public_example

    class Child(BaseModel):
        check_status: str = Field(validation_alias="checkStatus")

    class Parent(BaseModel):
        months: dict[str, Child]

    shown = {"months": {"2026-11-01": {"check_status": "未对账"}}}
    assert validate_public_example(shown, Parent) == shown
    with pytest.raises(AssertionError):
        validate_public_example({"months": {"2026-11-01": {"checkStatus": "未对账"}}}, Parent)


_WRITE_EXAMPLES: tuple[tuple[str, str, str, str, dict[str, object] | None], ...] = (
    ("product", "EditProduct", "EDIT_PRODUCT", "product/edit_product/edit_product-72-B-identifier-set.json", {
        "sku": "DEMO-EDIT-02", "product_name": "示例本地产品", "sku_identifier": "SN-DEMO-001",
        "picture_list": [{"pic_url": "https://example.invalid/sdk-product.jpg", "is_primary": 1}],
    }),
    ("product", "EditSpuProduct", "EDIT_SPU_PRODUCT", "product/edit_spu_product/edit_spu_product-sp16-purchase-full.json", {
        "spu": "DEMO-SPU-01", "spu_name": "示例款式",
        "sku_list": [{"sku": "DEMO-SPU-SKU-01", "product_name": "示例子款",
                      "attribute": [{"pa_id": 20001, "pai_id": 30001}]}],
        "purchase_info": {"cg_delivery": 7, "purchase_remark": "分批交货", "cg_product_material": "棉"},
    }),
    ("product", "EditAuxiliaryMaterial", "EDIT_AUXILIARY_MATERIAL",
     "product/edit_auxiliary_material/edit_auxiliary_material-B-create-tax-two-decimals-no-urls.json", None),
    ("product", "EditBundleProduct", "EDIT_BUNDLE_PRODUCT",
     "product/edit_bundle_product/edit_bundle_product-06-ratio-one.json", None),
    ("product", "EditProductGlobalAttribute", "EDIT_PRODUCT_GLOBAL_ATTRIBUTE",
     "product/edit_product_global_attribute/edit_product_global_attribute-rename-value.json", None),
    ("product", "EditProductCategories", "EDIT_PRODUCT_CATEGORIES",
     "product/edit_product_categories/edit_product_categories-rename.json", None),
    ("product", "EditProductBrands", "EDIT_PRODUCT_BRANDS",
     "product/edit_product_brands/edit_product_brands-change-code.json", None),
    ("product", "SetProductTag", "SET_PRODUCT_TAG", "product/set_product_tag/set_product_tag-set-type2-p1.json", None),
    ("product", "UnsetProductTag", "UNSET_PRODUCT_TAG",
     "product/unset_product_tag/unset_product_tag-unset-type2-single.json", None),
    ("purchase", "EditSupplier", "EDIT_SUPPLIER", "purchase/edit_supplier/edit_supplier-account-add.json", None),
    ("purchase", "EditPurchasePlanNotes", "EDIT_PURCHASE_PLAN_NOTES",
     "purchase/edit_purchase_plan_notes/edit_purchase_plan_notes-batch-r03-batch.json", None),
    ("basic", "RenameSellers", "RENAME_SELLERS", "basic/rename_sellers_success.json", {
        "sid_name_list": [{"sid": 10001, "name": "示例店铺新名称"}],
    }),
)


def _single_representative(value: object) -> object:
    if isinstance(value, dict):
        return {key: _single_representative(child) for key, child in value.items()}
    if isinstance(value, list):
        return [_single_representative(value[0])] if value else []
    return value


@pytest.mark.parametrize(
    "module,name,route_name,relative,wire", _WRITE_EXAMPLES, ids=[row[1] for row in _WRITE_EXAMPLES],
)
def test_write_documentation_replays_with_one_representative_at_the_signing_boundary(
    module: str, name: str, route_name: str, relative: str, wire: dict[str, object] | None,
) -> None:
    import asyncio
    import hashlib
    import inspect
    from importlib import import_module
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from lingxingapi.product.api import ProductAPI
    from lingxingapi.purchase.api import PurchaseAPI

    api = {"product": ProductAPI, "purchase": PurchaseAPI, "basic": BasicAPI}[module]
    method = getattr(api, name)
    path = Path(__file__).with_name("fixtures") / relative
    content = path.read_bytes()
    raw = json.loads(content)["response"]
    assert raw["code"] == 0
    if wire is None:
        manifest_path, = path.parent.glob("*-manifest.json")
        source, = (row for row in json.loads(manifest_path.read_bytes())["samples"] if row["fixture"] == path.name)
        assert source["sha256"] == hashlib.sha256(content).hexdigest()
        wire = _single_representative(source["request"])
    route = getattr(import_module(f"lingxingapi.{module}.route"), route_name)
    call, _ = documentation_example(method)
    args = [ast.literal_eval(arg) for arg in call.args]
    kwargs = {arg.arg: ast.literal_eval(arg.value) for arg in call.keywords}
    assert all(_single_representative(value) == value for value in args)
    assert _single_representative(kwargs) == kwargs
    # Bind the real public method to a stub with no transport or credentials.
    sign = AsyncMock(return_value=raw)
    result = asyncio.run(method(SimpleNamespace(_request_with_sign=sign), *args, **kwargs))
    sign.assert_awaited_once_with("POST", route, body=wire)
    assert validate_documentation(method, get_type_hints(method)["return"], allow_empty=approved_empty) == result.model_dump()
    if name == "EditProductGlobalAttribute":
        assert "此例假定原属性只有一个值" in inspect.getdoc(method)
