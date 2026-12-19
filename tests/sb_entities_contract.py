"""SB 严格契约；仅在用户批准的接口与路径移除检查视图中的字段。"""
from __future__ import annotations

from pydantic import BaseModel, BeforeValidator
from lingxingapi.fields import _list_or_none_to_empty
from response_contract import _Model
from copy import deepcopy
from pydantic import ValidationError
from lingxingapi.ads import schema
from response_contract import ContractError, contract_issues, parsed_value_issues, validate_response, _schema_error_issues

MODELS = {"ads." + name: getattr(schema, name) for name in (
    "SbCampaigns", "SbAdGroups", "SbCreatives", "SbKeywords", "SbTargets", "SbNegativeKeywords", "SbNegativeTargets")}
IGNORED_ROW_FIELDS = {
    # 用户明确忽略活动creative/landing_page；对应内容由SbCreative提供，不以空值为条件。
    schema.SbCampaigns: ("creative", "landing_page", "tags"),
    schema.SbKeywords: ("target_id", "expression", "target_bid", "target_state", "resolved_expression"),
    schema.SbTargets: ("keyword_id", "keyword_text", "keyword_bid", "keyword_state", "match_type"),
    schema.SbCreatives: ("creative_id",),  # 已作废的原字段；公开creative_id仍读取ad_creative_id。
}
CREATIVE_DEFAULT_FIELDS = {
    "asins": "asins",
    "asinExclusions": "asin_excluded", "consentToTranslate": "has_translation_consent",
    "brandName": "brand_name", "brandLogoAssetID": "brand_logo_asset_id", "brandLogoUrl": "brand_logo_url",
    "headline": "headline", "headlines": "headlines", "originalHeadline": "headline_original",
    "originalHeadlines": "headlines_original", "customImageAssetId": "custom_image_asset_id",
    "customImageUrl": "custom_image_url", "customImages": "custom_images",
    "creativePropertiesToOptimize": "optimize_properties", "videoAssetIds": "video_asset_ids",
    "originalVideoAssetIds": "video_original_asset_ids", "collectionType": "collection_type",
    "subpages": "subpages", "title": "title",
}


def sb_creative_empty_default(model: type[BaseModel], name: str, value: dict) -> bool:
    """只允许已批准的创意字段展示缺键时的空默认值。"""
    if not (
        model is schema.SbCreativeConfig and name in CREATIVE_DEFAULT_FIELDS.values()
        or model is schema.SbCreativeLandingPage and name == "page_url"
    ):
        return False
    field = model.model_fields[name]
    return not field.is_required() and value[name] == field.get_default(call_default_factory=True)


