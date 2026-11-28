# -*- coding: utf-8 -*-
from __future__ import annotations

import datetime
from typing import Literal
from lingxingapi import errors
from lingxingapi.base.api import BaseAPI
from lingxingapi.warehourse import param, route, schema

# Type Aliases ---------------------------------------------------------------------------------------------------------
INVENTORY_SEARCH_FIELD = param.INVENTORY_SEARCH_FIELD
SELLER_INVENTORY_SEARCH_FIELD = Literal[
    "msku",
    "lsku",
    "fnsku",
    "product_name",
    "transaction_number",
    "batch_number",
    "source_batch_number",
    "purchase_plan_number",
    "purchase_number",
    "receiving_number",
]


# API ------------------------------------------------------------------------------------------------------------------
class WarehouseAPI(BaseAPI):
    """领星API `仓库数据` 接口

    ## Notice
    请勿直接实例化此类
    """

    # 公共 API --------------------------------------------------------------------------------------
    # . 仓库 - 仓库设置
    async def Warehouses(
        self,
        *,
        warehouse_type: int | None = None,
        overseas_warehouse_subtype: int | None = None,
        is_deleted: int | list[int] | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.Warehouses:
        """查询仓库

        ## Docs
        领星接口文档: 仓库.[查询仓库列表](https://apidoc.lingxing.com/new/api-docs/Warehouse/WarehouseLists/)

        Args:
            warehouse_type (int | None): 仓库类型：1 本地仓，3 海外仓，4 亚马逊平台仓，6 AWD 仓。省略时领星默认查询本地仓。
            overseas_warehouse_subtype (int | None): 海外仓库子类型：1 无 API，2 有 API；仅 warehouse_type=3 时生效，省略则不按子类型筛选。
            is_deleted (int | list[int] | None): 删除状态：0 查未删除，1 查已删除，传 [0, 1] 同时查询两种状态；省略时领星默认查未删除。
            offset (int | None): 分页偏移量，省略时领星默认使用 0。
            length (int | None): 每页请求的记录数，省略时领星默认使用 1000。

        Returns:
            warehourse.schema.Warehouses: 查询到的仓库列表。

        Examples:
            查询海外仓；输出仅展示一条明细，计数仍为完整响应的原值。

            .. code-block:: python

                result = await client.warehouse.Warehouses(warehouse_type=3, length=50)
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
                    "request_id": "93AB514A-4726-4F5B-A319-EAEC001F0000",
                    # 响应时间
                    "response_time": "2001-01-01 00:00:00",
                    # 完整响应返回的仓库数量
                    "response_count": 8,
                    # 匹配的仓库总数
                    "total_count": 8,
                    # 仅展示一条完整仓库明细
                    "data": [
                        {
                            # 领星系统仓库的 ID。 [原字段 'wid']
                            "warehouse_id": 800009,
                            # 领星系统中的仓库名称，与第三方系统里的仓名区分。 [原字段 'name']
                            "warehouse_name": "示例服务商001 示例第三方仓003",
                            # 仓库类型：1 本地仓，3 海外仓，4 亚马逊平台仓，6 AWD 仓。 [原字段 'type']
                            "warehouse_type": 3,
                            # 领星系统仓库的国家代码，未提供时为空字符串。 [原字段 'country_code']
                            "warehouse_country_code": "GB",
                            # 海外仓库子类型：1 无 API，2 有 API；非海外仓返回 0，表示不适用。 [原字段 'sub_type']
                            "overseas_warehouse_subtype": 2,
                            # 第三方海外仓服务商的 ID，不是仓库 ID；未关联服务商时为 0。 [原字段 'wp_id']
                            "provider_id": 900002,
                            # 第三方海外仓服务商的名称，未关联服务商时为空字符串。 [原字段 'wp_name']
                            "provider_name": "示例服务商001",
                            # 第三方服务商系统里的仓库名称。 [原字段 't_warehouse_name']
                            "third_party_warehouse_name": "示例第三方仓003",
                            # 第三方服务商系统里的仓库代码。 [原字段 't_warehouse_code']
                            "third_party_warehouse_code": "DEMO-WH-004",
                            # 第三方仓库所在的国家或地区，保留领星返回值，不表示详细地址。 [原字段 't_country_area_name']
                            "third_party_warehouse_location": "英国",
                            # 单个第三方仓的启用状态：1 启用，0 未启用或不适用；与服务商同步状态和仓库删除标志不同。 [原字段 't_status']
                            "third_party_warehouse_status": 1,
                            # 领星系统仓库是否已删除：0 未删除，1 已删除；与第三方仓是否启用独立。 [原字段 'is_delete']
                            "is_deleted": 0,
                        },
                    ],
                }
        """
        url = route.WAREHOUSES
        # 解析并验证参数
        args = {
            "warehouse_type": warehouse_type,
            "overseas_warehouse_subtype": overseas_warehouse_subtype,
            "is_deleted": is_deleted,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.Warehouses.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.Warehouses.model_validate(data)

    async def WarehouseBins(
        self,
        *,
        warehouse_ids: int | list[int] | None = None,
        bin_ids: int | list[int] | None = None,
        bin_status: int | None = None,
        bin_type: int | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.WarehouseBins:
        """查询本地仓位及其关联商品。

        ## Docs
        领星接口文档: 仓库.[查询本地仓位列表](https://apidoc.lingxing.com/new/api-docs/Warehouse/warehouseBin/)

        Args:
            warehouse_ids (int | list[int] | None): 按仓库 ID 筛选，接受一个 ID 或非空 ID 列表；省略时不按仓库筛选。
            bin_ids (int | list[int] | None): 按仓位 ID 筛选，接受一个 ID 或非空 ID 列表；省略时不按仓位筛选。
            bin_status (int | None): 仓位状态筛选：1 禁用，2 启用；省略时使用接口默认行为。
            bin_type (int | None): 仓位类型筛选：5 可用，6 次品；省略时不按类型筛选。
            offset (int | None): 分页偏移量。
            length (int | None): 每页请求的记录数。

        Returns:
            warehourse.schema.WarehouseBins: 本页仓位列表和仓位条数。无匹配时 data 为空；
                非空时每条仓位的 skus 是商品关联，不是库存数量。仓位及商品字段的
                非空示意见 warehourse.schema.WarehouseBin 和 WarehouseBinItem。

        Examples:
            按仓库和仓位查询。非空输出按领星官方成功响应的结构示意，
            只展示一个仓位及其中一条商品关联。示例 ID 需换成实际 ID。

            .. code-block:: python

                result = await client.warehouse.WarehouseBins(
                    warehouse_ids=990101, bin_ids=990201, bin_status=2,
                    bin_type=5, offset=0, length=1,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码。
                    "code": 0,
                    # 响应消息。
                    "message": "success",
                    # 错误详情。
                    "errors": [],
                    # 请求链路 ID。
                    "request_id": "99000000-0000-4000-8000-000000000001",
                    # 响应生成时间。
                    "response_time": "2001-01-01 00:00:00",
                    # 本页实际返回的仓位条数。
                    "response_count": 1,
                    # 符合条件的仓位总数。
                    "total_count": 2,
                    # 仓位明细。
                    "data": [
                        {
                            # 仓位所属的领星仓库 ID。
                            "warehouse_id": 990101,
                            # 仓库名称。
                            "warehouse_name": "示例仓库",
                            # 领星仓位 ID。
                            "bin_id": 990201,
                            # 仓位名称。
                            "bin_name": "A-1-3",
                            # 仓位类型。
                            "bin_type": 5,
                            # 领星返回的仓位状态。
                            "bin_status": 2,
                            # 仓位关联的商品，不是库存数量。
                            "skus": [
                                {
                                    # 领星店铺 ID。
                                    "sid": 990401,
                                    # 店铺名称。
                                    "seller_name": "示例店铺",
                                    # 本地商品 ID。
                                    "lsku_id": 990302,
                                    # 本地商品 SKU。
                                    "lsku": "DEMO-LOCAL-B",
                                    # 亚马逊 FNSKU。
                                    "fnsku": "X0DEMO0001",
                                    # 商品名称。
                                    "product_name": "示例商品 B",
                                },
                            ],
                        },
                    ],
                }
        """
        url = route.WAREHOUSE_BINS
        # 解析并验证参数
        args = {
            "warehouse_ids": warehouse_ids,
            "bin_ids": bin_ids,
            "bin_status": bin_status,
            "bin_type": bin_type,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.WarehouseBins.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.WarehouseBins.model_validate(data)

    # . 仓库 - 库存&流水
    async def FbaInventory(
        self,
        sids: int | list[int],
        *,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.FbaInventory:
        """查询FBA库存

        ## Docs
        领星接口文档: 仓库.[查询FBA库存列表](https://apidoc.lingxing.com/new/api-docs/Warehouse/FBAStock/)

        Args:
            sids (int | list[int]): 领星店铺 ID，接受单个 ID 或非空 ID 列表。
            offset (int | None): 分页偏移量，省略时使用 0。
            length (int | None): 每页请求的记录数，省略时使用 15。

        Returns:
            warehourse.schema.FbaInventory: 查询到的库存明细；返回父 ASIN 和预留总件数。
            本页条数和全部匹配条数分别由 response_count 和 total_count 表示。

        Examples:
            查询一个店铺的第一页，每页请求 4 条。输出只展示本页中的一条完整明细，计数不缩略。

            .. code-block:: python

                result = await client.warehouse.FbaInventory(sids=9001, offset=0, length=4)
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码。
                    "code": 0,
                    # 提示信息。
                    "message": "success",
                    # 错误详情。
                    "errors": [],
                    # 请求 ID。
                    "request_id": "93AB514A-4726-4F5B-A319-EAEC001F0101",
                    # 响应时间。
                    "response_time": "2001-01-01 00:00:00",
                    # 本页实际返回的库存明细条数。
                    "response_count": 4,
                    # 匹配查询条件的库存明细总数。
                    "total_count": 7,
                    # 库存明细列表。
                    "data": [
                        {
                            # 仓库名称。 [原字段 'wname']
                            "warehouse_name": "示例仓库01",
                            # 领星店铺 ID；与 msku 一起标识本接口的库存明细。
                            "sid": 9001,
                            # 亚马逊商品 ASIN。
                            "asin": "B0EX000001",
                            # 商品的父 ASIN。
                            "parent_asin": "B0EX000001",
                            # 亚马逊卖家 SKU；与 sid 一起标识本接口的库存明细。
                            "msku": "EXAMPLE-SKU-001",
                            # 领星本地 SKU。 [原字段 'sku']
                            "lsku": "EXAMPLE-SKU-001",
                            # 亚马逊 FNSKU。
                            "fnsku": "X0EX000001",
                            # 领星商品名称。
                            "product_name": "示例商品01",
                            # 领星商品分类 ID。
                            "category_id": 0,
                            # 领星商品分类名称。
                            "category_name": "",
                            # 领星商品品牌 ID。
                            "brand_id": 8001,
                            # 领星商品品牌名称。
                            "brand_name": "示例品牌01",
                            # 商品图片链接。 [原字段 'product_image']
                            "image_url": "https://images.example.invalid/fba/001.jpg",
                            # 商品的履约方式，例如 FBA 或 FBM。 [原字段 'fulfillment_channel_name']
                            "fulfillment_channel": "FBA",
                            # 库存共享类型：0 不共享、1 北美共享、2 欧洲共享。 [原字段 'share_type']
                            "stock_share_type": 0,
                            # 欧洲共享场景下各店铺用于本地履约的可售库存条目列表，不是领星本地仓库存。 [原字段 'afn_fulfillable_quantity_multi']
                            "afn_fulfillable_locals": [],
                            # FBA 可售库存件数。 [原字段 'afn_fulfillable_quantity']
                            "afn_fulfillable_qty": 0,
                            # FBA 在库不可售件数。 [原字段 'afn_unsellable_quantity']
                            "afn_unsellable_qty": 0,
                            # FBA 调仓中的预留库存件数。 [原字段 'reserved_fc_processing']
                            "afn_reserved_fc_processing_qty": 0,
                            # FBA 待调仓的预留库存件数。 [原字段 'reserved_fc_transfers']
                            "afn_reserved_fc_transfers_qty": 0,
                            # FBA 待发货的预留库存件数。 [原字段 'reserved_customerorders']
                            "afn_reserved_customer_order_qty": 1,
                            # 领星返回的 FBA 预留库存总件数。 [原字段 'afn_reserved_quantity']
                            "afn_reserved_qty": 1,
                            # FBA 总可用件数，不等同于 FBA 当前可售件数或 ERP 页面的总库存。 [原字段 'total_fulfillable_quantity']
                            "afn_fulfillable_total_qty": 0,
                            # FBA 计划入库的库存件数。 [原字段 'afn_inbound_working_quantity']
                            "afn_inbound_working_qty": 0,
                            # 亚马逊侧显示已发货在途的 FBA 库存件数。 [原字段 'afn_inbound_shipped_quantity']
                            "afn_inbound_shipped_qty": 0,
                            # 领星 ERP 记录的实际发货在途件数。 [原字段 'afn_erp_real_shipped_quantity']
                            "afn_actual_shipped_qty": 0,
                            # FBA 正在接收的入库件数。 [原字段 'afn_inbound_receiving_quantity']
                            "afn_inbound_receiving_qty": 0,
                            # FBA 调查中的库存件数。 [原字段 'afn_researching_quantity']
                            "afn_researching_qty": 0,
                            # 库龄 0 至 30 天的库存件数。 [原字段 'inv_age_0_to_30_days']
                            "age_0d_to_30d_qty": 0,
                            # 库龄 31 至 60 天的库存件数。 [原字段 'inv_age_31_to_60_days']
                            "age_31d_to_60d_qty": 0,
                            # 库龄 61 至 90 天的库存件数。 [原字段 'inv_age_61_to_90_days']
                            "age_61d_to_90d_qty": 0,
                            # 库龄 91 至 180 天的库存件数。 [原字段 'inv_age_91_to_180_days']
                            "age_91d_to_180d_qty": 0,
                            # 库龄 181 至 270 天的库存件数。 [原字段 'inv_age_181_to_270_days']
                            "age_181d_to_270d_qty": 1,
                            # 库龄 271 至 330 天的库存件数。 [原字段 'inv_age_271_to_330_days']
                            "age_271d_to_330d_qty": 0,
                            # 库龄 331 至 365 天的库存件数。 [原字段 'inv_age_331_to_365_days']
                            "age_331d_to_365d_qty": 0,
                            # 库龄在 365 天以上分段的库存件数。 [原字段 'inv_age_365_plus_days']
                            "age_365d_plus_qty": 0,
                            # 库龄 0 至 90 天的库存件数。 [原字段 'inv_age_0_to_90_days']
                            "age_0d_to_90d_qty": 0,
                            # 库龄 271 至 365 天的库存件数。 [原字段 'inv_age_271_to_365_days']
                            "age_271d_to_365d_qty": 0,
                            # 领星返回的库存售出率。 [原字段 'sell_through']
                            "sell_through_rate": 0.0,
                            # 历史短期供货天数。 [原字段 'short_term_historical_days_of_supply']
                            "historical_st_days_of_supply": 0.0,
                            # 历史长期供货天数。 [原字段 'long_term_historical_days_of_supply']
                            "historical_lt_days_of_supply": 0.0,
                            # 领星返回的历史供货天数汇总。
                            "historical_days_of_supply": 0.0,
                            # 领星返回的库存成本金额。 [原字段 'cost']
                            "inventory_cost": 160.11,
                            # 领星返回的库存货值金额。 [原字段 'stock_cost_total']
                            "inventory_value_amt": 160.11,
                            # 亚马逊库存健康状态。 [原字段 'fba_inventory_level_health_status']
                            "inventory_health_status": "",
                            # 领星返回的亚马逊低库存水平费收费情况。 [原字段 'low_inventory_level_fee_applied']
                            "inventory_low_level_fee_status": "豁免收取",
                            # 亚马逊预计未来 30 天产生的仓储费金额。 [原字段 'estimated_storage_cost_next_month']
                            "estimated_30d_storage_fee": 0.0,
                            # 亚马逊预计的冗余库存件数。 [原字段 'estimated_excess_quantity']
                            "estimated_excess_qty": 0.0,
                            # 亚马逊建议的最低库存件数。 [原字段 'fba_minimum_inventory_level']
                            "recommended_minimum_qty": 0.0,
                            # 亚马逊建议的库存处理操作。
                            "recommended_action": "Send to FBA",
                        },
                        ...
                    ],
                }
        """
        url = route.FBA_INVENTORY
        # 解析并验证参数
        args = {
            "sids": sids,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.FbaInventory.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.FbaInventory.model_validate(data)

    async def FbaInventoryDetails(
        self,
        *,
        search_field: INVENTORY_SEARCH_FIELD | None = None,
        search_value: str | None = None,
        advanced_search: dict[INVENTORY_SEARCH_FIELD, str | list[str]] | None = None,
        sids: int | list[int] | None = None,
        category_ids: int | list[int] | None = None,
        brand_ids: int | list[int] | None = None,
        operator_ids: int | list[int] | None = None,
        attr_value_id: int | None = None,
        fulfillment_channel: Literal["FBA", "FBM"] | None = None,
        status: int | None = None,
        exclude_zero_stock: int | None = None,
        include_deleted: int | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.FbaInventoryDetails:
        """查询店铺的 FBA 库存明细。

        ## Docs
        领星接口文档: 仓库.[查询FBA库存列表 - v2](https://apidoc.lingxing.com/new/api-docs/Warehouse/FBAStock_v2/)

        Args:
            search_field (str | None): 普通搜索字段，可选 msku（亚马逊 SKU）、lsku（领星本地 SKU）、
                fnsku（亚马逊 FNSKU）、product_name（品名）、asin（商品 ASIN）、
                parent_asin（父 ASIN）、spu（领星 SPU 编码）、spu_name（领星 SPU 款名）。
            search_value (str | None): 普通搜索值，与 search_field 一起传入。
            advanced_search (dict[str, str | list[str]] | None): 高级搜索条件，键用上述字段名，
                值可传单个字符串或字符串列表。同一字段匹配任一值，不同字段须同时满足。
                例如 {"lsku": ["LOCAL-001", "LOCAL-002"], "asin": "B0EXAMPLE1"} 查本地 SKU
                为两者之一且同时符合指定 ASIN 的库存；{"spu_name": "示例款名"} 按 SPU 款名查询。
                可与不同字段的普通搜索叠加。同一字段若在两种搜索中使用不同的值，领星可能采用高级条件，
                也可能返回空结果；建议把同一字段的候选值都放在 advanced_search 的同一个键中。
                传 None 不启用。
            sids (int | list[int] | None): 领星店铺 ID，可传一个或一组。匹配的共享仓汇总行
                可以保留所属共享店铺的明细，不只返回传入的店铺明细。传 None 不按店铺筛选。
            category_ids (int | list[int] | None): 产品分类 ID 或 ID 列表。
            brand_ids (int | list[int] | None): 产品品牌 ID 或 ID 列表。
            operator_ids (int | list[int] | None): Listing 负责人 UID 或 UID 列表。
            attr_value_id (int | None): SPU 产品属性值 ID。
            fulfillment_channel (str | None): 配送方式，可传 FBA 或 FBM。
            status (int | None): 在售状态，0 为停售，1 为在售。
            exclude_zero_stock (int | None): 是否隐藏零库存行，0 为不隐藏，1 为隐藏。
            include_deleted (int | None): 是否包含已删除的 Listing，0 为不显示，1 为显示；传 None 时使用接口默认行为。
            offset (int | None): 分页偏移量，省略时领星使用 0。
            length (int | None): 每页请求条数，省略时领星使用 20。可传 20、50、100、200、500、1000、2000 或 5000。

        Returns:
            warehourse.schema.FbaInventoryDetails: 查询到的 FBA 库存明细及分页计数。

        Examples:
            查询一个 MSKU 的库存明细。下方仅展示一条代表记录。

            .. code-block:: python

                result = await client.warehouse.FbaInventoryDetails(
                    offset=0,
                    length=20,
                    search_field="msku",
                    search_value="EXAMPLE-SKU-003",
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
                    "request_id": "00000000-0000-0000-0000-000000000002",
                    # 响应时间
                    "response_time": "2025-01-01 00:00:02",
                    # 本页明细数
                    "response_count": 6,
                    # 匹配条件的总条数
                    "total_count": 6,
                    # 响应明细
                    "data": [
                        {
                            # 仓库名称。 [原字段 'name']
                            "warehouse_name": "示例仓库03",
                            # 领星返回的仓储类型文本。 [原字段 'storage_type_name']
                            "storage_type": "标准",
                            # 领星店铺 ID；共享仓汇总行返回 0。
                            "sid": 0,
                            # 店铺名称标签；多个名称可能用逗号分隔。 [原字段 'seller_group_name']
                            "seller_names_label": "示例店铺02,示例店铺04,示例店铺08,示例店铺03,示例店铺01",
                            # 商品 ASIN。
                            "asin": "B0EX000002",
                            # 领星为此库存明细返回的单个父 ASIN。
                            "parent_asin": "B0EX000002",
                            # 该库存明细关联的父 ASIN 列表，可为空。 [原字段 'parent_asin_arr']
                            "parent_asins": [],
                            # 亚马逊卖家 SKU。 [原字段 'seller_sku']
                            "msku": "EXAMPLE-SKU-003",
                            # 领星本地 SKU。 [原字段 'sku']
                            "lsku": "EXAMPLE-SKU-003",
                            # 亚马逊 FNSKU。
                            "fnsku": "X0EX000002",
                            # 领星商品名称。
                            "product_name": "示例商品02",
                            # 商品分类 ID。 [原字段 'cid']
                            "category_id": 0,
                            # 商品分类名称。 [原字段 'category_text']
                            "category_name": "",
                            # 商品品牌 ID。 [原字段 'bid']
                            "brand_id": 9702,
                            # 商品品牌名称。 [原字段 'product_brand_text']
                            "brand_name": "示例品牌02",
                            # 商品缩略图链接。 [原字段 'small_image_url']
                            "thumbnail_url": "https://images.example.invalid/fba-v2/002.jpg",
                            # 领星返回的 Listing 负责人名称列表。 [原字段 'asin_principal_list']
                            "operator_names": ["示例负责人02"],
                            # 商品配送方式代码，例如 AMAZON_NA。
                            "fulfillment_channel": "AMAZON_EU",
                            # 库存共享类型：0 为非共享，1 为北美共享，2 为欧洲共享。 [原字段 'share_type']
                            "stock_share_type": 2,
                            # FBA 可售库存件数。 [原字段 'afn_fulfillable_quantity']
                            "afn_fulfillable_qty": 339,
                            # FBA 可售库存货值。 [原字段 'afn_fulfillable_quantity_price']
                            "afn_fulfillable_amt": 55273.95,
                            # 欧洲共享库存下各店铺用于本地履约的 FBA 可售库存明细，不是 ERP 本地仓库存；没有明细时为空列表。 [原字段 'fba_storage_quantity_list']
                            "afn_fulfillable_locals": [
                                {
                                    # 领星店铺 ID。
                                    "sid": 9503,
                                    # 店铺名称。 [原字段 'name']
                                    "seller_name": "示例店铺01",
                                    # 该店铺用于本地履约的 FBA 可售库存件数。 [原字段 'quantity_for_local_fulfillment']
                                    "afn_fulfillable_qty": 98,
                                },
                            ],
                            # FBA 待调仓库存件数。 [原字段 'reserved_fc_transfers']
                            "afn_reserved_fc_transfers_qty": 0,
                            # FBA 待调仓库存货值。 [原字段 'reserved_fc_transfers_price']
                            "afn_reserved_fc_transfers_amt": 0.0,
                            # FBA 调仓中库存件数。 [原字段 'reserved_fc_processing']
                            "afn_reserved_fc_processing_qty": 1,
                            # FBA 调仓中库存货值。 [原字段 'reserved_fc_processing_price']
                            "afn_reserved_fc_processing_amt": 163.05,
                            # FBA 待发货库存件数。 [原字段 'reserved_customerorders']
                            "afn_reserved_customer_order_qty": 10,
                            # FBA 待发货库存货值。 [原字段 'reserved_customerorders_price']
                            "afn_reserved_customer_order_amt": 1630.5,
                            # 领星返回的 FBA 预留库存总件数。对账时可参考 stock_available_qty - afn_fulfillable_qty - afn_reserved_fc_transfers_qty - afn_inbound_receiving_qty；该关系受领星可用库存配置影响，以接口返回的预留总量为准。 [原字段 'afn_reserved_quantity']
                            "afn_reserved_qty": 11,
                            # 领星返回的 FBA 预留库存总货值。 [原字段 'afn_reserved_quantity_price']
                            "afn_reserved_amt": 1793.55,
                            # FBA 总可售件数，不是领星按配置计算的可用库存总件数。
                            # afn_fulfillable_total_qty ≈ afn_fulfillable_qty + afn_reserved_fc_transfers_qty + afn_reserved_fc_processing_qty。 实际以领星返回为准。 [原字段 'total_fulfillable_quantity']
                            "afn_fulfillable_total_qty": 340,
                            # FBA 在库不可售库存件数。 [原字段 'afn_unsellable_quantity']
                            "afn_unsellable_qty": 24,
                            # FBA 在库不可售库存货值。 [原字段 'afn_unsellable_quantity_price']
                            "afn_unsellable_amt": 3913.2,
                            # FBA 仓库损坏件数。 [原字段 'warehouse_damaged_quantity']
                            "afn_warehouse_damaged_qty": 0,
                            # FBA 买家损坏件数。 [原字段 'customer_damaged_quantity']
                            "afn_customer_damaged_qty": 11,
                            # FBA 承运商损坏件数。 [原字段 'carrier_damaged_quantity']
                            "afn_carrier_damaged_qty": 0,
                            # FBA 经销商损坏件数。 [原字段 'distributor_damaged_quantity']
                            "afn_distributor_damaged_qty": 0,
                            # FBA 缺陷件数。 [原字段 'defective_quantity']
                            "afn_defective_qty": 0,
                            # FBA 过期件数。 [原字段 'expired_quantity']
                            "afn_expired_qty": 0,
                            # FBA 计划入库库存件数。 [原字段 'afn_inbound_working_quantity']
                            "afn_inbound_working_qty": 0,
                            # FBA 计划入库库存货值。 [原字段 'afn_inbound_working_quantity_price']
                            "afn_inbound_working_amt": 0.0,
                            # FBA 在途库存件数。 [原字段 'afn_inbound_shipped_quantity']
                            "afn_inbound_shipped_qty": 0,
                            # FBA 在途库存货值。 [原字段 'afn_inbound_shipped_quantity_price']
                            "afn_inbound_shipped_amt": 0.0,
                            # FBA 实际在途库存件数。 [原字段 'stock_up_num']
                            "afn_actual_shipped_qty": 0,
                            # FBA 实际在途库存货值。 [原字段 'stock_up_num_price']
                            "afn_actual_shipped_amt": 0.0,
                            # FBA 入库接收中库存件数。 [原字段 'afn_inbound_receiving_quantity']
                            "afn_inbound_receiving_qty": 0,
                            # FBA 入库接收中库存货值。 [原字段 'afn_inbound_receiving_quantity_price']
                            "afn_inbound_receiving_amt": 0.0,
                            # FBA 调查中库存件数。 [原字段 'afn_researching_quantity']
                            "afn_researching_qty": 0,
                            # FBA 调查中库存货值。 [原字段 'afn_researching_quantity_price']
                            "afn_researching_amt": 0.0,
                            # FBM 可售库存件数。 [原字段 'quantity']
                            "mfn_fulfillable_qty": 0,
                            # FBM 可售库存货值。 [原字段 'quantity_price']
                            "mfn_fulfillable_amt": 0.0,
                            # 总库存件数。 [原字段 'total']
                            "stock_total_qty": 350,
                            # 总库存货值。 [原字段 'total_price']
                            "stock_total_amt": 57067.5,
                            # 按领星可用库存配置返回的总件数。 [原字段 'available_total']
                            "stock_available_qty": 350,
                            # 按领星可用库存配置返回的总货值。 [原字段 'available_total_price']
                            "stock_available_amt": 57067.5,
                            # 单位采购成本。 [原字段 'cg_price']
                            "purchase_unit_cost": 163.05,
                            # 单位头程成本。 [原字段 'cg_transport_costs']
                            "first_mile_unit_cost": 0.0,
                            # 库龄 0–30 天的库存件数。 [原字段 'inv_age_0_to_30_days']
                            "age_0d_to_30d_qty": 1,
                            # 库龄 0–30 天的库存货值。 [原字段 'inv_age_0_to_30_price']
                            "age_0d_to_30d_amt": 163.05,
                            # 库龄 31–60 天的库存件数。 [原字段 'inv_age_31_to_60_days']
                            "age_31d_to_60d_qty": 5,
                            # 库龄 31–60 天的库存货值。 [原字段 'inv_age_31_to_60_price']
                            "age_31d_to_60d_amt": 815.25,
                            # 库龄 61–90 天的库存件数。 [原字段 'inv_age_61_to_90_days']
                            "age_61d_to_90d_qty": 2,
                            # 库龄 61–90 天的库存货值。 [原字段 'inv_age_61_to_90_price']
                            "age_61d_to_90d_amt": 326.1,
                            # 库龄 91–180 天的库存件数。 [原字段 'inv_age_91_to_180_days']
                            "age_91d_to_180d_qty": 358,
                            # 库龄 91–180 天的库存货值。 [原字段 'inv_age_91_to_180_price']
                            "age_91d_to_180d_amt": 58371.9,
                            # 库龄 181–270 天的库存件数。 [原字段 'inv_age_181_to_270_days']
                            "age_181d_to_270d_qty": 0,
                            # 库龄 181–270 天的库存货值。 [原字段 'inv_age_181_to_270_price']
                            "age_181d_to_270d_amt": 0.0,
                            # 库龄 271–330 天的库存件数。 [原字段 'inv_age_271_to_330_days']
                            "age_271d_to_330d_qty": 0,
                            # 库龄 271–330 天的库存货值。 [原字段 'inv_age_271_to_330_price']
                            "age_271d_to_330d_amt": 0.0,
                            # 库龄 331–365 天的库存件数。 [原字段 'inv_age_331_to_365_days']
                            "age_331d_to_365d_qty": 0,
                            # 库龄 331–365 天的库存货值。 [原字段 'inv_age_331_to_365_price']
                            "age_331d_to_365d_amt": 0.0,
                            # 库龄 365 天以上的库存件数。 [原字段 'inv_age_365_plus_days']
                            "age_365d_plus_qty": 0,
                            # 库龄 365 天以上的库存货值。 [原字段 'inv_age_365_plus_price']
                            "age_365d_plus_amt": 0.0,
                            # 库龄 0–90 天的库存件数。
                            # age_0d_to_90d_qty = age_0d_to_30d_qty + age_31d_to_60d_qty + age_61d_to_90d_qty。 [原字段 'inv_age_0_to_90_days']
                            "age_0d_to_90d_qty": 8,
                            # 库龄 0–90 天的库存货值。
                            # age_0d_to_90d_amt ≈ age_0d_to_30d_amt + age_31d_to_60d_amt + age_61d_to_90d_amt。 实际以领星返回为准。 [原字段 'inv_age_0_to_90_price']
                            "age_0d_to_90d_amt": 1304.4,
                            # 库龄 271–365 天的库存件数。
                            # age_271d_to_365d_qty ≈ age_271d_to_330d_qty + age_331d_to_365d_qty。 实际以领星返回为准。 [原字段 'inv_age_271_to_365_days']
                            "age_271d_to_365d_qty": 0,
                            # 库龄 271–365 天的库存货值。
                            # age_271d_to_365d_amt ≈ age_271d_to_330d_amt + age_331d_to_365d_amt。 实际以领星返回为准。 [原字段 'inv_age_271_to_365_price']
                            "age_271d_to_365d_amt": 0.0,
                            # 库存售出率。 [原字段 'sell_through']
                            "sell_through_rate": 0.39,
                            # 历史供货天数。
                            "historical_days_of_supply": 157.4,
                            # 领星单独返回的历史供货天数对应值，不作为独立货值使用。 [原字段 'historical_days_of_supply_price']
                            "historical_days_of_supply_amt": 157.4,
                            # 亚马逊预测的库存健康状态。 [原字段 'fba_inventory_level_health_status']
                            "inventory_health_status": "",
                            # 亚马逊低库存水平费收费情况。 [原字段 'low_inventory_level_fee_applied']
                            "inventory_low_level_fee_status": "本周未收",
                            # 未来 30 天预计仓储费。 [原字段 'estimated_storage_cost_next_month']
                            "estimated_30d_storage_fee": 7.17,
                            # 亚马逊预估的冗余商品数量。 [原字段 'estimated_excess_quantity']
                            "estimated_excess_qty": 0.0,
                            # 亚马逊建议的最低库存量。 [原字段 'fba_minimum_inventory_level']
                            "recommended_minimum_qty": 111.0,
                            # 亚马逊建议的操作。
                            "recommended_action": "No Excess Inventory",
                        },
                        ...,
                    ],
                }
        """
        url = route.FBA_INVENTORY_DETAILS
        # 解析并验证参数
        args = {
            "search_field": search_field,
            "search_value": search_value,
            "advanced_search": advanced_search,
            "sids": sids,
            "category_ids": category_ids,
            "brand_ids": brand_ids,
            "attr_value_id": attr_value_id,
            "operator_ids": operator_ids,
            "fulfillment_channel": fulfillment_channel,
            "status": status,
            "exclude_zero_stock": exclude_zero_stock,
            "include_deleted": include_deleted,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.FbaInventoryDetails.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.FbaInventoryDetails.model_validate(data)

    async def AwdInventory(
        self,
        *,
        search_field: INVENTORY_SEARCH_FIELD | None = None,
        search_value: str | None = None,
        warehouse_ids: int | list[int] | None = None,
        category_ids: int | list[int] | None = None,
        brand_ids: int | list[int] | None = None,
        operator_ids: int | list[int] | None = None,
        attr_value_id: int | None = None,
        status: int | None = None,
        exclude_zero_stock: int | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.AwdInventory:
        """查询亚马逊 AWD 仓库的库存明细。

        ## Docs
        领星接口文档: 仓库.[查询AWD库存列表](https://apidoc.lingxing.com/new/api-docs/Warehouse/AwdWarehouseDetail/)

        Args:
            search_field (str | None): 搜索字段。可选 msku（亚马逊卖家 SKU）、lsku（领星本地 SKU）、
                fnsku（亚马逊 FNSKU）、product_name（品名）、asin（商品 ASIN）、
                parent_asin（父 ASIN）、spu（SPU 编码）或 spu_name（SPU 款名）。
                按字段搜索时与 search_value 一起传。不搜索时可省略。
            search_value (str | None): 按 search_field 指定的字段匹配的值，不搜索时可省略。
            warehouse_ids (int | list[int] | None): 领星 AWD 仓库 ID，可传一个或一组；不是店铺 ID。
            category_ids (int | list[int] | None): 商品分类 ID 或 ID 列表。
            brand_ids (int | list[int] | None): 商品品牌 ID 或 ID 列表。
            operator_ids (int | list[int] | None): ASIN 负责人 UID 或 UID 列表。
            attr_value_id (int | None): SPU 商品属性值 ID。
            status (int | None): 单个在售状态，0 为停售，1 为在售。
            exclude_zero_stock (int | None): 是否隐藏零库存行，0 为不隐藏，1 为隐藏；传 None 时使用接口默认行为。
            offset (int | None): 分页偏移量。
            length (int | None): 每页请求条数，领星上限为 200。省略时由领星决定页长。

        Returns:
            warehourse.schema.AwdInventory: AWD 库存明细及分页计数。

        Examples:
            按 AWD 仓库和卖家 SKU 查询库存。

            .. code-block:: python

                result = await client.warehouse.AwdInventory(
                    search_field="msku",
                    search_value="AWD-SKU-001",
                    warehouse_ids=9901,
                    length=20,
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
                    "request_id": "00000000-0000-0000-0000-000000000901",
                    # 响应时间
                    "response_time": "2025-01-01 00:00:01",
                    # 本页条数
                    "response_count": 1,
                    # 匹配条件的总条数
                    "total_count": 1,
                    # AWD 库存明细
                    "data": [
                        {
                            # AWD 仓库名称。 [原字段 'wname']
                            "warehouse_name": "示例 AWD 仓01",
                            # 领星亚马逊站点 ID。
                            "mid": 1,
                            # 站点所在国家名称。 [原字段 'nation']
                            "country": "美国",
                            # 领星店铺 ID。
                            "sid": 9801,
                            # 领星店铺名称。
                            "seller_name": "示例店铺01",
                            # 商品 ASIN。
                            "asin": "B0AW000001",
                            # 商品父 ASIN。
                            "parent_asin": "B0AW000002",
                            # 商品 ASIN 页面链接。
                            "asin_url": "https://catalog.example.invalid/dp/B0AW000001",
                            # 亚马逊卖家 SKU。 [原字段 'seller_sku']
                            "msku": "AWD-SKU-001",
                            # 亚马逊 FNSKU。
                            "fnsku": "X0AW000001",
                            # 领星本地商品 ID。 [原字段 'product_id']
                            "lsku_id": 7901,
                            # 领星本地 SKU，可为空字符串。 [原字段 'sku']
                            "lsku": "AWD-SKU-001",
                            # 领星 SPU 编码。
                            "spu": "",
                            # 领星 SPU 款名。
                            "spu_name": "",
                            # 领星商品名称，可为空字符串。
                            "product_name": "示例商品01",
                            # 商品分类 ID。 [原字段 'cid']
                            "category_id": 0,
                            # 商品分类名称。 [原字段 'category_text']
                            "category_name": "",
                            # 商品一级分类名称。
                            "category_level1": "",
                            # 商品二级分类名称。
                            "category_level2": "",
                            # 商品三级分类名称。
                            "category_level3": "",
                            # 商品分类列表。 [原字段 'category_Arr']
                            "categories": [],
                            # 商品品牌 ID。 [原字段 'bid']
                            "brand_id": 7701,
                            # 商品品牌名称。 [原字段 'product_brand_text']
                            "brand_name": "示例品牌01",
                            # 商品原图链接。 [原字段 'pic_url']
                            "image_url": "https://images.example.invalid/awd/001.jpg",
                            # 商品缩略图链接。 [原字段 'small_image_url']
                            "thumbnail_url": "https://images.example.invalid/awd/001.jpg",
                            # 该库存记录对应的 SPU 商品属性列表，每项包含属性 ID、名称和值。 [原字段 'attribute']
                            "spu_attributes": [],
                            # ASIN 负责人名称列表。 [原字段 'asin_principal_list']
                            "operator_names": ["示例负责人01"],
                            # AWD 仓内可分发库存件数。 [原字段 'available_distributable_quantity']
                            "awd_distributable_qty": 0,
                            # AWD 仓内可分发库存货值。 [原字段 'available_distributable_quantity_price']
                            "awd_distributable_amt": 0.0,
                            # AWD 仓内已预留待发库存件数。 [原字段 'reserved_distributable_quantity']
                            "awd_reserved_distributable_qty": 0,
                            # AWD 仓内已预留待发库存货值。 [原字段 'reserved_distributable_quantity_price']
                            "awd_reserved_distributable_amt": 0.0,
                            # AWD 仓内总件数，含可分发和已预留待发的库存，不含在途。
                            # awd_warehouse_qty ≈ awd_distributable_qty + awd_reserved_distributable_qty。以领星返回为准。 [原字段 'total_onhand_quantity']
                            "awd_warehouse_qty": 0,
                            # AWD 仓内库存总货值，含可分发和已预留待发的库存货值，不含在途。 [原字段 'total_onhand_quantity_price']
                            "awd_warehouse_amt": 0.0,
                            # 发往 AWD 的标发在途库存件数。 [原字段 'awd_quantity_shipped']
                            "awd_inbound_shipped_qty": 0,
                            # 发往 AWD 的标发在途库存货值。 [原字段 'awd_quantity_shipped_price']
                            "awd_inbound_shipped_amt": 0.0,
                            # 发往 AWD 的实际在途库存件数。 [原字段 'awd_actual_quantity_shipped']
                            "awd_actual_shipped_qty": 0,
                            # 发往 AWD 的实际在途库存货值。 [原字段 'awd_actual_quantity_shipped_price']
                            "awd_actual_shipped_amt": 0.0,
                            # 从 AWD 补货到 FBA 的在途库存件数，不含发往其他目的地的货。 [原字段 'awd_to_fba_quantity_shipped']
                            "awd_to_fba_in_transit_qty": 0,
                            # 从 AWD 补货到 FBA 的在途库存货值，不含发往其他目的地的货。 [原字段 'awd_to_fba_quantity_shipped_price']
                            "awd_to_fba_in_transit_amt": 0.0,
                        },
                    ],
                }
        """
        urls = route.AWD_INVENTORY
        # 解析并验证参数
        args = {
            "search_field": search_field,
            "search_value": search_value,
            "warehouse_ids": warehouse_ids,
            "category_ids": category_ids,
            "brand_ids": brand_ids,
            "operator_ids": operator_ids,
            "attr_value_id": attr_value_id,
            "status": status,
            "exclude_zero_stock": exclude_zero_stock,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.AwdInventory.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, urls, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", urls, body=p.model_dump_params())
        return schema.AwdInventory.model_validate(data)

    async def SellerInventory(
        self,
        *,
        warehouse_ids: int | list[int] | None = None,
        lsku: str | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.SellerInventory:
        """查询领星本地仓和海外仓的库存明细。

        ## Docs
        领星接口文档: 仓库.[查询仓库库存明细](https://apidoc.lingxing.com/new/api-docs/Warehouse/InventoryDetails/)

        Args:
            warehouse_ids (int | list[int] | None): 领星仓库 ID，可传一个或非空列表。传 None 不按仓库筛选。
            lsku (str | None): 单个领星本地 SKU，由领星做模糊搜索。传 None 不按 SKU 筛选，不接受空字符串或纯空白。
            offset (int | None): 分页偏移量，省略时领星使用 0。
            length (int | None): 每页请求条数，省略时领星使用 20，领星上限为 800。

        Returns:
            warehourse.schema.SellerInventory: 本地仓和海外仓的库存明细及分页计数。

        Examples:
            查询指定海外仓的第一页。输出只展示一条库存记录及各列表的一项，
            记录数仍是该次实际返回值。

            .. code-block:: python

                result = await client.warehouse.SellerInventory(warehouse_ids=880002, length=50)
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码。
                    "code": 0,
                    # 提示信息。
                    "message": "success",
                    # 错误信息。
                    "errors": [],
                    # 请求 ID。
                    "request_id": "00000000-0000-0000-0000-000000803002",
                    # 响应时间。
                    "response_time": "2025-01-01 00:00:02",
                    # 实际返回的记录数。
                    "response_count": 8,
                    # 符合条件的总记录数。
                    "total_count": 8,
                    # 本页库存明细。
                    "data": [
                        {
                            # 领星仓库 ID。 [原字段 'wid']
                            "warehouse_id": 880002,
                            # 该库存记录对应的领星店铺 ID。 [原字段 'seller_id']
                            "sid": 890005,
                            # 领星本地商品 ID。 [原字段 'product_id']
                            "lsku_id": 870012,
                            # 领星本地商品 SKU。 [原字段 'sku']
                            "lsku": "DEMO-LX-SKU-0012",
                            # 亚马逊 FNSKU，不是领星本地商品 SKU。
                            "fnsku": "X0SI000012",
                            # 当前可用库存件数。 [原字段 'product_valid_num']
                            "fulfillable_qty": 0,
                            # 可用库存口径下的锁定件数。 [原字段 'good_lock_num']
                            "fulfillable_reserved_qty": 0,
                            # 次品库存件数，不包括其他暂不可售库存。 [原字段 'product_bad_num']
                            "unsellable_qty": 0,
                            # 次品库存口径下的锁定件数。 [原字段 'bad_lock_num']
                            "unsellable_reserved_qty": 0,
                            # 待质检库存件数；开启上架管理后，也包含待上架库存。 [原字段 'product_qc_num']
                            "pending_qc_qty": 0,
                            # 领星返回的库存锁定件数，不限定为加工预留。 [原字段 'product_lock_num']
                            "locked_qty": 0,
                            # 该记录的实际在库总件数，不含待到货或调拨在途；计算口径：total_qty = fulfillable_qty + unsellable_qty + pending_qc_qty + locked_qty。 [原字段 'product_total']
                            "total_qty": 0,
                            # 领星返回的外箱可用库存数量。 [原字段 'available_inventory_box_qty']
                            "box_fulfillable_qty": 0.0,
                            # 领星返回的期望可用件数，不是当前实际可用量。 [原字段 'expect_valid_num']
                            "expected_fulfillable_qty": 0,
                            # 发往 FBA 的发货单中尚待分配库存的商品件数，不是待发货或在途数量。 [原字段 'storage_distribute_num']
                            "fba_pending_allocation_qty": 0,
                            # 当前待到货的商品件数。 [原字段 'quantity_receive']
                            "pending_arrival_qty": 0,
                            # 领星返回的期望待到货件数，与当前待到货量分列。 [原字段 'expect_pending_num']
                            "expected_pending_arrival_qty": 0,
                            # 当前调拨在途的商品件数。 [原字段 'product_onway']
                            "transfer_in_transit_qty": 0,
                            # 调拨在途的头程成本，不是单位头程成本。 [原字段 'transit_head_cost']
                            "transit_first_leg_fee": 0.0,
                            # 商品的单位采购成本。 [原字段 'purchase_price']
                            "purchase_unit_cost": 0.0,
                            # 计入库存成本的每件商品费用，与采购单价和单位头程分列。 [原字段 'price']
                            "inventory_unit_fee": 0.0,
                            # 商品的单位头程成本。 [原字段 'head_stock_price']
                            "first_mile_unit_cost": 0.0,
                            # 该记录的单位库存成本；可能的成本拆分：stock_unit_cost ≈ purchase_unit_cost + inventory_unit_fee + first_mile_unit_cost，以接口返回金额为准。 [原字段 'stock_cost']
                            "stock_unit_cost": 0.0,
                            # 该库存记录的库存总成本金额；可按件数和单位成本估算：stock_total_cost ≈ total_qty × stock_unit_cost，以接口返回金额为准。 [原字段 'stock_cost_total']
                            "stock_total_cost": 0.0,
                            # 领星返回的平均库龄，单位为天。 [原字段 'average_age']
                            "age_avg_days": 0,
                            # 按库龄区间列出的库存件数。 [原字段 'stock_age_list']
                            "age_buckets": [
                                {
                                    # 库存的库龄区间，以文本表示。 [原字段 'name']
                                    "age_range": "0-15天库龄",
                                    # 落在该库龄区间内的库存件数。 [原字段 'qty']
                                    "age_range_qty": 0,
                                },
                            ],
                            # 第三方海外仓的库存汇总及对比明细，不作为额外库存计入 ERP 在库总量。 [原字段 'third_inventory']
                            "third_party_inventory": {
                                # 第三方海外仓的商品可用库存数量。 [原字段 'qty_sellable']
                                "fulfillable_qty": 0,
                                # 第三方海外仓的商品待上架库存数量。 [原字段 'qty_pending']
                                "pending_qty": 0,
                                # 第三方海外仓的商品锁定库存数量。 [原字段 'qty_reserved']
                                "reserved_qty": 200,
                                # 第三方海外仓的商品备货在途库存数量。 [原字段 'qty_onway']
                                "in_transit_qty": 0,
                                # 第三方海外仓外箱口径下的可用库存数量。 [原字段 'box_qty_sellable']
                                "box_fulfillable_qty": 0,
                                # 第三方海外仓外箱口径下的待上架库存数量。 [原字段 'box_qty_pending']
                                "box_pending_qty": 0,
                                # 第三方海外仓外箱口径下的锁定库存数量。 [原字段 'box_qty_reserved']
                                "box_reserved_qty": 0,
                                # 第三方海外仓外箱口径下的备货在途库存数量。 [原字段 'box_qty_onway']
                                "box_in_transit_qty": 0,
                                # 按库存类别列出领星与第三方海外仓的账面对比，没有对比明细时为空列表。 [原字段 'third_inventory_data']
                                "inventory_comparisons": [
                                    {
                                        # 对比的库存类别文本，例如可用量、调拨在途或锁定量。 [原字段 'name']
                                        "comparison_type": "可用量",
                                        # 领星系统中该库存类别的账面数量，不指本地仓库存。 [原字段 'local']
                                        "erp_qty": 0,
                                        # 第三方海外仓在该库存类别的账面数量，以领星返回为准。 [原字段 'third']
                                        "third_party_qty": 0,
                                        # 该库存类别下 ERP 账面量与第三方仓账面量的有符号差异：diff_qty = erp_qty - third_party_qty。 [原字段 'diff']
                                        "diff_qty": 0,
                                        # 是否同步箱库存，不表示某一次同步已完成。 [原字段 'support_box']
                                        "is_box_sync_enabled": False,
                                        # 该类别下第三方仓箱库存部分的换算量，不是实际箱数。 [原字段 'box_third']
                                        "boxed_equivalent_qty": 0,
                                        # 该类别下第三方仓非箱库存部分的换算量。 [原字段 'product_third']
                                        "nonbox_equivalent_qty": 0,
                                        # 参与该类别对比的第三方 SKU 明细对象列表，每项含配对和库存数量信息；无明细时为空列表。 [原字段 'children']
                                        "compared_skus": [
                                            {
                                                # 第三方海外仓系统中的 SKU。 [原字段 'third_sku']
                                                "third_party_sku": "DEMO-THIRD-SKU-0001",
                                                # 第三方海外仓系统中的商品名称。 [原字段 'third_name']
                                                "third_party_product_name": "示例三方商品0001",
                                                # 该第三方 SKU 的配对换算倍数。 [原字段 'match_num']
                                                "pairing_multiplier": 1,
                                                # 该第三方 SKU 在当前库存类别的上报数量，尚未按配对关系换算。 [原字段 'third_value']
                                                "reported_qty": 0,
                                                # 该第三方 SKU 在当前库存类别按配对关系换算后的数量；按配对关系换算：converted_qty = reported_qty × pairing_multiplier；若按箱库存和非箱库存拆分，可能有 converted_qty ≈ boxed_equivalent_qty + nonbox_equivalent_qty，以接口返回数量为准。 [原字段 'third_total_value']
                                                "converted_qty": 0,
                                                # 该第三方 SKU 箱库存部分的换算量，不是实际箱数。 [原字段 'box_third']
                                                "boxed_equivalent_qty": 0,
                                                # 该第三方 SKU 非箱库存部分的换算量。 [原字段 'product_third']
                                                "nonbox_equivalent_qty": 0,
                                            },
                                        ],
                                    },
                                ],
                            },
                        },
                        ...,
                    ],
                }
        """
        url = route.SELLER_INVENTORY
        # 解析并验证参数
        args = {
            "warehouse_ids": warehouse_ids,
            "lsku": lsku,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.SellerInventory.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.SellerInventory.model_validate(data)

    async def SellerInventoryBins(
        self,
        *,
        warehouse_ids: int | list[int] | None = None,
        bin_types: int | list[int] | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.SellerInventoryBins:
        """查询领星本地仓和海外仓的仓位库存明细。

        ## Docs
        领星接口文档: 仓库.[查询仓位库存明细](https://apidoc.lingxing.com/new/api-docs/Warehouse/inventoryBinDetails/)

        Args:
            warehouse_ids (int | list[int] | None): 领星仓库 ID，可传一个或非空列表。传 None 不按仓库筛选。
            bin_types (int | list[int] | None): 仓位类型，可传一个或非空列表。1 待检暂存、2 可用暂存、3 次品暂存、4 拣货暂存、5 可用、6 次品。传 None 不按类型筛选。
            offset (int | None): 分页偏移量，省略时领星使用 0。
            length (int | None): 每页请求条数，省略时领星使用 20，领星文档上限为 500。

        Returns:
            warehourse.schema.SellerInventoryBins: 各仓位的商品库存明细及分页计数。

        Examples:
            查询指定仓库的仓位库存。输出只展示第一条，分页计数仍是实际返回值。

            .. code-block:: python

                result = await client.warehouse.SellerInventoryBins(warehouse_ids=881001, length=30)
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码。
                    "code": 0,
                    # 提示信息。
                    "message": "success",
                    # 错误信息。
                    "errors": [],
                    # 请求 ID。
                    "request_id": "00000000-0000-0000-0000-000000804001",
                    # 响应时间。
                    "response_time": "2025-01-02 00:00:01",
                    # 该次实际返回的记录数。
                    "response_count": 20,
                    # 符合条件的总记录数。
                    "total_count": 20,
                    # 本页仓位库存明细。
                    "data": [
                        {
                            # 该仓位所属的领星仓库 ID。 [原字段 'wid']
                            "warehouse_id": 881001,
                            # 该仓位所属的领星仓库名称。 [原字段 'wh_name']
                            "warehouse_name": "示例仓库0001",
                            # 领星仓位 ID。 [原字段 'whb_id']
                            "bin_id": 882001,
                            # 仓位名称。 [原字段 'whb_name']
                            "bin_name": "示例仓位0001",
                            # 领星返回的仓位类型代码。 [原字段 'whb_type']
                            "bin_type": 2,
                            # 领星返回的仓位类型名称，不是仓位名称。 [原字段 'whb_type_name']
                            "bin_type_desc": "可用暂存",
                            # 该库存记录对应的领星店铺 ID。 [原字段 'store_id']
                            "sid": 883001,
                            # 领星本地商品 ID。 [原字段 'product_id']
                            "lsku_id": 884001,
                            # 领星本地商品 SKU。 [原字段 'sku']
                            "lsku": "DEMO-LX-SKU-0001",
                            # 领星本地商品名称。
                            "product_name": "示例商品0001",
                            # 亚马逊卖家 SKU。
                            "msku": "",
                            # 亚马逊 FNSKU，不是领星本地商品 SKU。
                            "fnsku": "X0BI000001",
                            # 该商品在此仓位内未锁定的库存件数，不等于可履约件数。 [原字段 'validNum']
                            "unlocked_qty": 100,
                            # 该商品在此仓位内已锁定的库存件数。 [原字段 'lockNum']
                            "locked_qty": 0,
                            # 领星返回的该商品在此仓位的总件数。 [原字段 'total']
                            "total_qty": 100,
                            # 第三方海外仓的库存和对比明细。 [原字段 'third_inventory']
                            "third_party_inventory": {
                                # 第三方海外仓的商品可用库存数量。 [原字段 'qty_sellable']
                                "fulfillable_qty": 0,
                                # 第三方海外仓的商品待上架库存数量。 [原字段 'qty_pending']
                                "pending_qty": 0,
                                # 第三方海外仓的商品锁定库存数量。 [原字段 'qty_reserved']
                                "reserved_qty": 0,
                                # 第三方海外仓的商品备货在途库存数量。 [原字段 'qty_onway']
                                "in_transit_qty": 0,
                                # 第三方海外仓外箱口径下的可用库存数量。 [原字段 'box_qty_sellable']
                                "box_fulfillable_qty": 0,
                                # 第三方海外仓外箱口径下的待上架库存数量。 [原字段 'box_qty_pending']
                                "box_pending_qty": 0,
                                # 第三方海外仓外箱口径下的锁定库存数量。 [原字段 'box_qty_reserved']
                                "box_reserved_qty": 0,
                                # 第三方海外仓外箱口径下的备货在途库存数量。 [原字段 'box_qty_onway']
                                "box_in_transit_qty": 0,
                                # 按库存类别列出领星与第三方海外仓的账面对比，没有对比明细时为空列表。 [原字段 'third_inventory_data']
                                "inventory_comparisons": [],
                            },
                        },
                        ...,
                    ],
                }
        """
        url = route.SELLER_INVENTORY_BINS
        # 解析并验证参数
        args = {
            "warehouse_ids": warehouse_ids,
            "bin_types": bin_types,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.SellerInventoryBins.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.SellerInventoryBins.model_validate(data)

    async def SellerInventoryBatches(
        self,
        *,
        warehouse_ids: int | list[int] | None = None,
        search_field: SELLER_INVENTORY_SEARCH_FIELD | None = None,
        search_value: str | None = None,
        transaction_types: int | list[int] | None = None,
        exclude_zero_stock: int | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.SellerInventoryBatches:
        """查询卖家仓库的入库批次和当前结存。

        ## Docs
        领星接口文档: 仓库.[查询批次明细](https://apidoc.lingxing.com/new/api-docs/Warehouse/GetBatchDetailList/)

        Args:
            warehouse_ids (int | list[int] | None): 按领星仓库 ID 筛选，可传单个 ID 或非空列表；
                多个仓库取并集。
            search_field (str | None): 搜索字段，可选 msku（亚马逊卖家 SKU）、lsku（领星本地 SKU）、
                fnsku（FNSKU）、product_name（商品名称）、transaction_number（单据号）、batch_number（批次号）、
                source_batch_number（源头批次号）、purchase_plan_number（采购计划单号）、
                purchase_number（采购单号）、receiving_number（收货单号）。
            search_value (str | None): 与 search_field 对应的搜索值。两项一起传才筛选；
                首尾空白不影响搜索，不接受空字符串或纯空白。
            transaction_types (int | list[int] | None): 按入库主类型筛选，可传单个编号或非空列表；多个类型取并集。
                16 换标入库、17 加工入库、18 拆分入库、19 其他入库、22 采购入库、23 委外入库、
                24 调拨入库、25 盘盈入库、26 退货入库、27 移除入库、45 赠品入库。
            exclude_zero_stock (int | None): 是否排除零库存批次，0 保留、1 排除；省略时按领星默认筛选。
            offset (int | None): 分页偏移量，默认 0。翻页时保持页长不变，每页将 offset 增加 length。
            length (int | None): 每页请求条数，默认 20，领星文档上限为 400。

        Returns:
            warehourse.schema.SellerInventoryBatches: 本页的批次及其结存明细。

        Examples:
            按采购单号查询批次。输出只展示一条明细和每个列表的一项，记录数保持实际值。

            .. code-block:: python

                result = await client.warehouse.SellerInventoryBatches(
                    search_field="purchase_number", search_value="PO25010100001", length=15, exclude_zero_stock=0,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码。
                    "code": 0,
                    # 返回消息。
                    "message": "success",
                    # 错误信息。
                    "errors": [],
                    # 请求 ID。
                    "request_id": "00000000-0000-0000-0000-000000805001",
                    # 响应时间。
                    "response_time": "2025-01-03 00:00:01",
                    # 该次实际返回的记录数。
                    "response_count": 2,
                    # 符合查询条件的总记录数。
                    "total_count": 2,
                    # 本页的批次和结存明细。
                    "data": [
                        {
                            # 该库存批次的编号。 [原字段 'batch_no']
                            "batch_number": "1000000000000001-1",
                            # 生成该批次的上游批次编号列表，没有上游批次时为空列表。 [原字段 'source_batch_no']
                            "source_batch_numbers": [],
                            # 生成该批次的入库单据编号。 [原字段 'order_sn']
                            "transaction_number": "IB25010100001",
                            # 生成该批次的入库子类型代码。 [原字段 'type']
                            "transaction_type": 2202,
                            # 生成该批次的入库子类型名称。 [原字段 'type_name']
                            "transaction_type_desc": "采购入库",
                            # 该批次所属的领星仓库 ID。 [原字段 'wid']
                            "warehouse_id": 885001,
                            # 该批次所属的领星仓库名称。 [原字段 'wh_name']
                            "warehouse_name": "示例仓库00001",
                            # 该批次对应的领星店铺 ID。 [原字段 'store_id']
                            "sid": 886001,
                            # 该批次对应的店铺名称。 [原字段 'store_name']
                            "seller_name": "示例店铺00001",
                            # 领星本地商品 ID。 [原字段 'product_id']
                            "lsku_id": 887001,
                            # 领星本地商品 SKU。 [原字段 'sku']
                            "lsku": "DEMO-LX-SKU-00001",
                            # 领星本地商品名称。
                            "product_name": "示例商品00001",
                            # 亚马逊卖家 SKU。
                            "msku": "DEMO-MSKU-00001",
                            # 亚马逊 FNSKU。
                            "fnsku": "X0BA000001",
                            # 该批次的可用库存件数。 [原字段 'good_num']
                            "fulfillable_qty": 300,
                            # 该批次的次品库存件数。 [原字段 'bad_num']
                            "unsellable_qty": 0,
                            # 该批次的待检库存件数。 [原字段 'qc_num']
                            "pending_qc_qty": 0,
                            # 该批次的在库结存件数：ending_balance_qty = fulfillable_qty + unsellable_qty + pending_qc_qty。 [原字段 'balance_num']
                            "ending_balance_qty": 300,
                            # 该批次可用库存中已锁定的件数。 [原字段 'storage_used_lock_num']
                            "fulfillable_locked_qty": 0,
                            # 该批次次品库存中已锁定的件数。 [原字段 'storage_defective_lock_num']
                            "unsellable_locked_qty": 0,
                            # 该批次的可用在途库存件数。 [原字段 'good_transit_num']
                            "fulfillable_in_transit_qty": 0,
                            # 该批次的次品在途库存件数。 [原字段 'bad_transit_num']
                            "unsellable_in_transit_qty": 0,
                            # 该批次的在途结存件数：in_transit_balance_qty = fulfillable_in_transit_qty + unsellable_in_transit_qty。 [原字段 'transit_balance_num']
                            "in_transit_balance_qty": 0,
                            # 该批次当前结存总件数，不是最初入库量：total_qty = ending_balance_qty + in_transit_balance_qty。 [原字段 'total']
                            "total_qty": 300,
                            # 该批次的库龄天数，无库龄时为 0。 [原字段 'inventory_age']
                            "age_days": 746,
                            # 该批次商品的单位采购成本。 [原字段 'purchase_price']
                            "purchase_unit_cost": 26.52,
                            # 该批次商品的单位头程成本。 [原字段 'head_stock_price']
                            "first_mile_unit_cost": 0.0,
                            # 该批次商品的单位库存成本。 [原字段 'stock_price']
                            "stock_unit_cost": 26.52,
                            # 该批次的货值，不含单列的费用和头程费用。 [原字段 'amount']
                            "value_amt": 7956.0,
                            # 该批次单列的费用总额，不是单位费用。 [原字段 'fee']
                            "transaction_fee": 0.0,
                            # 该批次单列的头程费用总额。 [原字段 'head_stock_cost']
                            "first_leg_fee": 0.0,
                            # 该批次的库存总成本金额；单位库存成本有可用值时，可按 stock_cost ≈ stock_unit_cost × total_qty 估算，以实际返回金额为准。
                            "stock_cost": 7956.0,
                            # 关联的采购计划单号列表。 [原字段 'plan_sn']
                            "purchase_plan_numbers": ["PP25010100001"],
                            # 关联的采购单号列表。 [原字段 'purchase_order_sns']
                            "purchase_numbers": ["PO25010100001"],
                            # 关联的收货单号列表。 [原字段 'delivery_order_sns']
                            "receiving_numbers": ["CR25010100001"],
                            # 关联的领星供应商 ID 列表。
                            "supplier_ids": [888001],
                            # 关联的领星供应商名称列表。
                            "supplier_names": ["示例供应商00001"],
                            # 该批次的生成时间。
                            "batch_time": "2024-11-12 14:06",
                            # 该批次的入库时间。 [原字段 'purchase_in_time']
                            "stock_in_time": "2024-11-12 14:06",
                            # 该批次最近一次被操作的时间。
                            "update_time": "2024-11-12 14:06",
                        },
                        ...,
                    ],
                }
        """
        url = route.SELLER_INVENTORY_BATCHES
        # 解析并验证参数
        args = {
            "search_field": search_field,
            "search_value": search_value,
            "warehouse_ids": warehouse_ids,
            "transaction_types": transaction_types,
            "exclude_zero_stock": exclude_zero_stock,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.SellerInventoryBatches.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.SellerInventoryBatches.model_validate(data)

    async def SellerInventoryRecords(
        self,
        *,
        warehouse_ids: int | list[int] | None = None,
        search_field: SELLER_INVENTORY_SEARCH_FIELD | None = None,
        search_value: str | None = None,
        transaction_types: int | list[int] | None = None,
        date_type: param.SELLER_INVENTORY_DATE_TYPE | None = None,
        start_date: str | datetime.date | datetime.datetime | None = None,
        end_date: str | datetime.date | datetime.datetime | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.SellerInventoryRecords:
        """查询仓库批次的出入库流水，查看每笔增减及结存。

        ## Docs
        领星接口文档: 仓库.[查询批次流水](https://apidoc.lingxing.com/new/api-docs/Warehouse/GetBatchStatementList/)

        Args:
            warehouse_ids (int | list[int] | None): 按领星仓库 ID 筛选，可传单个 ID 或非空列表；
                多个仓库取并集。
            search_field (str | None): 搜索字段，可选 msku（亚马逊卖家 SKU）、lsku（领星本地 SKU）、
                fnsku（FNSKU）、product_name（商品名称）、transaction_number（单据号）、batch_number（批次号）、
                source_batch_number（源头批次号）、purchase_plan_number（采购计划单号）、
                purchase_number（采购单号）、receiving_number（收货单号）。
            search_value (str | None): 与 search_field 一起传入才筛选；首尾空白不影响搜索，
                不接受空字符串或纯空白。
            transaction_types (int | list[int] | None): 流水主类型，不是响应中的 transaction_subtype；可传单个编号或非空列表，
                多个类型取并集。16 换标入库、17 加工入库、18 拆分入库、19 其他入库、22 采购入库、
                23 委外入库、24 调拨入库、25 盘盈入库、26 退货入库、27 移除入库、28 采购质检、
                29 委外质检、32 委外出库、33 盘亏出库、34 换标出库、35 加工出库、36 拆分出库、
                37 FBA 出库、38 FBM 出库、39 退货出库、41 调拨出库、42 其他出库、45 赠品入库、
                46 赠品质检入库、47 VC-PO 出库、48 VC-DF 出库、49 Temu 出库、65 WFS 出库、
                71 采购上架、72 委外上架、73 赠品上架、201 期初成本调整、202 尾差成本调整。
            date_type (str | None): 日期筛选依据。transaction_time 按流水操作时间筛选，
                update_time 按流水更新时间筛选，可用于找出后来更新的历史流水。
                建议与 start_date 和 end_date 一起传；不传时 SDK 不指定时间字段。
            start_date (str | date | datetime | None): 筛选起始日期，发送格式为 YYYY-MM-DD。
            end_date (str | date | datetime | None): 筛选结束日期，发送格式为 YYYY-MM-DD；
                查询某一天时，开始和结束填同一天。
            offset (int | None): 分页偏移量，默认 0。翻页时保持页长不变，每页将 offset 增加 length。
            length (int | None): 每页请求条数，默认 20，领星文档上限为 400。

        Returns:
            warehourse.schema.SellerInventoryRecords: 本页的批次流水。每条含操作时间 transaction_time、
                更新时间 update_time，以及操作人 operator_id 和 operator_name。可用和待检字段表示本笔增减，
                在库结存是流水记录对应的结存量。

        Examples:
            按采购单号查询批次流水。输出只展示首条流水和各列表的首项，记录数保持本页的实际值。

            .. code-block:: python

                result = await client.warehouse.SellerInventoryRecords(
                    search_field="purchase_number", search_value="PO800000004", length=15,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码。
                    "code": 0,
                    # 响应消息。
                    "message": "success",
                    # 错误详情。
                    "errors": [],
                    # 请求链路 ID。
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间。
                    "response_time": "2001-05-07 05:14:42",
                    # 本页实际记录数。
                    "response_count": 4,
                    # 符合条件的总记录数。
                    "total_count": 4,
                    # 批次流水。
                    "data": [
                        {
                            # 批次流水编号。
                            "batch_record_number": "8000000001-1",
                            # 库存批次编号。
                            "batch_number": "8000000001-1",
                            # 本批次对应的源头批次编号列表。
                            "source_batch_numbers": [],
                            # 该笔出入库的单据号。
                            "transaction_number": "QC800000001",
                            # 该笔出入库对应的源头单据号列表。
                            "source_transaction_numbers": [],
                            # 该笔批次流水的子类型编号，不是入参筛选的流水主类型。
                            "transaction_subtype": 2801,
                            # 该笔批次流水的子类型名称。
                            "transaction_subtype_desc": "采购质检",
                            # 领星仓库 ID。
                            "warehouse_id": 8101,
                            # 仓库名称。
                            "warehouse_name": "示例仓库01",
                            # 领星店铺 ID。
                            "sid": 8301,
                            # 店铺名称。
                            "seller_name": "示例店铺01",
                            # 领星本地商品 ID。
                            "lsku_id": 820001,
                            # 领星本地商品 SKU。
                            "lsku": "SDK-DEMO-RECORD-SKU-01",
                            # 领星商品名称。
                            "product_name": "示例商品01",
                            # 亚马逊卖家 SKU。
                            "msku": "SDK-DEMO-RECORD-SKU-01",
                            # 亚马逊 FNSKU。
                            "fnsku": "X000DEMO01",
                            # 该笔批次流水的操作时间，对应 date_type="transaction_time" 的筛选口径。
                            "transaction_time": "2024-11-12 14:06",
                            # 该笔批次流水的更新时间，对应 date_type="update_time" 的筛选口径。
                            "update_time": "2025-03-01 04:19",
                            # 该笔批次流水的操作人 ID。
                            "operator_id": 850001,
                            # 该笔批次流水的操作人名称。
                            "operator_name": "示例操作人01",
                            # 该笔批次流水的可用库存增减量（件），不是可售结存。
                            "fulfillable_qty_chg": 300,
                            # 该笔批次流水的次品库存增减量（件）。
                            "unsellable_qty_chg": 0,
                            # 该笔批次流水的待质检库存增减量（件），不是待质检结存。
                            "pending_qc_qty_chg": -300,
                            # 本笔操作后的批次在库结存（件）。
                            "ending_balance_qty": 300,
                            # 领星返回的批次流水可用在途数量（件）。
                            "fulfillable_in_transit_qty": 0,
                            # 领星返回的批次流水次品在途数量（件）。
                            "unsellable_in_transit_qty": 0,
                            # 该笔批次流水的在途结存量（件）。
                            "in_transit_balance_qty": 0,
                            # 该笔批次流水的货值金额。
                            "value_amt": 7956.0,
                            # 该笔批次流水的出入库费用。
                            "transaction_fee": 0.0,
                            # 该笔批次流水的头程费用。
                            "first_leg_fee": 0.0,
                            # 该条批次流水记录的库存成本金额。
                            "stock_cost": 7956.0,
                            # 关联的采购计划单号列表。
                            "purchase_plan_numbers": ["PP800000002"],
                            # 关联的采购单号列表。
                            "purchase_numbers": ["PO800000004"],
                            # 关联的收货单号列表。
                            "receiving_numbers": ["CR800000005"],
                            # 关联的供应商 ID 列表。
                            "supplier_ids": [8401],
                            # 关联的供应商名称列表。
                            "supplier_names": ["示例供应商01"],
                        },
                        ...
                    ],
                }
        """
        url = route.SELLER_INVENTORY_RECORDS
        # 解析并验证参数
        args = {
            "warehouse_ids": warehouse_ids,
            "search_field": search_field,
            "search_value": search_value,
            "transaction_types": transaction_types,
            "date_type": date_type,
            "start_date": start_date,
            "end_date": end_date,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.SellerInventoryRecords.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.SellerInventoryRecords.model_validate(data)

    async def SellerInventoryOperations(
        self,
        *,
        warehouse_ids: int | list[int] | None = None,
        transaction_types: int | list[int] | None = None,
        transaction_subtypes: int | list[int] | None = None,
        start_date: str | datetime.date | datetime.datetime | None = None,
        end_date: str | datetime.date | datetime.datetime | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.SellerInventoryOperations:
        """查询仓库库存的操作流水，查看每笔库存变动和操作后的结存。

        ## Docs
        领星接口文档: 仓库.[查询库存流水（新）](https://apidoc.lingxing.com/new/api-docs/Warehouse/WarehouseStatementNew/)

        Args:
            warehouse_ids (int | list[int] | None): 按仓库 ID 筛选，可传一个 ID 或非空列表；
                多个仓库取并集，未知仓库 ID 可能被领星拒绝。
            transaction_types (int | list[int] | None): 按流水主类型筛选，可传一个编号或非空列表。
                多个编号取并集，与仓库或子类型同传取交集。领星文档列出的主类型：

                - `19`: 其他入库
                - `22`: 采购入库
                - `24`: 调拨入库
                - `23`: 委外入库
                - `25`: 盘盈入库
                - `15`: FBM退货；领星文档列出此编号，但请求可能被领星拒绝。
                - `16`: 换标入库
                - `17`: 加工入库
                - `18`: 拆分入库
                - `26`: 退货入库
                - `27`: 移除入库
                - `28`: 采购质检
                - `29`: 委外质检
                - `71`: 采购上架
                - `72`: 委外上架
                - `42`: 其他出库
                - `41`: 调拨出库
                - `32`: 委外出库
                - `33`: 盘亏出库
                - `34`: 换标出库
                - `35`: 加工出库
                - `36`: 拆分出库
                - `37`: FBA出库
                - `38`: FBM出库
                - `39`: 退货出库
                - `65`: WFS出库
                - `100`: 锁定流水
                - `51`: 销毁出库
                - `47`: VC-PO出库
                - `48`: VC-DF出库
                - `49`: Temu出库

            transaction_subtypes (int | list[int] | None): 按流水子类型筛选，可传一个编号或非空列表。
                多个编号取并集，与主类型同传时须同时满足；组合不匹配时没有结果。领星文档列出的子类型：

                - `1901`: 其他入库 手工其他入库
                - `1902`: 其他入库 用户初始化
                - `1903`: 其他入库 系统初始化
                - `2201`: 采购入库 手工采购入库
                - `2202`: 采购入库 采购单创建入库单
                - `2801`: 采购质检 质检
                - `7101`: 采购上架 PDA上架入库
                - `7201`: 委外上架 PDA委外上架
                - `2401`: 调拨入库 调拨单入在途
                - `2402`: 调拨入库 调拨单收货
                - `2403`: 调拨入库 备货单入在途
                - `2404`: 调拨入库 备货单收货
                - `2405`: 调拨入库 备货单入库结束到货
                - `2301`: 委外入库 委外订单完成加工后入库
                - `2901`: 委外质检 委外订单质检
                - `2501`: 盘盈入库 盘点单入库
                - `2502`: 盘盈入库 数量调整单正向
                - `1501`: FBM退货 退货入库
                - `1502`: FBM退货 退货入库质检
                - `1601`: 换标入库 换标调整入库
                - `1701`: 加工入库 加工单入库
                - `1702`: 加工入库 委外订单加工入库
                - `1801`: 拆分入库 拆分单入库
                - `2601`: 自动退货入库
                - `2602`: 手动退货入库
                - `2701`: 移除入库
                - `4201`: 其他出库 手工其他出库
                - `4101`: 调拨出库 调拨单出库
                - `4102`: 调拨出库 备货单出库
                - `3201`: 委外出库 委外订单完成加工后出库
                - `3301`: 盘亏出库 盘点单出库
                - `3302`: 盘亏出库 数量调整单负向
                - `3401`: 换标出库 换标调整出库
                - `3501`: 加工出库 加工单出库
                - `3502`: 加工出库 委外订单加工出库
                - `3601`: 拆分出库 拆分单出库
                - `3701`: FBA出库 发货单出库
                - `3702`: FBA出库 手工FBA出库
                - `3801`: FBM出库 销售出库单
                - `3901`: 退货出库 手工退货出库
                - `3902`: 退货出库 采购单生成的退货出库单
                - `10001`: 库存锁定-出库
                - `10002`: 库存锁定-调拨
                - `10003`: 库存锁定-调整
                - `10004`: 库存锁定-加工
                - `10005`: 库存锁定-加工计划
                - `10006`: 库存锁定-拆分
                - `10007`: 库存锁定-海外备货
                - `10008`: 库存锁定-发货
                - `10009`: 库存锁定-自发货
                - `10010`: 库存锁定-主动释放
                - `10012`: 库存锁定-发货拣货
                - `10013`: 库存锁定-发货计划
                - `10014`: 库存锁定-WFS库存调整
                - `10011`: 仓位转移和一键上架

            start_date (str | date | datetime | None): 操作起始日期，和结束日期一起传；
                按输入的日历日转换为 YYYY-MM-DD，不换算时区。
            end_date (str | date | datetime | None): 操作结束日期，和起始日期一起传。
                查当天可把起止设为同一天；领星文档写结束日不包含，若需严格截止，请按返回操作时间复核。
            offset (int | None): 分页偏移量，默认 0。固定页长，按 0、length、2 × length 递增。
            length (int | None): 每页记录数，省略或传 0 时使用领星默认页长 20。

        Returns:
            warehourse.schema.SellerInventoryOperations: 本页的库存操作流水。增减量带正负号；
                结存表示操作后剩余库存。对账要用同仓、同商品、同店铺真正紧邻的流水。

        Examples:
            查询一天内的库存流水。示例只展示一条锁定流水，保留实际响应计数。

            .. code-block:: python

                result = await client.warehouse.SellerInventoryOperations(
                    start_date="2026-11-27", end_date="2026-11-28", length=100,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码。
                    "code": 0,
                    # 响应消息。
                    "message": "success",
                    # 错误详情。
                    "errors": [],
                    # 请求链路 ID。
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间。
                    "response_time": "2001-05-07 05:14:42",
                    # 本页实际记录数。
                    "response_count": 100,
                    # 符合条件的总记录数。
                    "total_count": 108,
                    # 库存操作流水。
                    "data": [
                        {
                            # 该笔库存流水的 ID。
                            "transaction_id": "800000000000000055",
                            # 本笔库存操作的单据号。
                            "transaction_number": "WO800000000000000039",
                            # 与本笔库存操作关联的单据号。
                            "ref_transaction_number": "",
                            # 领星仓库 ID。
                            "warehouse_id": 8101,
                            # 仓库名称。
                            "warehouse_name": "示例仓库01",
                            # 领星本地商品 ID。
                            "lsku_id": 820001,
                            # 领星本地商品 SKU。
                            "lsku": "SDK-DEMO-OPS-SKU-01",
                            # 领星商品名称。
                            "product_name": "示例商品01",
                            # 品牌 ID。
                            "brand_id": 0,
                            # 品牌名称。
                            "brand_name": "",
                            # 领星店铺 ID。
                            "sid": 0,
                            # 亚马逊 FNSKU。
                            "fnsku": "",
                            # 本笔库存流水的主类型编号。
                            "transaction_type": 100,
                            # 本笔库存流水的主类型名称。
                            "transaction_type_desc": "库存调整",
                            # 本笔库存流水的子类型编号，以字符串返回。
                            "transaction_subtype": "10009",
                            # 本笔库存流水的子类型名称。
                            "transaction_subtype_desc": "库存调整-自发货【配货锁库存】",
                            # 本笔库存操作时间，返回领星的时间文本。
                            "transaction_time": "2026-11-27 18:03",
                            # 本笔库存操作的操作人 ID。
                            "operator_id": 850001,
                            # 本笔库存操作的操作人名称。
                            "operator_name": "示例操作人01",
                            # 本笔库存操作的备注。
                            "transaction_note": "自发货配货锁定",
                            # 本笔可用库存增减量（件）。
                            "fulfillable_qty_chg": -1,
                            # 本笔操作后的可用库存结存量（件）。
                            "fulfillable_balance_qty": 52,
                            # 本笔可用库存锁定增减量（件）。
                            "fulfillable_locked_qty_chg": 1,
                            # 本笔操作后的可用库存锁定结存量（件）。
                            "fulfillable_locked_balance_qty": 9,
                            # 本笔次品库存增减量（件）。
                            "unsellable_qty_chg": 0,
                            # 本笔操作后的次品库存结存量（件）。
                            "unsellable_balance_qty": 0,
                            # 本笔次品库存锁定增减量（件）。
                            "unsellable_locked_qty_chg": 0,
                            # 本笔操作后的次品库存锁定结存量（件）。
                            "unsellable_locked_balance_qty": 0,
                            # 本笔待质检库存增减量（件）。
                            "pending_qc_qty_chg": 0,
                            # 本笔操作后的待质检库存结存量（件）。
                            "pending_qc_balance_qty": 0,
                            # 本笔可用库存在途增减量（件）。
                            "fulfillable_in_transit_qty_chg": 0,
                            # 本笔操作后的可用库存在途结存量（件）。
                            "fulfillable_in_transit_balance_qty": 0,
                            # 本笔次品库存在途增减量（件）。
                            "unsellable_in_transit_qty_chg": 0,
                            # 本笔操作后的次品库存在途结存量（件）。
                            "unsellable_in_transit_balance_qty": 0,
                            # 本笔库存总变动量（件）。
                            "total_qty_chg": 0,
                            # 该笔流水的单位采购成本。
                            "purchase_unit_cost": 0.0,
                            # 该笔流水的总货值。
                            "value_amt": 0.0,
                            # 该笔流水的单位出入库费用。
                            "transaction_unit_fee": 0.0,
                            # 该笔流水的出入库总费用。
                            "transaction_fee": 0.0,
                            # 该笔流水的单位头程成本。
                            "first_mile_unit_cost": 0.0,
                            # 该笔流水的头程总费用。
                            "first_leg_fee": 0.0,
                            # 该笔流水的单位库存成本。
                            "stock_unit_cost": 0.0,
                            # 该笔库存操作流水的库存成本金额，不是单位成本。
                            "stock_cost": 0.0,
                        },
                        ...
                    ],
                }
        """
        url = route.SELLER_INVENTORY_OPERATIONS
        # 解析并验证参数
        args = {
            "warehouse_ids": warehouse_ids,
            "transaction_types": transaction_types,
            "transaction_subtypes": transaction_subtypes,
            "start_date": start_date,
            "end_date": end_date,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.SellerInventoryOperations.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.SellerInventoryOperations.model_validate(data)

    async def SellerInventoryBinRecords(
        self,
        *,
        warehouse_ids: int | list[int] | None = None,
        transaction_types: int | list[int] | None = None,
        bin_types: int | list[int] | None = None,
        start_date: str | datetime.date | datetime.datetime | None = None,
        end_date: str | datetime.date | datetime.datetime | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.SellerInventoryBinRecords:
        r"""查询卖家仓库的仓位出入流水。

        ## Docs
        领星接口文档: 仓库 - 库存&流水.[查询仓位流水](https://apidoc.lingxing.com/new/api-docs/Warehouse/wareHouseBinStatement/)

        Args:
            warehouse_ids (int | list[int] | None): 仓库 ID 或非空 ID 列表；不传则不按仓库筛选。
                同一筛选条件的多个值取并集，不同筛选条件同时传取交集。
            transaction_types (int | list[int] | None): 流水类型编号或非空编号列表。可选值：

                - `16`: 换标入库
                - `17`: 加工入库
                - `18`: 拆分入库
                - `19`: 其他入库
                - `22`: 采购入库
                - `23`: 委外入库
                - `24`: 调拨入库
                - `25`: 盘盈入库
                - `26`: 退货入库
                - `27`: 移除入库
                - `28`: 采购质检
                - `29`: 委外质检
                - `32`: 委外出库
                - `33`: 盘亏出库
                - `34`: 换标出库
                - `35`: 加工出库
                - `36`: 拆分出库
                - `37`: FBA出库
                - `38`: FBM出库
                - `39`: 退货出库
                - `41`: 调拨出库
                - `42`: 其他出库
                - `65`: WFS出库
                - `71`: 采购上架
                - `72`: 委外上架
                - `100`: 库存调整
                - `200`: 成本补录
                - `30001`: 已撤销

            bin_types (int | list[int] | None): 仓位类型编号或非空编号列表，不是仓位 ID。可选值：

                - `1`: 待检暂存
                - `2`: 可用暂存
                - `3`: 次品暂存
                - `4`: 拣货暂存
                - `5`: 可用
                - `6`: 次品

            start_date (str | date | datetime | None): 操作起始日期，与结束日期一起传；
                单独传不缩小日期范围。按输入的日历日转换为 YYYY-MM-DD，不换算时区。
            end_date (str | date | datetime | None): 操作结束日期，与起始日期一起传。
                查当天可把起止设为同一天；领星文档写结束日不包含，若需严格截止，请按返回操作时间复核。
            offset (int | None): 分页偏移量，默认 0。固定页长，按 0、length、2 × length 递增。
            length (int | None): 每页记录数，省略时领星默认 20。

        Returns:
            warehourse.schema.SellerInventoryBinRecords: 本页仓位流水及记录数；数量带正负号。

        Examples:
            查询指定日期的仓位流水。示例只展示一条采购质检流水，保留实际计数。

            .. code-block:: python

                result = await client.warehouse.SellerInventoryBinRecords(
                    start_date="2024-08-06",
                    end_date="2024-08-07",
                    length=100,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码。
                    "code": 0,
                    # 响应消息。
                    "message": "success",
                    # 错误详情。
                    "errors": [],
                    # 请求链路 ID。
                    "request_id": "89000000-0000-4000-8000-000000000001",
                    # 响应生成时间。
                    "response_time": "2001-05-07 05:14:42",
                    # 本页实际返回的记录数。
                    "response_count": 6,
                    # 符合筛选条件的总记录数。
                    "total_count": 6,
                    # 本页仓位流水。
                    "data": [
                        {
                            # 领星仓库 ID。
                            "warehouse_id": 890101,
                            # 仓位所属的仓库名称。
                            "warehouse_name": "示例仓库0001",
                            # 该笔流水对应的仓位 ID。
                            "bin_id": 890202,
                            # 仓位名称。
                            "bin_name": "示例仓位0002",
                            # 仓位类型名称，不是仓位名称。
                            "bin_type_desc": "可用暂存",
                            # 该笔流水关联的单据号。
                            "transaction_number": "QC800000002",
                            # 仓位流水主类型编号，对应 transaction_types 筛选项。
                            "transaction_type": 28,
                            # 仓位流水主类型名称。
                            "transaction_type_desc": "采购质检",
                            # 仓位流水的操作时间，格式为 YYYY-MM-DD HH:MM。
                            "transaction_time": "2024-08-06 14:58",
                            # 本笔流水对当前仓位的库存变动量（件）；正数表示增加，负数表示减少。
                            "transaction_qty_chg": 200,
                            # 本笔仓位流水的备注。
                            "transaction_note": "采购单号：PO800000003\n收货单号：CR800000004",
                            # 该笔流水对应的领星店铺 ID。
                            "sid": 890401,
                            # 领星本地商品 ID。
                            "lsku_id": 890301,
                            # 领星本地商品 SKU。
                            "lsku": "BIN-DEMO-SKU-0001",
                            # 领星本地商品名称。
                            "product_name": "示例商品0001",
                            # 亚马逊 FNSKU。
                            "fnsku": "X0BR000001",
                            # 操作人 ID。
                            "operator_id": 890501,
                            # 操作人姓名。
                            "operator_name": "示例操作人0001",
                        },
                    ],
                }
        """
        url = route.SELLER_INVENTORY_BIN_RECORDS
        # 解析并验证参数
        args = {
            "warehouse_ids": warehouse_ids,
            "transaction_types": transaction_types,
            "bin_types": bin_types,
            "start_date": start_date,
            "end_date": end_date,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.SellerInventoryBinRecords.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.SellerInventoryBinRecords.model_validate(data)
