# -*- coding: utf-8 -*-
from __future__ import annotations

import datetime
from typing import Optional
from pydantic import (
    ValidationInfo,
    Field,
    field_serializer,
    field_validator,
    model_validator,
)
from lingxingapi import utils
from lingxingapi.base.param import Parameter, PageOffsetAndLength
from lingxingapi.fields import NonEmptyStr, CountryCode, NonNegativeInt


# 基础数据 ----------------------------------------------------------------------------------------------------------------------
# . Ads Profiles
class AdProfiles(PageOffsetAndLength):
    """查询广告账号参数。账号类型必填；通过公开方法调用时默认 seller。

    Examples:
        查询 seller 类型广告账号，从第0条开始返回最多20条记录。

        >>> AdProfiles(profile_type="seller", offset=0, length=20).model_dump_params()
        {'length': 20, 'offset': 0, 'type': 'seller'}
        >>> AdProfiles.model_validate_params({"type": "seller"})
        {'type': 'seller'}
    """

    profile_type: NonEmptyStr = Field(
        description="广告账号类型 [原参数 'type']",
        examples=["seller"],
        # - - - - - - - - - -
        alias="type",
    )


# . Ads Entities (Portfolios, Campaigns, etc.)
class AdEntities(PageOffsetAndLength):
    """查询广告实体参数。sid 与 profile_id 至少提供一项；各方法的账号选择及分页规则见对应接口。

    Examples:
        使用店铺ID或广告账号ID指定查询账号。

        >>> AdEntities.model_validate_params({"sid": 1212})
        {'sid': 1212}
        >>> AdEntities.model_validate_params({"profile_id": 90000000000003})
        {'profile_id': 90000000000003}
        >>> AdEntities.model_validate_params({"sid": 1212, "profile_id": 90000000000003})
        {'profile_id': 90000000000003, 'sid': 1212}
    """

    sid: Optional[NonNegativeInt] = Field(
        description="领星店铺ID",
        examples=[1212],
        # - - - - - - - - - -
        default=None,
    )
    profile_id: Optional[NonNegativeInt] = Field(
        description="广告账号ID（AdProfiles.profile_id）；与 sid 至少提供一项",
        examples=[90000000000003],
        # - - - - - - - - - -
        default=None,
    )
    state: Optional[NonEmptyStr] = Field(
        description='广告实体状态（enabled、paused、archived）',
        examples=["enabled"],
        # - - - - - - - - - -
        default=None,
    )
    next_token: Optional[NonEmptyStr] = Field(
        description="上一页返回的非空分页游标",
        examples=["MTAwMDAwMDAwMDAwMDE="],
        # - - - - - - - - - -
        default=None,
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @model_validator(mode="after")
    def _validate_identifiers(self) -> AdEntities:
        """要求至少提供 sid 或 profile_id。"""
        if self.sid is None and self.profile_id is None:
            raise ValueError("sid 和 profile_id 至少提供一个")
        return self


# . SP Negative Targets
class SpNegativeTargeting(AdEntities):
    """查询 SP 否定投放参数。SpNegativeKeywords 固定使用 keyword，SpNegativeTargets 固定使用 target。

    Args:
        campaign_id (int | None): 广告活动ID；不填则查询所有活动。

    Examples:
        按广告账号与活动查询否定关键词。

        >>> SpNegativeTargeting(profile_id=90000000000004, target_type="keyword", campaign_id=70000000000079).model_dump_params()
        {'campaign_id': 70000000000079, 'profile_id': 90000000000004, 'target_type': 'keyword'}
    """

    target_type: NonEmptyStr = Field(
        description='否定投放类型 ("keyword", "target")',
        examples=["keyword"],
    )
    campaign_id: Optional[NonNegativeInt] = Field(
        description="广告活动ID",
        examples=[70000000000079],
        # - - - - - - - - - -
        default=None,
    )


# . SB Targets
class SbTargeting(AdEntities):
    """查询 SB 关键词或商品定位参数。"""

    ad_type: NonEmptyStr = Field(
        description="SB 广告类型（SB、SBV、ALL） [请求字段 'ads_type']",
        examples=["SB"],
        # - - - - - - - - - -
        alias="ads_type",
    )
    target_type: NonEmptyStr = Field(
        description="SB 投放类型；商品投放可用 product 或 producttarget，关键词用 keyword，全部用 ALL [请求字段 'targeting_type']",
        examples=["producttarget"],
        # - - - - - - - - - -
        alias="targeting_type",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("target_type", mode="before")
    @classmethod
    def _validate_target_type(cls, v: object) -> object:
        """将精确字符串 product 映射为 producttarget。"""
        return "producttarget" if v == "product" else v


# 报告 -------------------------------------------------------------------------------------------------------------------------
# . Ad Reports
class AdReports(AdEntities):
    """查询广告日报参数。日期按输入的年月日查询，不转换时区。缺少日的月份字符串按 1 日处理；越界日可能归一化，建议传入完整有效日期。

    Examples:
        使用广告账号查询指定日期的默认归因范围。

        >>> AdReports(profile_id=90000000000001, report_date="2026-10-01", show_detail=0).model_dump_params()
        {'profile_id': 90000000000001, 'report_date': '2026-10-01', 'show_detail': 0}
    """

    report_date: str = Field(
        description="报告日期",
        examples=["2026-10-01"],
    )
    show_detail: Optional[NonNegativeInt] = Field(
        description="是否展示完整归因期信息 (0: 否, 1: 是；接口默认0)",
        examples=[0],
        # - - - - - - - - - -
        default=None,
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("report_date", mode="before")
    @classmethod
    def _validate_report_date(cls, v: object) -> str:
        """取输入日期的年月日，格式为 YYYY-MM-DD；不转换时区。

        Examples:
            >>> print(AdReports._validate_report_date("2026-10-01"))
            2026-10-01
        """
        dt = utils.validate_datetime(v, False, "广告报告日期")
        return "%04d-%02d-%02d" % (dt.year, dt.month, dt.day)


# . Ad Hour Reports
class AdHourData(Parameter):
    """查询单个广告活动的小时数据。日期按输入的年月日查询，不转换时区。可查询时间范围及聚合维度见对应方法。

    Examples:
        查询指定活动的广告及投放小时数据。

        >>> AdHourData(report_date="2026-10-01", campaign_id=70000000000001, agg_dimension="both_ad_target").model_dump_params()
        {'agg_dimension': 'both_ad_target', 'campaign_id': 70000000000001, 'report_date': '2026-10-01'}
    """

    report_date: str = Field(
        description="报告日期；允许的查询时间范围由所调用接口规定",
        examples=["2026-10-01"],
    )
    campaign_id: NonNegativeInt = Field(
        description="广告活动ID",
        examples=[70000000000204],
    )
    agg_dimension: Optional[NonEmptyStr] = Field(
        description="聚合维度",
        examples=["both_ad_target"],
        # - - - - - - - - - -
        default=None,
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("report_date", mode="before")
    @classmethod
    def _validate_report_date(cls, v: object) -> str:
        """取输入日期的年月日，格式为 YYYY-MM-DD；不转换时区。

        Examples:
            >>> print(AdHourData._validate_report_date("2026-10-01"))
            2026-10-01
        """
        dt = utils.validate_datetime(v, False, "广告报告日期")
        return "%04d-%02d-%02d" % (dt.year, dt.month, dt.day)


# . SP Query Reports
class SpQueryReports(AdReports):
    """查询 SP 用户搜索词日报参数。

    Examples:
        查询指定日期的关键词搜索词。

        >>> SpQueryReports(profile_id=90000000000001, report_date="2026-10-01", target_type="keyword").model_dump_params()
        {'profile_id': 90000000000001, 'report_date': '2026-10-01', 'target_type': 'keyword'}
    """

    target_type: NonEmptyStr = Field(
        description="投放目标类型 (keyword: 关键词；target: 商品投放或关键词组)",
        examples=["keyword"],
    )


# . SB Target Reports
class SbTargetingReports(AdReports):
    """查询 SB 广告投放日报参数。

    Examples:
        序列化后的请求参数：

        .. code-block:: json

            {
                "length": 2,
                "offset": 0,
                "profile_id": 9000000000000005,
                "report_date": "2026-10-01",
                "sponsored_type": "ALL",
                "target_type": "keyword"
            }
    """

    ad_type: NonEmptyStr = Field(
        description="SB广告类型；请求字段sponsored_type，官方当前支持ALL",
        examples=["ALL"],
        # - - - - - - - - - -
        alias="sponsored_type",
    )
    target_type: NonEmptyStr = Field(
        description="SB 投放类型；商品投放输入 product 时映射为 producttarget，其他可用类型包括 keyword、ALL",
        examples=["keyword"],
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("target_type", mode="before")
    @classmethod
    def _validate_target_type(cls, v: object) -> object:
        """将精确字符串 product 映射为 producttarget。"""
        return "producttarget" if v == "product" else v


# . SB Query Reports
class SbQueryReports(AdReports):
    """查询 SB 用户搜索词日报参数。

    Examples:
        序列化后的请求参数：

        .. code-block:: json

            {
                "length": 2,
                "offset": 0,
                "profile_id": 900000000000002,
                "report_date": "2026-10-01",
                "target_type": "keyword"
            }
    """

    target_type: NonEmptyStr = Field(
        description="搜索词投放类型：keyword 为关键词，target 为商品投放",
        examples=["keyword"],
    )


# . DSP Reports
class DspReports(PageOffsetAndLength):
    """查询 DSP 订单日报参数。

    Args:
        start_date (str | date | datetime): 报告开始日期，包含当日，输出为YYYY-MM-DD。
        end_date (str | date | datetime): 报告结束日期，包含当日；接口要求查询间隔不超过90天。
        profile_id (int | None): DSP账户ID，来源为AdProfiles返回的profile_id；沿用非负整数校验，发送为字符串。
            与advertiser_id至少提供一项；同时提供时接口优先使用advertiser_id。
        advertiser_id (int | None): 广告主ID，默认None并省略，发送为非负整数。
        next_token (str | None): 上一页返回的Base64游标，默认None并省略；给定字符串去除首尾空白后须非空。
        offset (int | None): 从0开始的分页偏移量，默认None并省略；接口默认0，显式0保留。
        length (int | None): 分页长度，默认None并省略；接口默认20，显式0保留。

    Raises:
        pydantic.ValidationError: 日期缺失或无法解析、两个标识均为None，或给定的标识、游标和分页字段不符合校验规则。

    Examples:
        使用DSP账户ID查询，账号ID在请求字典中输出为字符串。

        >>> DspReports(start_date="2022-10-05", end_date="2022-12-01", profile_id=90000000000001).model_dump_params()
        {'end_date': '2022-12-01', 'profile_id': '90000000000001', 'start_date': '2022-10-05'}

        也可使用广告主ID，输出请求键按接口协议序列化。

        >>> DspReports(start_date="2022-10-05", end_date="2022-12-01", advertiser_id=80000000000001).model_dump_params()
        {'dsp_advertiser_id': 80000000000001, 'end_date': '2022-12-01', 'start_date': '2022-10-05'}
    """

    start_date: str = Field(
        description="报告开始日期，包含当日，输出为YYYY-MM-DD；接口要求查询间隔不超过90天",
        examples=["2022-10-05"],
    )
    end_date: str = Field(
        description="报告结束日期，包含当日，输出为YYYY-MM-DD；接口要求查询间隔不超过90天",
        examples=["2022-12-01"],
    )
    profile_id: Optional[NonNegativeInt] = Field(
        description="DSP账户ID，来源为AdProfiles.profile_id；与advertiser_id至少提供一项，输入按非负整数校验并发送为字符串；同时提供时接口优先使用advertiser_id",
        examples=[90000000000001],
        # - - - - - - - - - -
        default=None,
    )
    advertiser_id: Optional[NonNegativeInt] = Field(
        description="广告主ID；与profile_id至少提供一项，同时提供时接口优先使用此标识；None省略请求键",
        examples=[80000000000001],
        # - - - - - - - - - -
        serialization_alias="dsp_advertiser_id",
        default=None,
    )
    next_token: Optional[NonEmptyStr] = Field(
        description="上一页最后一条记录ID经Base64编码的分页游标；首次请求可省略，None省略请求键，给定字符串去除首尾空白后须非空",
        examples=["NzAwMDAwMDAwMDAwMDAx"],
        # - - - - - - - - - -
        default=None,
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @model_validator(mode="after")
    def _validate_identifiers(self) -> DspReports:
        """要求至少一个账号或广告主标识不是None。

        Returns:
            DspReports: 当前模型实例，同时保留两个已提供的标识。

        Raises:
            ValueError: profile_id和advertiser_id均为None。
        """
        if self.profile_id is None and self.advertiser_id is None:
            raise ValueError("profile_id和advertiser_id至少提供一项")
        return self

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_serializer("profile_id")
    def _serialize_profile_id(self, v: Optional[int]) -> Optional[str]:
        """将已验证的账号ID按接口要求输出为字符串。

        Args:
            v (int | None): 按既有非负整数规则解析后的账号ID。

        Returns:
            str | None: 账号ID字符串；未提供时返回None，由请求字典省略。
        """
        return None if v is None else str(v)

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def _validate_date(
        cls, v: str | datetime.date | datetime.datetime, info: ValidationInfo
    ) -> str:
        """按既有日期解析规则输出DSP报告日期。

        Args:
            v (str | date | datetime): 校验前的日期输入。
            info (ValidationInfo): 正在校验的日期字段，用于错误提示。

        Returns:
            str: YYYY-MM-DD日期文本；不额外校验起止顺序或90天查询间隔。

        Raises:
            ValueError: 输入为None或既有日期解析器无法解析输入。
        """
        dt = utils.validate_datetime(v, False, "DSP报告日期 %s" % info.field_name)
        return "%04d-%02d-%02d" % (dt.year, dt.month, dt.day)


# 报表下载 ----------------------------------------------------------------------------------------------------------------------
# . Download ABA Report
class DownloadAbaReport(Parameter):
    """查询指定国家和周起始日期的 ABA 报告下载信息参数。

    Args:
        country_code (str): 两字符国家代码，如US；去除首尾空白，请求别名为country。
        start_date (str | date | datetime): 周报告起始日期，请求别名为data_start_time，输出为YYYY-MM-DD。
            以周日为每周起点，归并到输入日期当天或之前最近的周日；接口仅支持最近45天的周日，模型不额外校验该范围。

    Raises:
        pydantic.ValidationError: 必填参数缺失、国家代码不符合两字符规则，或日期无法解析。

    Examples:
        使用所选日期生成其所在周的请求参数。

        .. code-block:: python

            parameters = DownloadAbaReport(country_code="US", start_date="2026-09-18")
            print(parameters.model_dump_params())
    """

    country_code: CountryCode = Field(
        description="两字符国家代码，去除首尾空白 [请求字段 'country']",
        examples=["US"],
        # - - - - - - - - - -
        alias="country",
    )
    start_date: str = Field(
        description="周报告起始日期（周日），输出为YYYY-MM-DD；输入转换为当天或之前最近的周日，周日保持不变；接口仅支持最近45天 [请求字段 'data_start_time']",
        examples=["2026-10-04"],
        # - - - - - - - - - -
        alias="data_start_time",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("start_date", mode="before")
    @classmethod
    def _validate_start_date(cls, v: str | datetime.date | datetime.datetime) -> str:
        """按周日为每周起点，将所选日期归并到该周周日并输出年月日。

        Args:
            v (str | date | datetime): 校验前的日期输入。

        Returns:
            str: YYYY-MM-DD日期文本；取输入日期当天或之前最近的周日，不校验最近45天范围。

        Raises:
            ValueError: 输入为None或既有日期解析器无法解析输入。
        """
        dt = utils.validate_datetime(v, False, "ABA报表开始日期")
        # rsTimes 的周从周一开始；ABA的周从周日开始。
        if not dt.is_weekday("Sun"):
            dt = dt.to_prev_weekday("Sun")
        return "%04d-%02d-%02d" % (dt.year, dt.month, dt.day)


# 操作日志 ----------------------------------------------------------------------------------------------------------------------
# . Ads Operation Logs
class AdsOperationLogs(PageOffsetAndLength):
    """查询指定店铺的广告操作日志。起止日期间隔不得超过一个月；可同时传入非空游标和 offset；按偏移量分页可能有遗漏、重叠或顺序差异。

    Examples:
        将日期、广告类型和请求别名序列化。

        >>> AdsOperationLogs(sid=10105, start_date="2026-10-01", end_date="2026-10-16", ad_type="SP", operation_target="campaigns", log_source="all").model_dump_params()
        {'end_date': '2026-10-16', 'log_source': 'all', 'operate_type': 'campaigns', 'sid': 10105, 'sponsored_type': 'sp', 'start_date': '2026-10-01'}
        >>> AdsOperationLogs.model_validate_params({"sid": 10105, "start_date": "2026-10-01", "end_date": "2026-10-16", "sponsored_type": "SP", "operate_type": "campaigns", "log_source": "all", "offset": 0, "length": 4})
        {'end_date': '2026-10-16', 'length': 4, 'log_source': 'all', 'offset': 0, 'operate_type': 'campaigns', 'sid': 10105, 'sponsored_type': 'sp', 'start_date': '2026-10-01'}
    """

    sid: NonNegativeInt = Field(
        description="领星店铺ID",
        examples=[10105],
    )
    start_date: str = Field(
        description="操作日志开始日期；起止日期间隔不得超过一个月",
        examples=["2026-10-01"],
    )
    end_date: str = Field(
        description="操作日志结束日期",
        examples=["2026-10-16"],
    )
    ad_type: str = Field(
        description="广告类型：SP、SB、SD（不区分大小写） [请求字段 'sponsored_type']",
        examples=["SP"],
        # - - - - - - - - - -
        alias="sponsored_type",
    )
    operation_target: NonEmptyStr = Field(
        description="操作对象：campaigns（广告活动）、adGroups（广告组）、productAds（广告）、keywords（关键词）、negativeKeywords（否定关键词）、targets（商品投放）、negativeTargets（否定商品投放）、profiles（预算设置） [请求字段 'operate_type']",
        examples=["campaigns"],
        # - - - - - - - - - -
        alias="operate_type",
    )
    log_source: NonEmptyStr = Field(
        description="日志来源：all（全部）、erp（仅 ERP）、amazon（仅亚马逊后台）",
        examples=["all"],
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    next_token: Optional[NonEmptyStr] = Field(
        description="上一页返回的非空分页游标，可与 offset 同时传入",
        examples=["example-cursor"],
        # - - - - - - - - - -
        default=None,
    )

    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def _validate_date(cls, v: object, info: ValidationInfo) -> str:
        """取输入日期的年月日，格式为 YYYY-MM-DD；不转换时区。

        Examples:
            >>> AdsOperationLogs(sid=10105, start_date="2026-10-01 12:30:00", end_date="2026-10-16", ad_type="SP", operation_target="campaigns", log_source="all").start_date
            '2026-10-01'
        """
        dt = utils.validate_datetime(v, False, "广告操作日志日期 %s" % info.field_name)
        return "%04d-%02d-%02d" % (dt.year, dt.month, dt.day)

    @field_validator("ad_type", mode="before")
    @classmethod
    def _validate_ad_type(cls, v: object) -> str:
        """将广告类型转为小写。

        Examples:
            >>> AdsOperationLogs._validate_ad_type("SP")
            'sp'
        """
        if not isinstance(v, str):
            raise ValueError("广告类型必须是字符串")
        return v.lower()
