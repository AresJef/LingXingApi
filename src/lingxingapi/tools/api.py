# -*- coding: utf-8 -*-c
from __future__ import annotations
import datetime
from typing import Literal
from lingxingapi import errors
from lingxingapi.base.api import BaseAPI
from lingxingapi.tools import param, route, schema

# Type Aliases ---------------------------------------------------------------------------------------------------------
ALERT_SEARCH_FIELD = Literal["rule_name", "asin", "msku"]


# API ------------------------------------------------------------------------------------------------------------------
class ToolsAPI(BaseAPI):
    """领星API `工具数据` 接口

    ## Notice
    请勿直接实例化此类
    """

    # 公共 API --------------------------------------------------------------------------------------
    async def MonitorKeywords(
        self,
        *,
        mid: int | None = None,
        start_date: str | datetime.date | datetime.datetime | None = None,
        end_date: str | datetime.date | datetime.datetime | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.MonitorKeywords:
        """查询关键词监控记录。

        ## Docs
        领星接口文档: 工具.[关键词列表](https://apidoc.lingxing.com/new/api-docs/Tools/GetKeywordList/)

        Args:
            mid (int | None): 领星国家 ID，传单个整数；此接口可能不按国家筛选。
            start_date (str | date | datetime | None): 关键词开始监控日期的下限（含）；字符串可用 YYYY-MM-DD。与 end_date 同时提供才筛选。
            end_date (str | date | datetime | None): 关键词开始监控日期的上限（含）；字符串可用 YYYY-MM-DD。与 start_date 同时提供才筛选。
            offset (int | None): 跳过的记录数，默认 0，不是页码。
            length (int | None): 每页最多返回的记录数，默认 20，可填 1 至 2000。

        Returns:
            tools.schema.MonitorKeywords: 本页监控记录及符合条件的总数。

        Examples:
            查询指定日期开始监控的关键词。输出只展示一条明细，计数保留完整查询的结果。

            .. code-block:: python

                result = await client.tools.MonitorKeywords(
                    offset=0,
                    length=2000,
                    start_date="2025-10-30",
                    end_date="2025-10-30",
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # 提示信息
                    "message": "success",
                    # 错误信息
                    "errors": [],
                    # 请求 ID
                    "request_id": "00000000-0000-4000-8000-000000000001",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 本页实际返回的记录数
                    "response_count": 146,
                    # 符合条件的总记录数
                    "total_count": 146,
                    # 关键词监控记录
                    "data": [
                        {
                            # 关键词监控记录 ID。
                            "monitor_id": 800004,
                            # 监控所在国家或地区。
                            "monitor_country": "美国",
                            # 监控邮编对应的城市。
                            "monitor_city": "New york",
                            # 监控使用的邮编或地区标识。
                            "monitor_postcode": "10008",
                            # 监控终端：1 电脑端，2 移动端。
                            "monitor_type": 1,
                            # 创建这条关键词监控记录的用户姓名。
                            "monitor_creator_name": "示例员工03",
                            # 负责这条关键词监控的用户姓名列表。
                            "monitor_user_names": ["示例员工03"],
                            # ASIN 监控的创建时间。
                            "monitor_asin_create_time": "2025-10-21 15:35",
                            # 关键词开始监控的时间；按日期筛选时使用此时间。
                            "monitor_keyword_create_time": "2025-10-30 14:14",
                            # 监控更新时间。
                            "monitor_update_time": "2026-11-30 12:00",
                            # 被监控的关键词。
                            "keyword": "示例关键词02",
                            # 该 ASIN 的关键词监控记录总数，不是去重后的关键词数或本页条数。
                            "keyword_count": 128,
                            # 关键词备注。
                            "keyword_note": "",
                            # 被监控的 ASIN。
                            "asin": "TESTASIN02",
                            # 被监控 ASIN 的备注。
                            "asin_note": "",
                            # 被监控 ASIN 对应的父 ASIN。
                            "parent_asin": "",
                            # 被监控 ASIN 的商品标题。
                            "title": "",
                            # 关键词排名类型：0 自然排名，1 广告排名。
                            "rank_type": 1,
                            # 关键词总排名；1000 表示未进前 6 页。
                            "keyword_rank": 1000,
                            # 关键词排名说明。
                            "keyword_rank_desc": "-(未进前6页)",
                            # 关键词排名所在的搜索结果页，不是接口分页；1000 表示未进前 6 页。
                            "keyword_page": 1000,
                            # 关键词在该页内的排名；0 表示获取中，1000 表示未进前 6 页。
                            "keyword_page_rank": 1000,
                            # SBV 广告排名页；0 表示获取中，1000 表示未进前 6 页，-1 表示没有 SBV 排名。
                            "sbv_page": 1000,
                            # SBV 广告排名说明。
                            "sbv_rank_desc": "未进前6页",
                        },
                    ],
                }
        """
        url = route.MONITOR_KEYWORDS
        # 构建参数
        args = {
            "mid": mid,
            "start_date": start_date,
            "end_date": end_date,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.MonitorKeywords.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.MonitorKeywords.model_validate(data)

    async def MonitorAsins(
        self,
        *,
        start_time: str | datetime.date | datetime.datetime | None = None,
        end_time: str | datetime.date | datetime.datetime | None = None,
        monitor_levels: int | list[int] | None = None,
        search_value: str | list[str] | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.MonitorAsins:
        """查询亚马逊竞品监控记录。

        ## Docs
        领星接口文档: 工具.[查询竞品监控列表](https://apidoc.lingxing.com/new/api-docs/Tools/CompetitiveMonitorList/)

        Args:
            start_time (str | date | datetime | None): 竞品更新时间的起点；传入后不保证按该时间筛选。
            end_time (str | date | datetime | None): 竞品更新时间的终点；传入后不保证按该时间筛选。
            monitor_levels (int | list[int] | None): 竞品等级筛选：0 未分级，1 A，2 B，3 C，4 D；可同时选择多个等级。
            search_value (str | list[str] | None): 按 ASIN 精确查询；建议一次传一个完整 ASIN，传入多个可能返回空结果。
            offset (int | None): 分页偏移量，默认 0，按整页定位；例如页长为 2 时，偏移量 2 和 3 均从第 3 条开始。
            length (int | None): 每页返回的最大记录数，默认 20，上限 200；设为 0 时只返回总数，不返回明细。

        Returns:
            tools.schema.MonitorAsins: 本页竞品监控记录及符合条件的总数。

        Examples:
            按单个 ASIN 查询竞品监控。非空子列表只展示一条代表项。

            .. code-block:: python

                result = await client.tools.MonitorAsins(search_value="TESTASIN01", offset=0, length=200)
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    'code': 0,
                    # 提示信息
                    'message': 'success',
                    # 错误信息
                    'errors': [],
                    # 请求 ID
                    'request_id': '123B44C1-ECBC-251A-D3F9-E0D49B2DEC85',
                    # 响应时间
                    'response_time': '2001-05-07 05:14:42',
                    # 本页记录数
                    'response_count': 1,
                    # 符合条件的总记录数
                    'total_count': 1,
                    # 本页竞品监控记录
                    'data': [
                        {
                            # 竞品监控状态：0 暂停监控，1 监控中。
                            'monitor_status': 1,
                            # 竞品等级，取值为 A、B、C 或 D；未分级时为空字符串。
                            'monitor_level': 'A',
                            # 创建这条竞品监控记录的用户 ID。
                            'monitor_creator_id': '80000001',
                            # 创建这条竞品监控记录的用户姓名。
                            'monitor_creator_name': '示例员工01',
                            # 负责这条竞品监控的用户 ID 列表。
                            'monitor_user_ids': ['80000001'],
                            # 最近一次变动涉及的事项，例如 Buy Box 价格、标题或图片。
                            'latest_update_events': ['Buybox价格'],
                            # 领星站点 ID。
                            'mid': 5,
                            # 被监控竞品的 ASIN。
                            'asin': 'TESTASIN01',
                            # 竞品对应的父 ASIN。
                            'parent_asin': '',
                            # 竞品关联的子 ASIN 列表。
                            'child_asins': [],
                            # 竞品的商品标题。
                            'title': '示例竞品01',
                            # 竞品的亚马逊商品页链接。
                            'asin_url': 'https://www.amazon.de/dp/TESTASIN01',
                            # 竞品的搜索词。
                            'search_term': '',
                            # 竞品的商品价格。
                            'price': 29.96,
                            # 亚马逊商品页显示的划线标价。
                            'list_price': 35.99,
                            # 商品价格的货币符号。
                            'price_currency_symbol': '€',
                            # 当前 Buy Box 价格。
                            'buybox_price': 29.96,
                            # 添加监控后首次采集的 Buy Box 价格。
                            'buybox_initial_price': 32.99,
                            # 当前 Buy Box 价格的货币符号。
                            'buybox_currency_symbol': '€',
                            # 以美元表示的当前 Buy Box 价格。
                            'buybox_price_usd': 33.38,
                            # 领星返回的竞品平均价格。
                            'avg_price_30d': 0.0,
                            # 竞品平均价格的货币符号。
                            'avg_price_currency_symbol': '$',
                            # 领星根据亚马逊商品页的购买人数提示估算的竞品近 30 天销量，不是实际成交件数。
                            'sales_qty_30d': 2000,
                            # 竞品的评价星级。
                            'review_stars': '4.2',
                            # 竞品的评价数量。
                            'review_count': '1451',
                            # 竞品的亚马逊大类目名称。
                            'category': 'Computer & Zubehör',
                            # 竞品当前的亚马逊大类目排名。
                            'category_rank': '368',
                            # 添加监控后首次采集的亚马逊大类目排名。
                            'category_initial_rank': 355,
                            # 竞品的亚马逊小类目及对应排名。
                            'subcategories': [
                                {
                                    # 亚马逊小类目名称。
                                    'subcategory': 'Tintenpatronen für Tintenstrahldrucker',
                                    # 当前的亚马逊小类目排名。
                                    'subcategory_rank': 35,
                                    # 添加监控后首次采集的亚马逊小类目排名。
                                    'subcategory_initial_rank': 44,
                                },
                            ],
                            # 当前 FBA 卖家数量。
                            'fba_seller_count': 1,
                            # 添加监控后首次采集的 FBA 卖家数量。
                            'fba_seller_initial_count': 0,
                            # 当前 FBM 卖家数量。
                            'fbm_seller_count': 0,
                            # 添加监控后首次采集的 FBM 卖家数量。
                            'fbm_seller_initial_count': 0,
                            # 竞品主图链接。
                            'image_url': 'https://example.com/images/monitor-asin-00.jpg',
                            # 竞品轮播图链接列表。
                            'images': ['https://example.com/images/monitor-asin-01.jpg'],
                            # 竞品的商品要点列表。
                            'bullet_points': ['示例商品要点01'],
                            # 竞品商品的重量。
                            'item_weight': '',
                            # 竞品商品的尺寸。
                            'product_dimensions': '',
                            # 在领星中为竞品设置的分类。
                            'asin_categories': [
                                {
                                    # 竞品分类名称。
                                    'category_name': '分类1',
                                },
                            ],
                        },
                    ],
                }
        """
        url = route.MONITOR_ASINS
        # 构建参数
        args = {
            "start_time": start_time,
            "end_time": end_time,
            "monitor_levels": monitor_levels,
            "search_field": "asin",
            "search_value": search_value,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.MonitorAsins.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.MonitorAsins.model_validate(data)

    async def ProductAlerts(
        self,
        *,
        start_date: str,
        end_date: str,
        status: int,
        sids: list[int] | None = None,
        alert_model_ids: list[int] | None = None,
        search_field: ALERT_SEARCH_FIELD | None = None,
        search_value: str | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.ProductAlerts:
        """查询已触发的商品预警消息，不查询预警规则配置。

        ## Docs
        领星接口文档: 工具.[查询预警消息列表 - 商品](https://apidoc.lingxing.com/new/api-docs/Tools/warningMessageGoodsList/)

        Args:
            start_date (str): 提醒日期的起点（含），格式 YYYY-MM-DD。与 end_date 相差不超过 90 天。
            end_date (str): 提醒日期的终点（含），格式 YYYY-MM-DD。与 start_date 相差不超过 90 天。
            status (int): 0 仅待处理，1 全部（含已处理和待处理）。
            sids (list[int] | None): 店铺 ID 列表。
            alert_model_ids (list[int] | None): 预警模型 ID 列表，例如 1 为 Listing 调价、21 为 Buy Box 丢失。
            search_field (str | None): 搜索字段：rule_name 规则名称、asin ASIN、msku MSKU；搜索时与 search_value 一起传。
            search_value (str | None): 搜索值，一次传一个字符串；与 search_field 一起传。
            offset (int | None): 分页偏移量，须为非负整数。
            length (int | None): 每页最多返回的记录数，须为非负整数；领星默认 50，上限 200。

        Returns:
            tools.schema.ProductAlerts: 本页商品预警消息和符合查询条件的总数。

        Examples:
            查询指定提醒日期内的全部处理状态；没有匹配消息时，明细为空。

            .. code-block:: python

                result = await client.tools.ProductAlerts(
                    start_date="2026-09-05",
                    end_date="2026-12-03",
                    status=1,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码：0 表示成功。
                    "code": 0,
                    # 响应提示。
                    "message": "success",
                    # 错误明细。
                    "errors": [],
                    # 请求链路 ID。
                    "request_id": "example-request-id",
                    # 响应时间。
                    "response_time": "2001-05-07 05:14:42",
                    # 本页实际返回的消息数量。
                    "response_count": 0,
                    # 符合查询条件的总数。
                    "total_count": 0,
                    # 本页商品预警消息。
                    "data": [],
                }
        """
        url: str = route.PRODUCT_ALERTS
        args: dict[str, object] = {
            "start_date": start_date,
            "end_date": end_date,
            "status": status,
            "sids": sids,
            "alert_model_ids": alert_model_ids,
            "search_field": search_field,
            "search_value": search_value,
            "offset": offset,
            "length": length,
        }
        try:
            p: param.ProductAlerts = param.ProductAlerts.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        data: object = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.ProductAlerts.model_validate(data)

    async def InventoryAlerts(
        self,
        *,
        start_date: str,
        end_date: str,
        status: int,
        alert_model_ids: list[int] | None = None,
        product_types: list[int] | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.InventoryAlerts:
        """查询本地或亚马逊库存及库龄预警消息。

        ## Docs
        领星接口文档: 工具.[查询预警消息列表 - 库存](https://apidoc.lingxing.com/new/api-docs/Tools/warningMessageInventoryList/)

        Args:
            start_date (str): 提醒日期的起点（含），格式 YYYY-MM-DD。领星文档规定起止日期相差不超过 90 天。
            end_date (str): 提醒日期的终点（含），格式 YYYY-MM-DD。领星文档规定起止日期相差不超过 90 天。
            status (int): 消息处理状态筛选：0 仅待处理，1 全部（含待处理和已处理）。
            alert_model_ids (list[int] | None): 预警模型 ID 列表：4 本地库存、5 亚马逊库存、22 本地库龄、23 亚马逊库龄。
            product_types (list[int] | None): 监控对象的类型列表：2 按 MSKU，3 按 SKU、仓库、店铺和 FNSKU 的组合。
            offset (int | None): 分页偏移量，须为非负整数。
            length (int | None): 每页最多返回的记录数，须为非负整数；领星默认 50，上限 200。

        Returns:
            tools.schema.InventoryAlerts: 本页库存预警消息和符合查询条件的总数。

        Examples:
            查询指定提醒日期内的全部处理状态；没有匹配消息时，明细为空。

            .. code-block:: python

                result = await client.tools.InventoryAlerts(
                    start_date="2026-11-04",
                    end_date="2026-12-03",
                    status=1,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码：0 表示成功。
                    "code": 0,
                    # 响应提示。
                    "message": "success",
                    # 错误明细。
                    "errors": [],
                    # 请求链路 ID。
                    "request_id": "example-request-id",
                    # 响应时间。
                    "response_time": "2001-05-07 05:14:42",
                    # 本页实际返回的消息数量。
                    "response_count": 0,
                    # 符合查询条件的总数。
                    "total_count": 0,
                    # 本页库存预警消息。
                    "data": [],
                }
        """
        url: str = route.INVENTORY_ALERTS
        args: dict[str, object] = {
            "start_date": start_date,
            "end_date": end_date,
            "status": status,
            "alert_model_ids": alert_model_ids,
            "product_types": product_types,
            "offset": offset,
            "length": length,
        }
        try:
            p: param.InventoryAlerts = param.InventoryAlerts.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        data: object = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.InventoryAlerts.model_validate(data)