def validate_creatives(raw: object) -> schema.SbCreatives:
    """直接解析原检查视图；精确豁免获准的缺键/空元素覆盖，不填充或改写原文。"""
    try:
        parsed = schema.SbCreatives.model_validate(deepcopy(raw))
        dumped = parsed.model_dump(mode="json", by_alias=True, warnings="error")
    except ValidationError as exc:
        raise ContractError("difference", _schema_error_issues(exc, schema.SbCreatives)) from None
    except Exception as exc:
        raise ContractError("difference", [f"SB创意解析或序列化失败：{type(exc).__name__}"]) from None
    if type(raw) is not dict or type(raw.get("code")) is not int or raw["code"] != 0:
        raise ContractError("difference", ["SB创意不是成功业务响应"])
    allowed = set()

    def empty_list(value: object, input_path: str, output_path: str) -> None:
        if type(value) is list and not value:
            for path in (input_path, output_path):
                allowed.add(path + ": 覆盖不足，空列表无法观察元素结构")

    def null_list(
        model: schema.SbCreative | schema.SbCreativeConfig,
        output: dict,
        name: str,
        input_path: str,
        output_path: str,
    ) -> None:
        field = type(model).model_fields[name]
        if BeforeValidator(_list_or_none_to_empty) not in field.metadata:
            return
        if getattr(model, name) != [] or output.get(name) != []:
            return
        allowed.add(input_path + ": JSON 类型应为 array，实际 NoneType")
        # 子模型仍须通过非空元素证明结构覆盖。
        if field.annotation == list[str]:
            allowed.add(output_path + ": 覆盖不足，空列表无法观察元素结构")

    for index, row in enumerate(raw.get("data", [])):
        if type(row) is not dict:
            continue
        prefix = f"$.data[{index}]"
        if "asin" in row and row["asin"] is None:
            null_list(parsed.data[index], dumped["data"][index], "asins", prefix + ".asin", prefix + ".asins")
        empty_list(row.get("asin"), prefix + ".asin", prefix + ".asins")
        if type(landing_page := row.get("landing_page")) is dict and "url" not in landing_page:
            field = schema.SbCreativeLandingPage.model_fields["page_url"]
            if field.is_required() or field.default != "" or parsed.data[index].landing_page.page_url != "":
                raise ContractError("difference", [prefix + ".landing_page.url: 已批准的SDK默认值不符"])
            allowed.add(prefix + ".landing_page.url: 模型字段在样本中缺失")
        if type(config := row.get("creative")) is dict:
            for wire, name in CREATIVE_DEFAULT_FIELDS.items():
                if wire not in config:
                    field = schema.SbCreativeConfig.model_fields[name]
                    expected = field.get_default(call_default_factory=True)
                    actual = getattr(parsed.data[index].creative_config, name)
                    if field.is_required() or type(actual) is not type(expected) or actual != expected:
                        raise ContractError("difference", [prefix + ".creative." + wire + ": 已批准的SDK默认值不符"])
                    allowed.add(prefix + ".creative." + wire + ": 模型字段在样本中缺失")
                    if expected == []:
                        allowed.add(prefix + ".creative_config." + name + ": 覆盖不足，空列表无法观察元素结构")
                elif config[wire] is None:
                    null_list(
                        parsed.data[index].creative_config,
                        dumped["data"][index]["creative_config"],
                        name,
                        prefix + ".creative." + wire,
                        prefix + ".creative_config." + name,
                    )
            for wire, name in (("customImages", "custom_images"), ("creativePropertiesToOptimize", "optimize_properties"), ("asins", "asins")):
                empty_list(config.get(wire), prefix + ".creative." + wire, prefix + ".creative_config." + name)
        videos = row.get("video_creatives")
        if videos is None and "video_creatives" in row:
            allowed.add(prefix + ".video_creatives: JSON 类型应为 array，实际 NoneType")
            empty_list([], prefix + ".video_creatives", prefix + ".video_creatives")
        else:
            empty_list(videos, prefix + ".video_creatives", prefix + ".video_creatives")
    issues = contract_issues(raw, schema.SbCreatives) + parsed_value_issues(raw, parsed)
    issues += contract_issues(dumped, schema.SbCreatives, direction="output") + parsed_value_issues(dumped, parsed, direction="output")
    issues = sorted(set(issues) - allowed)
    if issues:
        raise ContractError("coverage" if all("覆盖不足" in item for item in issues) else "difference", issues)
    return parsed


def checking_view(raw: object, model: type[BaseModel]) -> object:
    """完整raw/pass不变；获准字段的所有值都忽略，其他结构仍交给严格契约。"""
    view = deepcopy(raw)
    if type(view) is not dict or type(view.get("data")) is not list:
        return view
    for row in view["data"]:
        if type(row) is not dict:
            continue
        for key in IGNORED_ROW_FIELDS.get(model, ()):
            row.pop(key, None)
        if model is schema.SbCampaigns:
            row.setdefault("bidding", None)  # 仅旧原文缺少该可省略字段时补核验视图。
        if model is schema.SbCreatives and type(creative := row.get("creative")) is dict:
            creative.pop("brandLogoCrop", None)
            creative.pop("customImageCrop", None)
            if type(images := creative.get("customImages")) is list:
                for image in images:
                    if type(image) is dict:
                        image.pop("crop", None)
    return view


def validate_sb_entity_response(raw: object, model: type[_Model], *, scenario: str | None = None) -> _Model:
    if model not in MODELS.values():
        raise ContractError("input_error", ["未登记的 SB Schema"])
    raw = checking_view(raw, model)
    if model is schema.SbCreatives and scenario != "empty_expected":
        return validate_creatives(raw)
    if scenario != "empty_expected":
        return validate_response(raw, model)
    if not (type(raw) is dict and type(raw.get("code")) is int and raw["code"] == 0
            and type(raw.get("data")) is list and raw["data"] == []):
        raise ContractError("difference", ["SB 显式空结果场景不符"])
    try:
        parsed = model.model_validate(deepcopy(raw))
        dumped = parsed.model_dump(mode="json", by_alias=True, warnings="error")
    except ValidationError:
        raise ContractError("difference", ["SB 空结果不满足原 Schema 类型/约束；未显示输入"]) from None
    except Exception as exc:
        raise ContractError("difference", [f"SB 空结果解析或序列化失败：{type(exc).__name__}"]) from None
    issues = contract_issues(raw, model) + parsed_value_issues(raw, parsed)
    issues += contract_issues(dumped, model, direction="output") + parsed_value_issues(dumped, parsed, direction="output")
    issues = [issue for issue in issues if issue != "$.data: 覆盖不足，空列表无法观察元素结构"]
    if issues:
        raise ContractError("difference", sorted(set(issues)))
    if parsed.response_count != 0 or parsed.data != [] or parsed.errors:
        raise ContractError("difference", ["SB 空结果的数量/错误明细不符"])
    return parsed
