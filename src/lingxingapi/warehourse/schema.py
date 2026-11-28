# -*- coding: utf-8 -*-
from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field, field_validator
from lingxingapi.base import schema as base_schema
from lingxingapi.base.schema import ResponseV1, FlattenDataList
from lingxingapi.fields import IntOrNone2Zero, FloatOrNone2Zero, StrOrNone2Blank, ListOrNone2Empty


# 仓库 - 仓库设置 ----------------------------------------------------------------------------------------------------------------
# . Warehouse ------------------------------------------------------------------------------------------------------------------
class Warehouse(BaseModel):
    """仓库信息"""

    warehouse_id: int = Field(
        description="领星系统仓库的 ID。 [原字段 'wid']",
        examples=[800009],
        # - - - - - - - - - -
        validation_alias="wid",
    )
    warehouse_name: str = Field(
        description="领星系统中的仓库名称，与第三方系统里的仓名区分。 [原字段 'name']",
        examples=['示例服务商001 示例第三方仓003'],
        # - - - - - - - - - -
        validation_alias="name",
    )
    warehouse_type: int = Field(
        description="仓库类型：1 本地仓，3 海外仓，4 亚马逊平台仓，6 AWD 仓。 [原字段 'type']",
        examples=[3],
        # - - - - - - - - - -
        validation_alias="type",
    )
    warehouse_country_code: str = Field(
        description="领星系统仓库的国家代码，未提供时为空字符串。 [原字段 'country_code']",
        examples=['GB'],
        # - - - - - - - - - -
        validation_alias="country_code",
    )
    overseas_warehouse_subtype: int = Field(
        description="海外仓库子类型：1 无 API，2 有 API；非海外仓返回 0，表示不适用。 [原字段 'sub_type']",
        examples=[2],
        # - - - - - - - - - -
        validation_alias="sub_type",
    )
    provider_id: int = Field(
        description="第三方海外仓服务商的 ID，不是仓库 ID；未关联服务商时为 0。 [原字段 'wp_id']",
        examples=[900002],
        # - - - - - - - - - -
        validation_alias="wp_id",
    )
    provider_name: str = Field(
        description="第三方海外仓服务商的名称，未关联服务商时为空字符串。 [原字段 'wp_name']",
        examples=['示例服务商001'],
        # - - - - - - - - - -
        validation_alias="wp_name",
    )
    third_party_warehouse_name: str = Field(
        description="第三方服务商系统里的仓库名称。 [原字段 't_warehouse_name']",
        examples=['示例第三方仓003'],
        # - - - - - - - - - -
        validation_alias="t_warehouse_name",
    )
    third_party_warehouse_code: str = Field(
        description="第三方服务商系统里的仓库代码。 [原字段 't_warehouse_code']",
        examples=['DEMO-WH-004'],
        # - - - - - - - - - -
        validation_alias="t_warehouse_code",
    )
    third_party_warehouse_location: str = Field(
        description="第三方仓库所在的国家或地区，保留领星返回值，不表示详细地址。 [原字段 't_country_area_name']",
        examples=['英国'],
        # - - - - - - - - - -
        validation_alias="t_country_area_name",
    )
    third_party_warehouse_status: IntOrNone2Zero = Field(
        description="单个第三方仓的启用状态：1 启用，0 未启用或不适用；与服务商同步状态和仓库删除标志不同。 [原字段 't_status']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="t_status",
    )
    is_deleted: int = Field(
        description="领星系统仓库是否已删除：0 未删除，1 已删除；与第三方仓是否启用独立。 [原字段 'is_delete']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="is_delete",
    )


class Warehouses(ResponseV1):
    """仓库信息列表"""

    data: list[Warehouse] = Field(
        description="本次返回的仓库明细列表；没有匹配仓库时为空列表。",
        examples=[
            [
                {
                    "warehouse_id": 800009,
                    "warehouse_name": "示例服务商001 示例第三方仓003",
                    "warehouse_type": 3,
                    "warehouse_country_code": "GB",
                    "overseas_warehouse_subtype": 2,
                    "provider_id": 900002,
                    "provider_name": "示例服务商001",
                    "third_party_warehouse_name": "示例第三方仓003",
                    "third_party_warehouse_code": "DEMO-WH-004",
                    "third_party_warehouse_location": "英国",
                    "third_party_warehouse_status": 1,
                    "is_deleted": 0,
                },
            ],
        ],
    )


# . Warehouse Bin --------------------------------------------------------------------------------------------------------------
class WarehouseBinItem(BaseModel):
    """仓位关联的商品条目。字段值为结构示意。"""

    sid: int = Field(
        description="商品条目关联的领星店铺 ID。 [原字段 'store_id']",
        examples=[990401],
        # - - - - - - - - - -
        validation_alias="store_id",
    )
    seller_name: str = Field(
        description="商品条目关联的领星店铺名称。",
        examples=["示例店铺"],
    )
    lsku_id: int = Field(
        description="领星本地商品 ID。 [原字段 'product_id']",
        examples=[990302],
        # - - - - - - - - - -
        validation_alias="product_id",
    )
    lsku: str = Field(
        description="领星本地 SKU。 [原字段 'sku']",
        examples=["DEMO-LOCAL-B"],
        # - - - - - - - - - -
        validation_alias="sku",
    )
    fnsku: str = Field(
        description="亚马逊 FNSKU。",
        examples=["X0DEMO0001"],
    )
    product_name: str = Field(
        description="领星商品名称。",
        examples=["示例商品 B"],
    )


class WarehouseBin(BaseModel):
    """本地仓位及其商品关联。字段示例按领星成功响应结构示意。"""

    warehouse_id: int = Field(
        description="仓位所属的领星仓库 ID。 [原字段 'wid']",
        examples=[990101],
        # - - - - - - - - - -
        validation_alias="wid",
    )
    warehouse_name: str = Field(
        description="仓位所属的领星仓库名称。 [原字段 'Ware_house_name']",
        examples=["示例仓库"],
        # - - - - - - - - - -
        validation_alias="Ware_house_name",
    )
    bin_id: int = Field(
        description="领星仓位 ID。 [原字段 'id']",
        examples=[990201],
        # - - - - - - - - - -
        validation_alias="id",
    )
    bin_name: str = Field(
        description="仓位名称。 [原字段 'storage_bin']",
        examples=["A-1-3"],
        # - - - - - - - - - -
        validation_alias="storage_bin",
    )
    bin_type: IntOrNone2Zero = Field(
        description="仓位类型。 [原字段 'type']",
        examples=[5],
        # - - - - - - - - - -
        validation_alias="type",
    )
    bin_status: IntOrNone2Zero = Field(
        description="领星返回的仓位状态。 [原字段 'status']",
        examples=[2],
        # - - - - - - - - - -
        validation_alias="status",
    )
    skus: list[WarehouseBinItem] = Field(
        description="仓位关联的商品条目列表，包含店铺和商品标识，不表示库存数量。 [原字段 'sku_fnsku']",
        examples=[[{
            "sid": 990401,
            "seller_name": "示例店铺",
            "lsku_id": 990302,
            "lsku": "DEMO-LOCAL-B",
            "fnsku": "X0DEMO0001",
            "product_name": "示例商品 B",
        }]],
        # - - - - - - - - - -
        validation_alias="sku_fnsku",
    )


class WarehouseBins(ResponseV1):
    """本地仓位列表。非空示例按领星官方成功响应的结构示意。"""

    data: list[WarehouseBin] = Field(
        description="查询到的仓位明细列表。",
        examples=[[{
            "warehouse_id": 990101,
            "warehouse_name": "示例仓库",
            "bin_id": 990201,
            "bin_name": "A-1-3",
            "bin_type": 5,
            "bin_status": 2,
            "skus": [
                {
                    "sid": 990401,
                    "seller_name": "示例店铺",
                    "lsku_id": 990302,
                    "lsku": "DEMO-LOCAL-B",
                    "fnsku": "X0DEMO0001",
                    "product_name": "示例商品 B",
                },
            ],
        }]],
    )


# 仓库 - 库存&流水 ---------------------------------------------------------------------------------------------------------------
# . FBA Inventory --------------------------------------------------------------------------------------------------------------
class FbaInventoryFulfillableLocal(BaseModel):
    """FBA库存多国店铺本地可售库存信息"""

    seller_name: str = Field(
        description="共享库存条目对应的店铺名称。 [原字段 'name']",
        examples=["示例共享店铺01"],
        # - - - - - - - - - -
        validation_alias="name",
    )
    afn_fulfillable_qty: int = Field(
        description="该店铺用于本地履约的可售库存件数。 [原字段 'quantity_for_local_fulfillment']",
        examples=[11],
        # - - - - - - - - - -
        validation_alias="quantity_for_local_fulfillment",
    )


class FbaInventoryItem(BaseModel):
    """FBA库存产品信息"""

    warehouse_name: str = Field(
        description="仓库名称。 [原字段 'wname']",
        examples=["示例仓库01"],
        # - - - - - - - - - -
        validation_alias="wname",
    )
    sid: int = Field(
        description="领星店铺 ID；与 msku 一起标识本接口的库存明细。",
        examples=[9001],
    )
    asin: str = Field(
        description="亚马逊商品 ASIN。",
        examples=["B0EX000001"],
    )
    parent_asin: str = Field(
        description="商品的父 ASIN。",
        examples=["B0EX000001"],
    )
    msku: str = Field(
        description="亚马逊卖家 SKU；与 sid 一起标识本接口的库存明细。",
        examples=["EXAMPLE-SKU-001"],
    )
    lsku: str = Field(
        description="领星本地 SKU。 [原字段 'sku']",
        examples=["EXAMPLE-SKU-001"],
        # - - - - - - - - - -
        validation_alias="sku",
    )
    fnsku: str = Field(
        description="亚马逊 FNSKU。",
        examples=["X0EX000001"],
    )
    product_name: str = Field(
        description="领星商品名称。",
        examples=["示例商品01"],
    )
    category_id: int = Field(
        description="领星商品分类 ID。",
        examples=[0],
    )
    category_name: str = Field(
        description="领星商品分类名称。",
        examples=[""],
    )
    brand_id: int = Field(
        description="领星商品品牌 ID。",
        examples=[8001],
    )
    brand_name: str = Field(
        description="领星商品品牌名称。",
        examples=["示例品牌01"],
    )
    image_url: str = Field(
        description="商品图片链接。 [原字段 'product_image']",
        examples=["https://images.example.invalid/fba/001.jpg"],
        # - - - - - - - - - -
        validation_alias="product_image",
    )
    fulfillment_channel: str = Field(
        description="商品的履约方式，例如 FBA 或 FBM。 [原字段 'fulfillment_channel_name']",
        examples=["FBA"],
        # - - - - - - - - - -
        validation_alias="fulfillment_channel_name",
    )
    stock_share_type: int = Field(
        description="库存共享类型：0 不共享、1 北美共享、2 欧洲共享。 [原字段 'share_type']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="share_type",
    )
    afn_fulfillable_locals: list[FbaInventoryFulfillableLocal] = Field(
        description="欧洲共享场景下各店铺用于本地履约的可售库存条目列表，不是领星本地仓库存。 [原字段 'afn_fulfillable_quantity_multi']",
        examples=[[]],
        # - - - - - - - - - -
        validation_alias="afn_fulfillable_quantity_multi",
    )
    afn_fulfillable_qty: int = Field(
        description="FBA 可售库存件数。 [原字段 'afn_fulfillable_quantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="afn_fulfillable_quantity",
    )
    afn_unsellable_qty: int = Field(
        description="FBA 在库不可售件数。 [原字段 'afn_unsellable_quantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="afn_unsellable_quantity",
    )
    afn_reserved_fc_processing_qty: int = Field(
        description="FBA 调仓中的预留库存件数。 [原字段 'reserved_fc_processing']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="reserved_fc_processing",
    )
    afn_reserved_fc_transfers_qty: int = Field(
        description="FBA 待调仓的预留库存件数。 [原字段 'reserved_fc_transfers']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="reserved_fc_transfers",
    )
    afn_reserved_customer_order_qty: int = Field(
        description="FBA 待发货的预留库存件数。 [原字段 'reserved_customerorders']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="reserved_customerorders",
    )
    afn_reserved_qty: int = Field(
        description=(
            "领星返回的 FBA 预留库存总件数。可按同一行三项预留件数近似核对："
            "afn_reserved_qty ≈ afn_reserved_fc_processing_qty + afn_reserved_fc_transfers_qty + afn_reserved_customer_order_qty。实际以领星返回为准。 [原字段 'afn_reserved_quantity']"
        ),
        examples=[1],
        # - - - - - - - - - -
        validation_alias="afn_reserved_quantity",
    )
    afn_fulfillable_total_qty: int = Field(
        description=(
            "FBA 总可用件数，不等同于 FBA 当前可售件数或 ERP 页面的总库存。按领星定义，同一行的可售、调仓中、待调仓件数相加："
            "afn_fulfillable_total_qty = afn_fulfillable_qty + afn_reserved_fc_processing_qty + afn_reserved_fc_transfers_qty。 [原字段 'total_fulfillable_quantity']"
        ),
        examples=[0],
        # - - - - - - - - - -
        validation_alias="total_fulfillable_quantity",
    )
    afn_inbound_working_qty: int = Field(
        description="FBA 计划入库的库存件数。 [原字段 'afn_inbound_working_quantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="afn_inbound_working_quantity",
    )
    afn_inbound_shipped_qty: int = Field(
        description="亚马逊侧显示已发货在途的 FBA 库存件数。 [原字段 'afn_inbound_shipped_quantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="afn_inbound_shipped_quantity",
    )
    afn_actual_shipped_qty: int = Field(
        description="领星 ERP 记录的实际发货在途件数。 [原字段 'afn_erp_real_shipped_quantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="afn_erp_real_shipped_quantity",
    )
    afn_inbound_receiving_qty: int = Field(
        description="FBA 正在接收的入库件数。 [原字段 'afn_inbound_receiving_quantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="afn_inbound_receiving_quantity",
    )
    afn_researching_qty: int = Field(
        description="FBA 调查中的库存件数。 [原字段 'afn_researching_quantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="afn_researching_quantity",
    )
    age_0d_to_30d_qty: int = Field(
        description="库龄 0 至 30 天的库存件数。 [原字段 'inv_age_0_to_30_days']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inv_age_0_to_30_days",
    )
    age_31d_to_60d_qty: int = Field(
        description="库龄 31 至 60 天的库存件数。 [原字段 'inv_age_31_to_60_days']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inv_age_31_to_60_days",
    )
    age_61d_to_90d_qty: int = Field(
        description="库龄 61 至 90 天的库存件数。 [原字段 'inv_age_61_to_90_days']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inv_age_61_to_90_days",
    )
    age_91d_to_180d_qty: int = Field(
        description="库龄 91 至 180 天的库存件数。 [原字段 'inv_age_91_to_180_days']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inv_age_91_to_180_days",
    )
    age_181d_to_270d_qty: int = Field(
        description="库龄 181 至 270 天的库存件数。 [原字段 'inv_age_181_to_270_days']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="inv_age_181_to_270_days",
    )
    age_271d_to_330d_qty: int = Field(
        description="库龄 271 至 330 天的库存件数。 [原字段 'inv_age_271_to_330_days']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inv_age_271_to_330_days",
    )
    age_331d_to_365d_qty: int = Field(
        description="库龄 331 至 365 天的库存件数。 [原字段 'inv_age_331_to_365_days']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inv_age_331_to_365_days",
    )
    age_365d_plus_qty: int = Field(
        description="库龄在 365 天以上分段的库存件数。 [原字段 'inv_age_365_plus_days']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inv_age_365_plus_days",
    )
    age_0d_to_90d_qty: int = Field(
        description=(
            "库龄 0 至 90 天的库存件数。可按同一行三个库龄分段件数近似核对："
            "age_0d_to_90d_qty ≈ age_0d_to_30d_qty + age_31d_to_60d_qty + age_61d_to_90d_qty。实际以领星返回为准。 [原字段 'inv_age_0_to_90_days']"
        ),
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inv_age_0_to_90_days",
    )
    age_271d_to_365d_qty: int = Field(
        description=(
            "库龄 271 至 365 天的库存件数。可按同一行两个库龄分段件数近似核对："
            "age_271d_to_365d_qty ≈ age_271d_to_330d_qty + age_331d_to_365d_qty。实际以领星返回为准。 [原字段 'inv_age_271_to_365_days']"
        ),
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inv_age_271_to_365_days",
    )
    sell_through_rate: float = Field(
        description="领星返回的库存售出率。 [原字段 'sell_through']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sell_through",
    )
    historical_st_days_of_supply: float = Field(
        description="历史短期供货天数。 [原字段 'short_term_historical_days_of_supply']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="short_term_historical_days_of_supply",
    )
    historical_lt_days_of_supply: float = Field(
        description="历史长期供货天数。 [原字段 'long_term_historical_days_of_supply']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="long_term_historical_days_of_supply",
    )
    historical_days_of_supply: float = Field(
        description=(
            "领星返回的历史供货天数汇总。同一行的短期和长期供货天数均有效时取较大值："
            "historical_days_of_supply = max(historical_st_days_of_supply, historical_lt_days_of_supply)。"
        ),
        examples=[0.0],
    )
    inventory_cost: float = Field(
        description="领星返回的库存成本金额。 [原字段 'cost']",
        examples=[160.11],
        # - - - - - - - - - -
        validation_alias="cost",
    )
    inventory_value_amt: float = Field(
        description="领星返回的库存货值金额。 [原字段 'stock_cost_total']",
        examples=[160.11],
        # - - - - - - - - - -
        validation_alias="stock_cost_total",
    )
    inventory_health_status: str = Field(
        description="亚马逊库存健康状态。 [原字段 'fba_inventory_level_health_status']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="fba_inventory_level_health_status",
    )
    inventory_low_level_fee_status: str = Field(
        description="领星返回的亚马逊低库存水平费收费情况。 [原字段 'low_inventory_level_fee_applied']",
        examples=["豁免收取"],
        # - - - - - - - - - -
        validation_alias="low_inventory_level_fee_applied",
    )
    estimated_30d_storage_fee: float = Field(
        description="亚马逊预计未来 30 天产生的仓储费金额。 [原字段 'estimated_storage_cost_next_month']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="estimated_storage_cost_next_month",
    )
    estimated_excess_qty: float = Field(
        description="亚马逊预计的冗余库存件数。 [原字段 'estimated_excess_quantity']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="estimated_excess_quantity",
    )
    recommended_minimum_qty: float = Field(
        description="亚马逊建议的最低库存件数。 [原字段 'fba_minimum_inventory_level']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="fba_minimum_inventory_level",
    )
    recommended_action: str = Field(
        description="亚马逊建议的库存处理操作。",
        examples=["Send to FBA"],
    )


class FbaInventory(ResponseV1, FlattenDataList):
    """FBA库存信息"""

    data: list[FbaInventoryItem] = Field(
        description="查询到的 FBA 库存明细列表。",
        examples=[
            [
                {
                    "warehouse_name": "示例仓库01",
                    "sid": 9001,
                    "asin": "B0EX000001",
                    "parent_asin": "B0EX000001",
                    "msku": "EXAMPLE-SKU-001",
                    "lsku": "EXAMPLE-SKU-001",
                    "fnsku": "X0EX000001",
                    "product_name": "示例商品01",
                    "category_id": 0,
                    "category_name": "",
                    "brand_id": 8001,
                    "brand_name": "示例品牌01",
                    "image_url": "https://images.example.invalid/fba/001.jpg",
                    "fulfillment_channel": "FBA",
                    "stock_share_type": 0,
                    "afn_fulfillable_locals": [],
                    "afn_fulfillable_qty": 0,
                    "afn_unsellable_qty": 0,
                    "afn_reserved_fc_processing_qty": 0,
                    "afn_reserved_fc_transfers_qty": 0,
                    "afn_reserved_customer_order_qty": 1,
                    "afn_reserved_qty": 1,
                    "afn_fulfillable_total_qty": 0,
                    "afn_inbound_working_qty": 0,
                    "afn_inbound_shipped_qty": 0,
                    "afn_actual_shipped_qty": 0,
                    "afn_inbound_receiving_qty": 0,
                    "afn_researching_qty": 0,
                    "age_0d_to_30d_qty": 0,
                    "age_31d_to_60d_qty": 0,
                    "age_61d_to_90d_qty": 0,
                    "age_91d_to_180d_qty": 0,
                    "age_181d_to_270d_qty": 1,
                    "age_271d_to_330d_qty": 0,
                    "age_331d_to_365d_qty": 0,
                    "age_365d_plus_qty": 0,
                    "age_0d_to_90d_qty": 0,
                    "age_271d_to_365d_qty": 0,
                    "sell_through_rate": 0.0,
                    "historical_st_days_of_supply": 0.0,
                    "historical_lt_days_of_supply": 0.0,
                    "historical_days_of_supply": 0.0,
                    "inventory_cost": 160.11,
                    "inventory_value_amt": 160.11,
                    "inventory_health_status": "",
                    "inventory_low_level_fee_status": "豁免收取",
                    "estimated_30d_storage_fee": 0.0,
                    "estimated_excess_qty": 0.0,
                    "recommended_minimum_qty": 0.0,
                    "recommended_action": "Send to FBA",
                },
            ],
        ],
    )


# . FBA Inventory Detail -------------------------------------------------------------------------------------------------------
class FbaInventoryDetailFulfillableLocal(BaseModel):
    """FBA库存多国店铺本地可售库存信息"""

    sid: int = Field(
        description="领星店铺 ID。",
        examples=[9503],
    )
    seller_name: str = Field(
        description="店铺名称。 [原字段 'name']",
        examples=["示例店铺01"],
        # - - - - - - - - - -
        validation_alias="name",
    )
    afn_fulfillable_qty: int = Field(
        description="该店铺用于本地履约的 FBA 可售库存件数。 [原字段 'quantity_for_local_fulfillment']",
        examples=[98],
        # - - - - - - - - - -
        validation_alias="quantity_for_local_fulfillment",
    )


class FbaInventoryDetailItem(BaseModel):

    warehouse_name: str = Field(
        description="仓库名称。 [原字段 'name']",
        examples=["示例仓库03"],
        # - - - - - - - - - -
        validation_alias="name",
    )
    storage_type: str = Field(
        description="领星返回的仓储类型文本。 [原字段 'storage_type_name']",
        examples=["标准"],
        # - - - - - - - - - -
        validation_alias="storage_type_name",
    )
    sid: int = Field(
        description="领星店铺 ID；共享仓汇总行返回 0。",
        examples=[0],
    )
    seller_names_label: str = Field(
        description="店铺名称标签；多个名称可能用逗号分隔。 [原字段 'seller_group_name']",
        examples=["示例店铺02,示例店铺04,示例店铺08,示例店铺03,示例店铺01"],
        # - - - - - - - - - -
        validation_alias="seller_group_name",
    )
    asin: str = Field(
        description="商品 ASIN。",
        examples=["B0EX000002"],
    )
    parent_asin: str = Field(
        description="领星为此库存明细返回的单个父 ASIN。",
        examples=["B0EX000002"],
    )
    parent_asins: list[str] = Field(
        description="该库存明细关联的父 ASIN 列表，可为空。 [原字段 'parent_asin_arr']",
        examples=[["B0EX000002"]],
        # - - - - - - - - - -
        validation_alias="parent_asin_arr",
    )
    msku: str = Field(
        description="亚马逊卖家 SKU。 [原字段 'seller_sku']",
        examples=["EXAMPLE-SKU-003"],
        # - - - - - - - - - -
        validation_alias="seller_sku",
    )
    lsku: str = Field(
        description="领星本地 SKU。 [原字段 'sku']",
        examples=["EXAMPLE-SKU-003"],
        # - - - - - - - - - -
        validation_alias="sku",
    )
    fnsku: str = Field(
        description="亚马逊 FNSKU。",
        examples=["X0EX000002"],
    )
    product_name: str = Field(
        description="领星商品名称。",
        examples=["示例商品02"],
    )
    category_id: int = Field(
        description="商品分类 ID。 [原字段 'cid']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="cid",
    )
    category_name: str = Field(
        description="商品分类名称。 [原字段 'category_text']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="category_text",
    )
    brand_id: int = Field(
        description="商品品牌 ID。 [原字段 'bid']",
        examples=[9702],
        # - - - - - - - - - -
        validation_alias="bid",
    )
    brand_name: str = Field(
        description="商品品牌名称。 [原字段 'product_brand_text']",
        examples=["示例品牌02"],
        # - - - - - - - - - -
        validation_alias="product_brand_text",
    )
    thumbnail_url: str = Field(
        description="商品缩略图链接。 [原字段 'small_image_url']",
        examples=["https://images.example.invalid/fba-v2/002.jpg"],
        # - - - - - - - - - -
        validation_alias="small_image_url",
    )
    operator_names: list[str] = Field(
        description="领星返回的 Listing 负责人名称列表。 [原字段 'asin_principal_list']",
        examples=[["示例负责人02"]],
        # - - - - - - - - - -
        validation_alias="asin_principal_list",
    )
    fulfillment_channel: str = Field(
        description="商品配送方式代码，例如 AMAZON_NA。",
        examples=["AMAZON_EU"],
    )
    stock_share_type: int = Field(
        description="库存共享类型：0 为非共享，1 为北美共享，2 为欧洲共享。 [原字段 'share_type']",
        examples=[2],
        # - - - - - - - - - -
        validation_alias="share_type",
    )
    afn_fulfillable_qty: int = Field(
        description="FBA 可售库存件数。 [原字段 'afn_fulfillable_quantity']",
        examples=[339],
        # - - - - - - - - - -
        validation_alias="afn_fulfillable_quantity",
    )
    afn_fulfillable_amt: float = Field(
        description="FBA 可售库存货值。 [原字段 'afn_fulfillable_quantity_price']",
        examples=[55273.95],
        # - - - - - - - - - -
        validation_alias="afn_fulfillable_quantity_price",
    )
    afn_fulfillable_locals: ListOrNone2Empty[FbaInventoryDetailFulfillableLocal] = Field(
        description=(
            "欧洲共享库存下各店铺用于本地履约的 FBA 可售库存明细，不是 ERP 本地仓库存；没有明细时为空列表。"
            " [原字段 'fba_storage_quantity_list']"
        ),
        examples=[[{"sid": 9503, "seller_name": "示例店铺01", "afn_fulfillable_qty": 98}]],
        # - - - - - - - - - -
        validation_alias="fba_storage_quantity_list",
    )
    afn_reserved_fc_transfers_qty: int = Field(
        description="FBA 待调仓库存件数。 [原字段 'reserved_fc_transfers']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="reserved_fc_transfers",
    )
    afn_reserved_fc_transfers_amt: float = Field(
        description="FBA 待调仓库存货值。 [原字段 'reserved_fc_transfers_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="reserved_fc_transfers_price",
    )
    afn_reserved_fc_processing_qty: int = Field(
        description="FBA 调仓中库存件数。 [原字段 'reserved_fc_processing']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="reserved_fc_processing",
    )
    afn_reserved_fc_processing_amt: float = Field(
        description="FBA 调仓中库存货值。 [原字段 'reserved_fc_processing_price']",
        examples=[163.05],
        # - - - - - - - - - -
        validation_alias="reserved_fc_processing_price",
    )
    afn_reserved_customer_order_qty: int = Field(
        description="FBA 待发货库存件数。 [原字段 'reserved_customerorders']",
        examples=[10],
        # - - - - - - - - - -
        validation_alias="reserved_customerorders",
    )
    afn_reserved_customer_order_amt: float = Field(
        description="FBA 待发货库存货值。 [原字段 'reserved_customerorders_price']",
        examples=[1630.5],
        # - - - - - - - - - -
        validation_alias="reserved_customerorders_price",
    )
    afn_reserved_qty: int = Field(
        description=(
            "领星返回的 FBA 预留库存总件数。对账时可参考 "
            "stock_available_qty - afn_fulfillable_qty - afn_reserved_fc_transfers_qty - afn_inbound_receiving_qty"
            "；该关系受领星可用库存配置影响，以接口返回的预留总量为准。 [原字段 'afn_reserved_quantity']"
        ),
        examples=[11],
        # - - - - - - - - - -
        validation_alias="afn_reserved_quantity",
    )
    afn_reserved_amt: float = Field(
        description="领星返回的 FBA 预留库存总货值。 [原字段 'afn_reserved_quantity_price']",
        examples=[1793.55],
        # - - - - - - - - - -
        validation_alias="afn_reserved_quantity_price",
    )
    afn_fulfillable_total_qty: int = Field(
        description=(
            "FBA 总可售件数，不是领星按配置计算的可用库存总件数。 "
            "afn_fulfillable_total_qty ≈ afn_fulfillable_qty + afn_reserved_fc_transfers_qty + afn_reserved_fc_processing_qty。 "
            "实际以领星返回为准。 [原字段 'total_fulfillable_quantity']"
        ),
        examples=[340],
        # - - - - - - - - - -
        validation_alias="total_fulfillable_quantity",
    )
    afn_unsellable_qty: int = Field(
        description="FBA 在库不可售库存件数。 [原字段 'afn_unsellable_quantity']",
        examples=[24],
        # - - - - - - - - - -
        validation_alias="afn_unsellable_quantity",
    )
    afn_unsellable_amt: float = Field(
        description="FBA 在库不可售库存货值。 [原字段 'afn_unsellable_quantity_price']",
        examples=[3913.2],
        # - - - - - - - - - -
        validation_alias="afn_unsellable_quantity_price",
    )
    afn_warehouse_damaged_qty: int = Field(
        description="FBA 仓库损坏件数。 [原字段 'warehouse_damaged_quantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="warehouse_damaged_quantity",
    )
    afn_customer_damaged_qty: int = Field(
        description="FBA 买家损坏件数。 [原字段 'customer_damaged_quantity']",
        examples=[11],
        # - - - - - - - - - -
        validation_alias="customer_damaged_quantity",
    )
    afn_carrier_damaged_qty: int = Field(
        description="FBA 承运商损坏件数。 [原字段 'carrier_damaged_quantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="carrier_damaged_quantity",
    )
    afn_distributor_damaged_qty: int = Field(
        description="FBA 经销商损坏件数。 [原字段 'distributor_damaged_quantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="distributor_damaged_quantity",
    )
    afn_defective_qty: int = Field(
        description="FBA 缺陷件数。 [原字段 'defective_quantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="defective_quantity",
    )
    afn_expired_qty: int = Field(
        description="FBA 过期件数。 [原字段 'expired_quantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="expired_quantity",
    )
    afn_inbound_working_qty: int = Field(
        description="FBA 计划入库库存件数。 [原字段 'afn_inbound_working_quantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="afn_inbound_working_quantity",
    )
    afn_inbound_working_amt: float = Field(
        description="FBA 计划入库库存货值。 [原字段 'afn_inbound_working_quantity_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="afn_inbound_working_quantity_price",
    )
    afn_inbound_shipped_qty: int = Field(
        description="FBA 在途库存件数。 [原字段 'afn_inbound_shipped_quantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="afn_inbound_shipped_quantity",
    )
    afn_inbound_shipped_amt: float = Field(
        description="FBA 在途库存货值。 [原字段 'afn_inbound_shipped_quantity_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="afn_inbound_shipped_quantity_price",
    )
    afn_actual_shipped_qty: int = Field(
        description="FBA 实际在途库存件数。 [原字段 'stock_up_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="stock_up_num",
    )
    afn_actual_shipped_amt: float = Field(
        description="FBA 实际在途库存货值。 [原字段 'stock_up_num_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="stock_up_num_price",
    )
    afn_inbound_receiving_qty: int = Field(
        description="FBA 入库接收中库存件数。 [原字段 'afn_inbound_receiving_quantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="afn_inbound_receiving_quantity",
    )
    afn_inbound_receiving_amt: float = Field(
        description="FBA 入库接收中库存货值。 [原字段 'afn_inbound_receiving_quantity_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="afn_inbound_receiving_quantity_price",
    )
    afn_researching_qty: int = Field(
        description="FBA 调查中库存件数。 [原字段 'afn_researching_quantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="afn_researching_quantity",
    )
    afn_researching_amt: float = Field(
        description="FBA 调查中库存货值。 [原字段 'afn_researching_quantity_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="afn_researching_quantity_price",
    )
    mfn_fulfillable_qty: int = Field(
        description="FBM 可售库存件数。 [原字段 'quantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="quantity",
    )
    mfn_fulfillable_amt: float = Field(
        description="FBM 可售库存货值。 [原字段 'quantity_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="quantity_price",
    )
    stock_total_qty: int = Field(
        description="总库存件数。 [原字段 'total']",
        examples=[350],
        # - - - - - - - - - -
        validation_alias="total",
    )
    stock_total_amt: float = Field(
        description="总库存货值。 [原字段 'total_price']",
        examples=[57067.5],
        # - - - - - - - - - -
        validation_alias="total_price",
    )
    stock_available_qty: int = Field(
        description="按领星可用库存配置返回的总件数。 [原字段 'available_total']",
        examples=[350],
        # - - - - - - - - - -
        validation_alias="available_total",
    )
    stock_available_amt: float = Field(
        description="按领星可用库存配置返回的总货值。 [原字段 'available_total_price']",
        examples=[57067.5],
        # - - - - - - - - - -
        validation_alias="available_total_price",
    )
    purchase_unit_cost: float = Field(
        description="单位采购成本。 [原字段 'cg_price']",
        examples=[163.05],
        # - - - - - - - - - -
        validation_alias="cg_price",
    )
    first_mile_unit_cost: float = Field(
        description="单位头程成本。 [原字段 'cg_transport_costs']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="cg_transport_costs",
    )
    age_0d_to_30d_qty: int = Field(
        description="库龄 0–30 天的库存件数。 [原字段 'inv_age_0_to_30_days']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="inv_age_0_to_30_days",
    )
    age_0d_to_30d_amt: float = Field(
        description="库龄 0–30 天的库存货值。 [原字段 'inv_age_0_to_30_price']",
        examples=[163.05],
        # - - - - - - - - - -
        validation_alias="inv_age_0_to_30_price",
    )
    age_31d_to_60d_qty: int = Field(
        description="库龄 31–60 天的库存件数。 [原字段 'inv_age_31_to_60_days']",
        examples=[5],
        # - - - - - - - - - -
        validation_alias="inv_age_31_to_60_days",
    )
    age_31d_to_60d_amt: float = Field(
        description="库龄 31–60 天的库存货值。 [原字段 'inv_age_31_to_60_price']",
        examples=[815.25],
        # - - - - - - - - - -
        validation_alias="inv_age_31_to_60_price",
    )
    age_61d_to_90d_qty: int = Field(
        description="库龄 61–90 天的库存件数。 [原字段 'inv_age_61_to_90_days']",
        examples=[2],
        # - - - - - - - - - -
        validation_alias="inv_age_61_to_90_days",
    )
    age_61d_to_90d_amt: float = Field(
        description="库龄 61–90 天的库存货值。 [原字段 'inv_age_61_to_90_price']",
        examples=[326.1],
        # - - - - - - - - - -
        validation_alias="inv_age_61_to_90_price",
    )
    age_91d_to_180d_qty: int = Field(
        description="库龄 91–180 天的库存件数。 [原字段 'inv_age_91_to_180_days']",
        examples=[358],
        # - - - - - - - - - -
        validation_alias="inv_age_91_to_180_days",
    )
    age_91d_to_180d_amt: float = Field(
        description="库龄 91–180 天的库存货值。 [原字段 'inv_age_91_to_180_price']",
        examples=[58371.9],
        # - - - - - - - - - -
        validation_alias="inv_age_91_to_180_price",
    )
    age_181d_to_270d_qty: int = Field(
        description="库龄 181–270 天的库存件数。 [原字段 'inv_age_181_to_270_days']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inv_age_181_to_270_days",
    )
    age_181d_to_270d_amt: float = Field(
        description="库龄 181–270 天的库存货值。 [原字段 'inv_age_181_to_270_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="inv_age_181_to_270_price",
    )
    age_271d_to_330d_qty: int = Field(
        description="库龄 271–330 天的库存件数。 [原字段 'inv_age_271_to_330_days']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inv_age_271_to_330_days",
    )
    age_271d_to_330d_amt: float = Field(
        description="库龄 271–330 天的库存货值。 [原字段 'inv_age_271_to_330_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="inv_age_271_to_330_price",
    )
    age_331d_to_365d_qty: int = Field(
        description="库龄 331–365 天的库存件数。 [原字段 'inv_age_331_to_365_days']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inv_age_331_to_365_days",
    )
    age_331d_to_365d_amt: float = Field(
        description="库龄 331–365 天的库存货值。 [原字段 'inv_age_331_to_365_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="inv_age_331_to_365_price",
    )
    age_365d_plus_qty: int = Field(
        description="库龄 365 天以上的库存件数。 [原字段 'inv_age_365_plus_days']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inv_age_365_plus_days",
    )
    age_365d_plus_amt: float = Field(
        description="库龄 365 天以上的库存货值。 [原字段 'inv_age_365_plus_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="inv_age_365_plus_price",
    )
    age_0d_to_90d_qty: int = Field(
        description=(
            "库龄 0–90 天的库存件数。 "
            "age_0d_to_90d_qty = age_0d_to_30d_qty + age_31d_to_60d_qty + age_61d_to_90d_qty。"
            " [原字段 'inv_age_0_to_90_days']"
        ),
        examples=[8],
        # - - - - - - - - - -
        validation_alias="inv_age_0_to_90_days",
    )
    age_0d_to_90d_amt: float = Field(
        description=(
            "库龄 0–90 天的库存货值。 "
            "age_0d_to_90d_amt ≈ age_0d_to_30d_amt + age_31d_to_60d_amt + age_61d_to_90d_amt。 "
            "实际以领星返回为准。 [原字段 'inv_age_0_to_90_price']"
        ),
        examples=[1304.4],
        # - - - - - - - - - -
        validation_alias="inv_age_0_to_90_price",
    )
    age_271d_to_365d_qty: int = Field(
        description=(
            "库龄 271–365 天的库存件数。 "
            "age_271d_to_365d_qty ≈ age_271d_to_330d_qty + age_331d_to_365d_qty。 "
            "实际以领星返回为准。 [原字段 'inv_age_271_to_365_days']"
        ),
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inv_age_271_to_365_days",
    )
    age_271d_to_365d_amt: float = Field(
        description=(
            "库龄 271–365 天的库存货值。 "
            "age_271d_to_365d_amt ≈ age_271d_to_330d_amt + age_331d_to_365d_amt。 "
            "实际以领星返回为准。 [原字段 'inv_age_271_to_365_price']"
        ),
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="inv_age_271_to_365_price",
    )
    sell_through_rate: float = Field(
        description="库存售出率。 [原字段 'sell_through']",
        examples=[0.39],
        # - - - - - - - - - -
        validation_alias="sell_through",
    )
    historical_days_of_supply: float = Field(
        description="历史供货天数。",
        examples=[157.4],
    )
    historical_days_of_supply_amt: float = Field(
        description="领星单独返回的历史供货天数对应值，不作为独立货值使用。 [原字段 'historical_days_of_supply_price']",
        examples=[157.4],
        # - - - - - - - - - -
        validation_alias="historical_days_of_supply_price",
    )
    inventory_health_status: str = Field(
        description="亚马逊预测的库存健康状态。 [原字段 'fba_inventory_level_health_status']",
        examples=["良好"],
        # - - - - - - - - - -
        validation_alias="fba_inventory_level_health_status",
    )
    inventory_low_level_fee_status: str = Field(
        description="亚马逊低库存水平费收费情况。 [原字段 'low_inventory_level_fee_applied']",
        examples=["本周未收"],
        # - - - - - - - - - -
        validation_alias="low_inventory_level_fee_applied",
    )
    estimated_30d_storage_fee: float = Field(
        description="未来 30 天预计仓储费。 [原字段 'estimated_storage_cost_next_month']",
        examples=[7.17],
        # - - - - - - - - - -
        validation_alias="estimated_storage_cost_next_month",
    )
    estimated_excess_qty: float = Field(
        description="亚马逊预估的冗余商品数量。 [原字段 'estimated_excess_quantity']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="estimated_excess_quantity",
    )
    recommended_minimum_qty: float = Field(
        description="亚马逊建议的最低库存量。 [原字段 'fba_minimum_inventory_level']",
        examples=[111.0],
        # - - - - - - - - - -
        validation_alias="fba_minimum_inventory_level",
    )
    recommended_action: str = Field(
        description="亚马逊建议的操作。",
        examples=["No Excess Inventory"],
    )


class FbaInventoryDetails(ResponseV1):
    """FBA库存明细信息"""

    data: list[FbaInventoryDetailItem] = Field(
        description="查询到的 FBA 库存明细列表。",
        examples=[
            [
                {
                    "warehouse_name": "示例仓库03",
                    "storage_type": "标准",
                    "sid": 0,
                    "seller_names_label": "示例店铺02,示例店铺04,示例店铺08,示例店铺03,示例店铺01",
                    "asin": "B0EX000002",
                    "parent_asin": "B0EX000002",
                    "parent_asins": [],
                    "msku": "EXAMPLE-SKU-003",
                    "lsku": "EXAMPLE-SKU-003",
                    "fnsku": "X0EX000002",
                    "product_name": "示例商品02",
                    "category_id": 0,
                    "category_name": "",
                    "brand_id": 9702,
                    "brand_name": "示例品牌02",
                    "thumbnail_url": "https://images.example.invalid/fba-v2/002.jpg",
                    "operator_names": ["示例负责人02"],
                    "fulfillment_channel": "AMAZON_EU",
                    "stock_share_type": 2,
                    "afn_fulfillable_qty": 339,
                    "afn_fulfillable_amt": 55273.95,
                    "afn_fulfillable_locals": [
                        {"sid": 9503, "seller_name": "示例店铺01", "afn_fulfillable_qty": 98},
                    ],
                    "afn_reserved_fc_transfers_qty": 0,
                    "afn_reserved_fc_transfers_amt": 0.0,
                    "afn_reserved_fc_processing_qty": 1,
                    "afn_reserved_fc_processing_amt": 163.05,
                    "afn_reserved_customer_order_qty": 10,
                    "afn_reserved_customer_order_amt": 1630.5,
                    "afn_reserved_qty": 11,
                    "afn_reserved_amt": 1793.55,
                    "afn_fulfillable_total_qty": 340,
                    "afn_unsellable_qty": 24,
                    "afn_unsellable_amt": 3913.2,
                    "afn_warehouse_damaged_qty": 0,
                    "afn_customer_damaged_qty": 11,
                    "afn_carrier_damaged_qty": 0,
                    "afn_distributor_damaged_qty": 0,
                    "afn_defective_qty": 0,
                    "afn_expired_qty": 0,
                    "afn_inbound_working_qty": 0,
                    "afn_inbound_working_amt": 0.0,
                    "afn_inbound_shipped_qty": 0,
                    "afn_inbound_shipped_amt": 0.0,
                    "afn_actual_shipped_qty": 0,
                    "afn_actual_shipped_amt": 0.0,
                    "afn_inbound_receiving_qty": 0,
                    "afn_inbound_receiving_amt": 0.0,
                    "afn_researching_qty": 0,
                    "afn_researching_amt": 0.0,
                    "mfn_fulfillable_qty": 0,
                    "mfn_fulfillable_amt": 0.0,
                    "stock_total_qty": 350,
                    "stock_total_amt": 57067.5,
                    "stock_available_qty": 350,
                    "stock_available_amt": 57067.5,
                    "purchase_unit_cost": 163.05,
                    "first_mile_unit_cost": 0.0,
                    "age_0d_to_30d_qty": 1,
                    "age_0d_to_30d_amt": 163.05,
                    "age_31d_to_60d_qty": 5,
                    "age_31d_to_60d_amt": 815.25,
                    "age_61d_to_90d_qty": 2,
                    "age_61d_to_90d_amt": 326.1,
                    "age_91d_to_180d_qty": 358,
                    "age_91d_to_180d_amt": 58371.9,
                    "age_181d_to_270d_qty": 0,
                    "age_181d_to_270d_amt": 0.0,
                    "age_271d_to_330d_qty": 0,
                    "age_271d_to_330d_amt": 0.0,
                    "age_331d_to_365d_qty": 0,
                    "age_331d_to_365d_amt": 0.0,
                    "age_365d_plus_qty": 0,
                    "age_365d_plus_amt": 0.0,
                    "age_0d_to_90d_qty": 8,
                    "age_0d_to_90d_amt": 1304.4,
                    "age_271d_to_365d_qty": 0,
                    "age_271d_to_365d_amt": 0.0,
                    "sell_through_rate": 0.39,
                    "historical_days_of_supply": 157.4,
                    "historical_days_of_supply_amt": 157.4,
                    "inventory_health_status": "",
                    "inventory_low_level_fee_status": "本周未收",
                    "estimated_30d_storage_fee": 7.17,
                    "estimated_excess_qty": 0.0,
                    "recommended_minimum_qty": 111.0,
                    "recommended_action": "No Excess Inventory",
                },
            ],
        ],
    )


# . AWD Inventory --------------------------------------------------------------------------------------------------------------
class AwdInventoryItem(BaseModel):
    """AWD库存产品信息"""

    warehouse_name: str = Field(
        description="AWD 仓库名称。 [原字段 'wname']",
        examples=["示例 AWD 仓01"],
        # - - - - - - - - - -
        validation_alias="wname",
    )
    mid: int = Field(
        description="领星亚马逊站点 ID。",
        examples=[1],
    )
    country: str = Field(
        description="站点所在国家名称。 [原字段 'nation']",
        examples=["美国"],
        # - - - - - - - - - -
        validation_alias="nation",
    )
    sid: int = Field(
        description="领星店铺 ID。",
        examples=[9801],
    )
    seller_name: str = Field(
        description="领星店铺名称。",
        examples=["示例店铺01"],
    )
    asin: str = Field(
        description="商品 ASIN。",
        examples=["B0AW000001"],
    )
    parent_asin: str = Field(
        description="商品父 ASIN。",
        examples=["B0AW000002"],
    )
    asin_url: str = Field(
        description="商品 ASIN 页面链接。",
        examples=["https://catalog.example.invalid/dp/B0AW000001"],
    )
    msku: str = Field(
        description="亚马逊卖家 SKU。 [原字段 'seller_sku']",
        examples=["AWD-SKU-001"],
        # - - - - - - - - - -
        validation_alias="seller_sku",
    )
    fnsku: str = Field(
        description="亚马逊 FNSKU。",
        examples=["X0AW000001"],
    )
    lsku_id: int = Field(
        description="领星本地商品 ID。 [原字段 'product_id']",
        examples=[7901],
        # - - - - - - - - - -
        validation_alias="product_id",
    )
    lsku: StrOrNone2Blank = Field(
        description="领星本地 SKU，可为空字符串。 [原字段 'sku']",
        examples=["AWD-SKU-001"],
        # - - - - - - - - - -
        validation_alias="sku",
    )
    spu: str = Field(
        description="领星 SPU 编码。",
        examples=[""],
    )
    spu_name: str = Field(
        description="领星 SPU 款名。",
        examples=[""],
    )
    product_name: StrOrNone2Blank = Field(
        description="领星商品名称，可为空字符串。",
        examples=["示例商品01"],
    )
    category_id: int = Field(
        description="商品分类 ID。 [原字段 'cid']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="cid",
    )
    category_name: str = Field(
        description="商品分类名称。 [原字段 'category_text']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="category_text",
    )
    category_level1: str = Field(
        description="商品一级分类名称。",
        examples=[""],
    )
    category_level2: str = Field(
        description="商品二级分类名称。",
        examples=[""],
    )
    category_level3: str = Field(
        description="商品三级分类名称。",
        examples=[""],
    )
    categories: list = Field(
        description="商品分类列表。 [原字段 'category_Arr']",
        examples=[[]],
        # - - - - - - - - - -
        validation_alias="category_Arr",
    )
    brand_id: int = Field(
        description="商品品牌 ID。 [原字段 'bid']",
        examples=[7701],
        # - - - - - - - - - -
        validation_alias="bid",
    )
    brand_name: str = Field(
        description="商品品牌名称。 [原字段 'product_brand_text']",
        examples=["示例品牌01"],
        # - - - - - - - - - -
        validation_alias="product_brand_text",
    )
    image_url: str = Field(
        description="商品原图链接。 [原字段 'pic_url']",
        examples=["https://images.example.invalid/awd/001.jpg"],
        # - - - - - - - - - -
        validation_alias="pic_url",
    )
    thumbnail_url: str = Field(
        description="商品缩略图链接。 [原字段 'small_image_url']",
        examples=["https://images.example.invalid/awd/001.jpg"],
        # - - - - - - - - - -
        validation_alias="small_image_url",
    )
    spu_attributes: list[base_schema.SpuProductAttribute] = Field(
        description="该库存记录对应的 SPU 商品属性列表，每项包含属性 ID、名称和值。 [原字段 'attribute']",
        examples=[[]],
        # - - - - - - - - - -
        validation_alias="attribute",
    )
    operator_names: list = Field(
        description="ASIN 负责人名称列表。 [原字段 'asin_principal_list']",
        examples=[["示例负责人01"]],
        # - - - - - - - - - -
        validation_alias="asin_principal_list",
    )
    awd_distributable_qty: int = Field(
        description="AWD 仓内可分发库存件数。 [原字段 'available_distributable_quantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="available_distributable_quantity",
    )
    awd_distributable_amt: float = Field(
        description="AWD 仓内可分发库存货值。 [原字段 'available_distributable_quantity_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="available_distributable_quantity_price",
    )
    awd_reserved_distributable_qty: int = Field(
        description="AWD 仓内已预留待发库存件数。 [原字段 'reserved_distributable_quantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="reserved_distributable_quantity",
    )
    awd_reserved_distributable_amt: float = Field(
        description="AWD 仓内已预留待发库存货值。 [原字段 'reserved_distributable_quantity_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="reserved_distributable_quantity_price",
    )
    awd_warehouse_qty: int = Field(
        description=(
            "AWD 仓内总件数，含可分发和已预留待发的库存，不含在途。"
            "awd_warehouse_qty ≈ awd_distributable_qty + awd_reserved_distributable_qty。"
            "以领星返回为准。 [原字段 'total_onhand_quantity']"
        ),
        examples=[0],
        # - - - - - - - - - -
        validation_alias="total_onhand_quantity",
    )
    awd_warehouse_amt: float = Field(
        description="AWD 仓内库存总货值，含可分发和已预留待发的库存货值，不含在途。 [原字段 'total_onhand_quantity_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="total_onhand_quantity_price",
    )
    awd_inbound_shipped_qty: int = Field(
        description="发往 AWD 的标发在途库存件数。 [原字段 'awd_quantity_shipped']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="awd_quantity_shipped",
    )
    awd_inbound_shipped_amt: float = Field(
        description="发往 AWD 的标发在途库存货值。 [原字段 'awd_quantity_shipped_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="awd_quantity_shipped_price",
    )
    awd_actual_shipped_qty: int = Field(
        description="发往 AWD 的实际在途库存件数。 [原字段 'awd_actual_quantity_shipped']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="awd_actual_quantity_shipped",
    )
    awd_actual_shipped_amt: float = Field(
        description="发往 AWD 的实际在途库存货值。 [原字段 'awd_actual_quantity_shipped_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="awd_actual_quantity_shipped_price",
    )
    awd_to_fba_in_transit_qty: int = Field(
        description="从 AWD 补货到 FBA 的在途库存件数，不含发往其他目的地的货。 [原字段 'awd_to_fba_quantity_shipped']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="awd_to_fba_quantity_shipped",
    )
    awd_to_fba_in_transit_amt: float = Field(
        description="从 AWD 补货到 FBA 的在途库存货值，不含发往其他目的地的货。 [原字段 'awd_to_fba_quantity_shipped_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="awd_to_fba_quantity_shipped_price",
    )


class AwdInventory(ResponseV1, FlattenDataList):
    """AWD库存信息"""

    data: list[AwdInventoryItem] = Field(
        description="查询到的 AWD 库存明细列表。",
        examples=[
            [
                {
                    "warehouse_name": "示例 AWD 仓01",
                    "mid": 1,
                    "country": "美国",
                    "sid": 9801,
                    "seller_name": "示例店铺01",
                    "asin": "B0AW000001",
                    "parent_asin": "B0AW000002",
                    "asin_url": "https://catalog.example.invalid/dp/B0AW000001",
                    "msku": "AWD-SKU-001",
                    "fnsku": "X0AW000001",
                    "lsku_id": 7901,
                    "lsku": "AWD-SKU-001",
                    "spu": "",
                    "spu_name": "",
                    "product_name": "示例商品01",
                    "category_id": 0,
                    "category_name": "",
                    "category_level1": "",
                    "category_level2": "",
                    "category_level3": "",
                    "categories": [],
                    "brand_id": 7701,
                    "brand_name": "示例品牌01",
                    "image_url": "https://images.example.invalid/awd/001.jpg",
                    "thumbnail_url": "https://images.example.invalid/awd/001.jpg",
                    "spu_attributes": [],
                    "operator_names": ["示例负责人01"],
                    "awd_distributable_qty": 0,
                    "awd_distributable_amt": 0.0,
                    "awd_reserved_distributable_qty": 0,
                    "awd_reserved_distributable_amt": 0.0,
                    "awd_warehouse_qty": 0,
                    "awd_warehouse_amt": 0.0,
                    "awd_inbound_shipped_qty": 0,
                    "awd_inbound_shipped_amt": 0.0,
                    "awd_actual_shipped_qty": 0,
                    "awd_actual_shipped_amt": 0.0,
                    "awd_to_fba_in_transit_qty": 0,
                    "awd_to_fba_in_transit_amt": 0.0,
                },
            ],
        ],
    )


# . Seller Inventory -----------------------------------------------------------------------------------------------------------
class ThirdPartyInventoryComparisonSku(BaseModel):
    """海外仓库存对比中的第三方 SKU 明细。"""

    third_party_sku: str = Field(
        description="第三方海外仓系统中的 SKU。 [原字段 'third_sku']",
        examples=['DEMO-THIRD-SKU-0001'],
        # - - - - - - - - - -
        validation_alias="third_sku",
    )
    third_party_product_name: str = Field(
        description="第三方海外仓系统中的商品名称。 [原字段 'third_name']",
        examples=['示例三方商品0001'],
        # - - - - - - - - - -
        validation_alias="third_name",
    )
    pairing_multiplier: int = Field(
        description="该第三方 SKU 的配对换算倍数。 [原字段 'match_num']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="match_num",
    )
    reported_qty: int = Field(
        description="该第三方 SKU 在当前库存类别的上报数量，尚未按配对关系换算。 [原字段 'third_value']",
        examples=[200],
        # - - - - - - - - - -
        validation_alias="third_value",
    )
    converted_qty: int = Field(
        description="该第三方 SKU 在当前库存类别按配对关系换算后的数量；按配对关系换算：converted_qty = reported_qty × pairing_multiplier；若按箱库存和非箱库存拆分，可能有 converted_qty ≈ boxed_equivalent_qty + nonbox_equivalent_qty，以接口返回数量为准。 [原字段 'third_total_value']",
        examples=[200],
        # - - - - - - - - - -
        validation_alias="third_total_value",
    )
    boxed_equivalent_qty: int = Field(
        description="该第三方 SKU 箱库存部分的换算量，不是实际箱数。 [原字段 'box_third']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="box_third",
    )
    nonbox_equivalent_qty: int = Field(
        description="该第三方 SKU 非箱库存部分的换算量。 [原字段 'product_third']",
        examples=[200],
        # - - - - - - - - - -
        validation_alias="product_third",
    )


class ThirdPartyInventoryComparison(BaseModel):
    """同一库存类别的领星与第三方海外仓账面对比。"""

    comparison_type: str = Field(
        description="对比的库存类别文本，例如可用量、调拨在途或锁定量。 [原字段 'name']",
        examples=['锁定量'],
        # - - - - - - - - - -
        validation_alias="name",
    )
    erp_qty: int = Field(
        description="领星系统中该库存类别的账面数量，不指本地仓库存。 [原字段 'local']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="local",
    )
    third_party_qty: int = Field(
        description="第三方海外仓在该库存类别的账面数量，以领星返回为准。 [原字段 'third']",
        examples=[200],
        # - - - - - - - - - -
        validation_alias="third",
    )
    diff_qty: int = Field(
        description="该库存类别下 ERP 账面量与第三方仓账面量的有符号差异：diff_qty = erp_qty - third_party_qty。 [原字段 'diff']",
        examples=[-200],
        # - - - - - - - - - -
        validation_alias="diff",
    )
    is_box_sync_enabled: bool = Field(
        description="是否同步箱库存，不表示某一次同步已完成。 [原字段 'support_box']",
        examples=[False],
        # - - - - - - - - - -
        validation_alias="support_box",
    )
    boxed_equivalent_qty: int = Field(
        description="该类别下第三方仓箱库存部分的换算量，不是实际箱数。 [原字段 'box_third']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="box_third",
    )
    nonbox_equivalent_qty: int = Field(
        description="该类别下第三方仓非箱库存部分的换算量。 [原字段 'product_third']",
        examples=[200],
        # - - - - - - - - - -
        validation_alias="product_third",
    )
    compared_skus: list[ThirdPartyInventoryComparisonSku] = Field(
        description="参与该类别对比的第三方 SKU 明细对象列表，每项含配对和库存数量信息；无明细时为空列表。 [原字段 'children']",
        examples=[[{'third_party_sku': 'DEMO-THIRD-SKU-0001',
           'third_party_product_name': '示例三方商品0001',
           'pairing_multiplier': 1,
           'reported_qty': 200,
           'converted_qty': 200,
           'boxed_equivalent_qty': 0,
           'nonbox_equivalent_qty': 200}]],
        # - - - - - - - - - -
        validation_alias="children",
    )


class ThirdPartyInventory(BaseModel):
    """第三方海外仓库存汇总及接口返回的对比明细。"""

    fulfillable_qty: IntOrNone2Zero = Field(
        description="第三方海外仓的商品可用库存数量。 [原字段 'qty_sellable']",
        examples=[0],
        # - - - - - - - - - -
        default=0,
        validation_alias="qty_sellable",
    )
    pending_qty: IntOrNone2Zero = Field(
        description="第三方海外仓的商品待上架库存数量。 [原字段 'qty_pending']",
        examples=[0],
        # - - - - - - - - - -
        default=0,
        validation_alias="qty_pending",
    )
    reserved_qty: IntOrNone2Zero = Field(
        description="第三方海外仓的商品锁定库存数量。 [原字段 'qty_reserved']",
        examples=[200],
        # - - - - - - - - - -
        default=0,
        validation_alias="qty_reserved",
    )
    in_transit_qty: IntOrNone2Zero = Field(
        description="第三方海外仓的商品备货在途库存数量。 [原字段 'qty_onway']",
        examples=[0],
        # - - - - - - - - - -
        default=0,
        validation_alias="qty_onway",
    )
    box_fulfillable_qty: IntOrNone2Zero = Field(
        description="第三方海外仓外箱口径下的可用库存数量。 [原字段 'box_qty_sellable']",
        examples=[0],
        # - - - - - - - - - -
        default=0,
        validation_alias="box_qty_sellable",
    )
    box_pending_qty: IntOrNone2Zero = Field(
        description="第三方海外仓外箱口径下的待上架库存数量。 [原字段 'box_qty_pending']",
        examples=[0],
        # - - - - - - - - - -
        default=0,
        validation_alias="box_qty_pending",
    )
    box_reserved_qty: IntOrNone2Zero = Field(
        description="第三方海外仓外箱口径下的锁定库存数量。 [原字段 'box_qty_reserved']",
        examples=[0],
        # - - - - - - - - - -
        default=0,
        validation_alias="box_qty_reserved",
    )
    box_in_transit_qty: IntOrNone2Zero = Field(
        description="第三方海外仓外箱口径下的备货在途库存数量。 [原字段 'box_qty_onway']",
        examples=[0],
        # - - - - - - - - - -
        default=0,
        validation_alias="box_qty_onway",
    )

    inventory_comparisons: list[ThirdPartyInventoryComparison] = Field(
        description="按库存类别列出领星与第三方海外仓的账面对比，没有对比明细时为空列表。 [原字段 'third_inventory_data']",
        examples=[[{'comparison_type': '可用量',
           'erp_qty': 0,
           'third_party_qty': 0,
           'diff_qty': 0,
           'is_box_sync_enabled': False,
           'boxed_equivalent_qty': 0,
           'nonbox_equivalent_qty': 0,
           'compared_skus': [{'third_party_sku': 'DEMO-THIRD-SKU-0001',
                              'third_party_product_name': '示例三方商品0001',
                              'pairing_multiplier': 1,
                              'reported_qty': 0,
                              'converted_qty': 0,
                              'boxed_equivalent_qty': 0,
                              'nonbox_equivalent_qty': 0}]}]],
        # - - - - - - - - - -
        default_factory=list,
        validation_alias="third_inventory_data",
    )


class SellerInventoryItemAge(BaseModel):
    """卖家(本地/海外)仓库库存产品库龄信息"""

    age_range: str = Field(
        description="库存的库龄区间，以文本表示。 [原字段 'name']",
        examples=['0-15天库龄'],
        # - - - - - - - - - -
        validation_alias="name",
    )
    age_range_qty: int = Field(
        description="落在该库龄区间内的库存件数。 [原字段 'qty']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="qty",
    )


class SellerInventoryItem(BaseModel):
    """卖家(本地/海外)仓库库存产品信息"""

    # 仓库和商品
    warehouse_id: int = Field(
        description="领星仓库 ID。 [原字段 'wid']",
        examples=[880002],
        # - - - - - - - - - -
        validation_alias="wid",
    )
    sid: int = Field(
        description="该库存记录对应的领星店铺 ID。 [原字段 'seller_id']",
        examples=[890005],
        # - - - - - - - - - -
        validation_alias="seller_id",
    )
    lsku_id: int = Field(
        description="领星本地商品 ID。 [原字段 'product_id']",
        examples=[870012],
        # - - - - - - - - - -
        validation_alias="product_id",
    )
    lsku: str = Field(
        description="领星本地商品 SKU。 [原字段 'sku']",
        examples=['DEMO-LX-SKU-0012'],
        # - - - - - - - - - -
        validation_alias="sku",
    )
    fnsku: str = Field(
        description="亚马逊 FNSKU，不是领星本地商品 SKU。",
        examples=['X0SI000012'],
    )

    # 实际库存
    fulfillable_qty: int = Field(
        description="当前可用库存件数。 [原字段 'product_valid_num']",
        examples=[100],
        # - - - - - - - - - -
        validation_alias="product_valid_num",
    )
    fulfillable_reserved_qty: int = Field(
        description="可用库存口径下的锁定件数。 [原字段 'good_lock_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="good_lock_num",
    )
    unsellable_qty: int = Field(
        description="次品库存件数，不包括其他暂不可售库存。 [原字段 'product_bad_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="product_bad_num",
    )
    unsellable_reserved_qty: int = Field(
        description="次品库存口径下的锁定件数。 [原字段 'bad_lock_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="bad_lock_num",
    )
    pending_qc_qty: int = Field(
        description="待质检库存件数；开启上架管理后，也包含待上架库存。 [原字段 'product_qc_num']",
        examples=[500],
        # - - - - - - - - - -
        validation_alias="product_qc_num",
    )
    locked_qty: int = Field(
        description="领星返回的库存锁定件数，不限定为加工预留。 [原字段 'product_lock_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="product_lock_num",
    )
    total_qty: int = Field(
        description="该记录的实际在库总件数，不含待到货或调拨在途；计算口径：total_qty = fulfillable_qty + unsellable_qty + pending_qc_qty + locked_qty。 [原字段 'product_total']",
        examples=[100],
        # - - - - - - - - - -
        validation_alias="product_total",
    )
    box_fulfillable_qty: float = Field(
        description="领星返回的外箱可用库存数量。 [原字段 'available_inventory_box_qty']",
        examples=[213.0],
        # - - - - - - - - - -
        validation_alias="available_inventory_box_qty",
    )

    # 期望可用与待配货
    expected_fulfillable_qty: int = Field(
        description="领星返回的期望可用件数，不是当前实际可用量。 [原字段 'expect_valid_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="expect_valid_num",
    )
    fba_pending_allocation_qty: int = Field(
        description="发往 FBA 的发货单中尚待分配库存的商品件数，不是待发货或在途数量。 [原字段 'storage_distribute_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="storage_distribute_num",
    )

    # 到货与在途
    pending_arrival_qty: int = Field(
        description="当前待到货的商品件数。 [原字段 'quantity_receive']",
        examples=[100],
        # - - - - - - - - - -
        validation_alias="quantity_receive",
    )
    expected_pending_arrival_qty: int = Field(
        description="领星返回的期望待到货件数，与当前待到货量分列。 [原字段 'expect_pending_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="expect_pending_num",
    )
    transfer_in_transit_qty: int = Field(
        description="当前调拨在途的商品件数。 [原字段 'product_onway']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="product_onway",
    )
    transit_first_leg_fee: float = Field(
        description="调拨在途的头程成本，不是单位头程成本。 [原字段 'transit_head_cost']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="transit_head_cost",
    )

    # 成本
    purchase_unit_cost: FloatOrNone2Zero = Field(
        description="商品的单位采购成本。 [原字段 'purchase_price']",
        examples=[133.62],
        # - - - - - - - - - -
        validation_alias="purchase_price",
    )
    inventory_unit_fee: FloatOrNone2Zero = Field(
        description="计入库存成本的每件商品费用，与采购单价和单位头程分列。 [原字段 'price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="price",
    )
    first_mile_unit_cost: FloatOrNone2Zero = Field(
        description="商品的单位头程成本。 [原字段 'head_stock_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="head_stock_price",
    )
    stock_unit_cost: FloatOrNone2Zero = Field(
        description="该记录的单位库存成本；可能的成本拆分：stock_unit_cost ≈ purchase_unit_cost + inventory_unit_fee + first_mile_unit_cost，以接口返回金额为准。 [原字段 'stock_cost']",
        examples=[133.62],
        # - - - - - - - - - -
        validation_alias="stock_cost",
    )
    stock_total_cost: FloatOrNone2Zero = Field(
        description="该库存记录的库存总成本金额；可按件数和单位成本估算：stock_total_cost ≈ total_qty × stock_unit_cost，以接口返回金额为准。 [原字段 'stock_cost_total']",
        examples=[13362.0],
        # - - - - - - - - - -
        validation_alias="stock_cost_total",
    )

    # 库龄
    age_avg_days: int = Field(
        description="领星返回的平均库龄，单位为天。 [原字段 'average_age']",
        examples=[843],
        # - - - - - - - - - -
        validation_alias="average_age",
    )
    age_buckets: list[SellerInventoryItemAge] = Field(
        description="按库龄区间列出的库存件数。 [原字段 'stock_age_list']",
        examples=[[{'age_range': '0-15天库龄', 'age_range_qty': 0}]],
        # - - - - - - - - - -
        validation_alias="stock_age_list",
    )

    # 第三方仓库存
    third_party_inventory: ThirdPartyInventory = Field(
        description="第三方海外仓的库存汇总及对比明细，不作为额外库存计入 ERP 在库总量。 [原字段 'third_inventory']",
        examples=[{'fulfillable_qty': 0,
          'pending_qty': 0,
          'reserved_qty': 200,
          'in_transit_qty': 0,
          'box_fulfillable_qty': 0,
          'box_pending_qty': 0,
          'box_reserved_qty': 0,
          'box_in_transit_qty': 0,
          'inventory_comparisons': [{'comparison_type': '可用量',
                                     'erp_qty': 0,
                                     'third_party_qty': 0,
                                     'diff_qty': 0,
                                     'is_box_sync_enabled': False,
                                     'boxed_equivalent_qty': 0,
                                     'nonbox_equivalent_qty': 0,
                                     'compared_skus': [{'third_party_sku': 'DEMO-THIRD-SKU-0001',
                                                        'third_party_product_name': '示例三方商品0001',
                                                        'pairing_multiplier': 1,
                                                        'reported_qty': 0,
                                                        'converted_qty': 0,
                                                        'boxed_equivalent_qty': 0,
                                                        'nonbox_equivalent_qty': 0}]}]}],
        # - - - - - - - - - -
        validation_alias="third_inventory",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("third_party_inventory", mode="before")
    @classmethod
    def _validate_third_party_inventory(cls, v: object) -> object:
        # 空海外仓对象沿用共享模型的汇总和对比列表默认值。
        return {} if not v else v


class SellerInventory(ResponseV1):
    """卖家(本地/海外)仓库库存信息"""

    data: list[SellerInventoryItem] = Field(
        description="本页的库存明细列表。",
        examples=[[{'warehouse_id': 880002,
           'sid': 890005,
           'lsku_id': 870012,
           'lsku': 'DEMO-LX-SKU-0012',
           'fnsku': 'X0SI000012',
           'fulfillable_qty': 0,
           'fulfillable_reserved_qty': 0,
           'unsellable_qty': 0,
           'unsellable_reserved_qty': 0,
           'pending_qc_qty': 0,
           'locked_qty': 0,
           'total_qty': 0,
           'box_fulfillable_qty': 0.0,
           'expected_fulfillable_qty': 0,
           'fba_pending_allocation_qty': 0,
           'pending_arrival_qty': 0,
           'expected_pending_arrival_qty': 0,
           'transfer_in_transit_qty': 0,
           'transit_first_leg_fee': 0.0,
           'purchase_unit_cost': 0.0,
           'inventory_unit_fee': 0.0,
           'first_mile_unit_cost': 0.0,
           'stock_unit_cost': 0.0,
           'stock_total_cost': 0.0,
           'age_avg_days': 0,
           'age_buckets': [{'age_range': '0-15天库龄', 'age_range_qty': 0}],
           'third_party_inventory': {'fulfillable_qty': 0,
                                     'pending_qty': 0,
                                     'reserved_qty': 200,
                                     'in_transit_qty': 0,
                                     'box_fulfillable_qty': 0,
                                     'box_pending_qty': 0,
                                     'box_reserved_qty': 0,
                                     'box_in_transit_qty': 0,
                                     'inventory_comparisons': [{'comparison_type': '可用量',
                                                                'erp_qty': 0,
                                                                'third_party_qty': 0,
                                                                'diff_qty': 0,
                                                                'is_box_sync_enabled': False,
                                                                'boxed_equivalent_qty': 0,
                                                                'nonbox_equivalent_qty': 0,
                                                                'compared_skus': [{'third_party_sku': 'DEMO-THIRD-SKU-0001',
                                                                                   'third_party_product_name': '示例三方商品0001',
                                                                                   'pairing_multiplier': 1,
                                                                                   'reported_qty': 0,
                                                                                   'converted_qty': 0,
                                                                                   'boxed_equivalent_qty': 0,
                                                                                   'nonbox_equivalent_qty': 0}]}]}}]],
    )


# . Seller Inventory Bin -------------------------------------------------------------------------------------------------------
class SellerInventoryBinItem(BaseModel):
    """卖家仓库的一条仓位库存明细。"""

    # 仓库和仓位
    warehouse_id: int = Field(
        description="该仓位所属的领星仓库 ID。 [原字段 'wid']",
        examples=[881001],
        # - - - - - - - - - -
        validation_alias="wid",
    )
    warehouse_name: str = Field(
        description="该仓位所属的领星仓库名称。 [原字段 'wh_name']",
        examples=['示例仓库0001'],
        # - - - - - - - - - -
        validation_alias="wh_name",
    )
    bin_id: int = Field(
        description="领星仓位 ID。 [原字段 'whb_id']",
        examples=[882001],
        # - - - - - - - - - -
        validation_alias="whb_id",
    )
    bin_name: str = Field(
        description="仓位名称。 [原字段 'whb_name']",
        examples=['示例仓位0001'],
        # - - - - - - - - - -
        validation_alias="whb_name",
    )
    bin_type: int = Field(
        description="领星返回的仓位类型代码。 [原字段 'whb_type']",
        examples=[2],
        # - - - - - - - - - -
        validation_alias="whb_type",
    )
    bin_type_desc: str = Field(
        description="领星返回的仓位类型名称，不是仓位名称。 [原字段 'whb_type_name']",
        examples=['可用暂存'],
        # - - - - - - - - - -
        validation_alias="whb_type_name",
    )

    # 店铺和商品
    sid: int = Field(
        description="该库存记录对应的领星店铺 ID。 [原字段 'store_id']",
        examples=[883001],
        # - - - - - - - - - -
        validation_alias="store_id",
    )
    lsku_id: int = Field(
        description="领星本地商品 ID。 [原字段 'product_id']",
        examples=[884001],
        # - - - - - - - - - -
        validation_alias="product_id",
    )
    lsku: str = Field(
        description="领星本地商品 SKU。 [原字段 'sku']",
        examples=['DEMO-LX-SKU-0001'],
        # - - - - - - - - - -
        validation_alias="sku",
    )
    product_name: str = Field(
        description="领星本地商品名称。",
        examples=['示例商品0001'],
    )
    msku: str = Field(
        description="亚马逊卖家 SKU。",
        examples=[''],
    )
    fnsku: str = Field(
        description="亚马逊 FNSKU，不是领星本地商品 SKU。",
        examples=['X0BI000001'],
    )

    # 仓位库存
    unlocked_qty: int = Field(
        description="该商品在此仓位内未锁定的库存件数，不等于可履约件数。 [原字段 'validNum']",
        examples=[100],
        # - - - - - - - - - -
        validation_alias="validNum",
    )
    locked_qty: int = Field(
        description="该商品在此仓位内已锁定的库存件数。 [原字段 'lockNum']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="lockNum",
    )
    total_qty: int = Field(
        description="领星返回的该商品在此仓位的总件数。 [原字段 'total']",
        examples=[100],
        # - - - - - - - - - -
        validation_alias="total",
    )

    # 第三方库存
    third_party_inventory: ThirdPartyInventory = Field(
        description="第三方海外仓的库存和对比明细。 [原字段 'third_inventory']",
        examples=[{'fulfillable_qty': 0,
          'pending_qty': 0,
          'reserved_qty': 0,
          'in_transit_qty': 0,
          'box_fulfillable_qty': 0,
          'box_pending_qty': 0,
          'box_reserved_qty': 0,
          'box_in_transit_qty': 0,
          'inventory_comparisons': []}],
        # - - - - - - - - - -
        validation_alias="third_inventory",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("third_party_inventory", mode="before")
    @classmethod
    def _validate_third_party_inventory(cls, v) -> dict:
        return {} if not v else v


class SellerInventoryBins(ResponseV1):
    """卖家仓库的仓位库存查询结果。"""

    data: list[SellerInventoryBinItem] = Field(
        description="本页的仓位库存明细列表。",
        examples=[[{'warehouse_id': 881001,
           'warehouse_name': '示例仓库0001',
           'bin_id': 882001,
           'bin_name': '示例仓位0001',
           'bin_type': 2,
           'bin_type_desc': '可用暂存',
           'sid': 883001,
           'lsku_id': 884001,
           'lsku': 'DEMO-LX-SKU-0001',
           'product_name': '示例商品0001',
           'msku': '',
           'fnsku': 'X0BI000001',
           'unlocked_qty': 100,
           'locked_qty': 0,
           'total_qty': 100,
           'third_party_inventory': {'fulfillable_qty': 0,
                                     'pending_qty': 0,
                                     'reserved_qty': 0,
                                     'in_transit_qty': 0,
                                     'box_fulfillable_qty': 0,
                                     'box_pending_qty': 0,
                                     'box_reserved_qty': 0,
                                     'box_in_transit_qty': 0,
                                     'inventory_comparisons': []}}]],
    )


# . Seller Inventory Batch -----------------------------------------------------------------------------------------------------
class SellerInventoryBatch(BaseModel):
    """卖家(本地/海外)仓库出入库批次信息"""

    # 批次和单据
    batch_number: str = Field(
        description="该库存批次的编号。 [原字段 'batch_no']",
        examples=["1000000000000001-1"],
        # - - - - - - - - - -
        validation_alias="batch_no",
    )
    source_batch_numbers: list[str] = Field(
        description="生成该批次的上游批次编号列表，没有上游批次时为空列表。 [原字段 'source_batch_no']",
        examples=[[]],
        # - - - - - - - - - -
        validation_alias="source_batch_no",
    )
    transaction_number: str = Field(
        description="生成该批次的入库单据编号。 [原字段 'order_sn']",
        examples=["IB25010100001"],
        # - - - - - - - - - -
        validation_alias="order_sn",
    )
    transaction_type: int = Field(
        description="生成该批次的入库子类型代码。 [原字段 'type']",
        examples=[2202],
        # - - - - - - - - - -
        validation_alias="type",
    )
    transaction_type_desc: str = Field(
        description="生成该批次的入库子类型名称。 [原字段 'type_name']",
        examples=["采购入库"],
        # - - - - - - - - - -
        validation_alias="type_name",
    )

    # 仓库、店铺和商品
    warehouse_id: int = Field(
        description="该批次所属的领星仓库 ID。 [原字段 'wid']",
        examples=[885001],
        # - - - - - - - - - -
        validation_alias="wid",
    )
    warehouse_name: str = Field(
        description="该批次所属的领星仓库名称。 [原字段 'wh_name']",
        examples=["示例仓库00001"],
        # - - - - - - - - - -
        validation_alias="wh_name",
    )
    sid: int = Field(
        description="该批次对应的领星店铺 ID。 [原字段 'store_id']",
        examples=[886001],
        # - - - - - - - - - -
        validation_alias="store_id",
    )
    seller_name: str = Field(
        description="该批次对应的店铺名称。 [原字段 'store_name']",
        examples=["示例店铺00001"],
        # - - - - - - - - - -
        validation_alias="store_name",
    )
    lsku_id: int = Field(
        description="领星本地商品 ID。 [原字段 'product_id']",
        examples=[887001],
        # - - - - - - - - - -
        validation_alias="product_id",
    )
    lsku: str = Field(
        description="领星本地商品 SKU。 [原字段 'sku']",
        examples=["DEMO-LX-SKU-00001"],
        # - - - - - - - - - -
        validation_alias="sku",
    )
    product_name: str = Field(
        description="领星本地商品名称。",
        examples=["示例商品00001"],
    )
    msku: str = Field(
        description="亚马逊卖家 SKU。",
        examples=["DEMO-MSKU-00001"],
    )
    fnsku: str = Field(
        description="亚马逊 FNSKU。",
        examples=["X0BA000001"],
    )

    # 在库库存
    fulfillable_qty: int = Field(
        description="该批次的可用库存件数。 [原字段 'good_num']",
        examples=[300],
        # - - - - - - - - - -
        validation_alias="good_num",
    )
    unsellable_qty: int = Field(
        description="该批次的次品库存件数。 [原字段 'bad_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="bad_num",
    )
    pending_qc_qty: int = Field(
        description="该批次的待检库存件数。 [原字段 'qc_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="qc_num",
    )
    ending_balance_qty: int = Field(
        description="该批次的在库结存件数：ending_balance_qty = fulfillable_qty + unsellable_qty + pending_qc_qty。 [原字段 'balance_num']",
        examples=[300],
        # - - - - - - - - - -
        validation_alias="balance_num",
    )

    # 锁定库存
    fulfillable_locked_qty: int = Field(
        description="该批次可用库存中已锁定的件数。 [原字段 'storage_used_lock_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="storage_used_lock_num",
    )
    unsellable_locked_qty: int = Field(
        description="该批次次品库存中已锁定的件数。 [原字段 'storage_defective_lock_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="storage_defective_lock_num",
    )

    # 在途及批次总量
    fulfillable_in_transit_qty: int = Field(
        description="该批次的可用在途库存件数。 [原字段 'good_transit_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="good_transit_num",
    )
    unsellable_in_transit_qty: int = Field(
        description="该批次的次品在途库存件数。 [原字段 'bad_transit_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="bad_transit_num",
    )
    in_transit_balance_qty: int = Field(
        description="该批次的在途结存件数：in_transit_balance_qty = fulfillable_in_transit_qty + unsellable_in_transit_qty。 [原字段 'transit_balance_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="transit_balance_num",
    )
    total_qty: int = Field(
        description="该批次当前结存总件数，不是最初入库量：total_qty = ending_balance_qty + in_transit_balance_qty。 [原字段 'total']",
        examples=[300],
        # - - - - - - - - - -
        validation_alias="total",
    )

    # 库龄
    age_days: IntOrNone2Zero = Field(
        description="该批次的库龄天数，无库龄时为 0。 [原字段 'inventory_age']",
        examples=[746],
        # - - - - - - - - - -
        validation_alias="inventory_age",
    )

    # 单位成本
    purchase_unit_cost: float = Field(
        description="该批次商品的单位采购成本。 [原字段 'purchase_price']",
        examples=[26.52],
        # - - - - - - - - - -
        validation_alias="purchase_price",
    )
    first_mile_unit_cost: float = Field(
        description="该批次商品的单位头程成本。 [原字段 'head_stock_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="head_stock_price",
    )
    stock_unit_cost: float = Field(
        description="该批次商品的单位库存成本。 [原字段 'stock_price']",
        examples=[26.52],
        # - - - - - - - - - -
        validation_alias="stock_price",
    )

    # 金额
    value_amt: float = Field(
        description="该批次的货值，不含单列的费用和头程费用。 [原字段 'amount']",
        examples=[7956.0],
        # - - - - - - - - - -
        validation_alias="amount",
    )
    transaction_fee: float = Field(
        description="该批次单列的费用总额，不是单位费用。 [原字段 'fee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="fee",
    )
    first_leg_fee: float = Field(
        description="该批次单列的头程费用总额。 [原字段 'head_stock_cost']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="head_stock_cost",
    )
    stock_cost: float = Field(
        description="该批次的库存总成本金额；单位库存成本有可用值时，可按 stock_cost ≈ stock_unit_cost × total_qty 估算，以实际返回金额为准。",
        examples=[7956.0],
        # - - - - - - - - - -
        validation_alias="stock_cost",
    )

    # 采购和供应商
    purchase_plan_numbers: list[str] = Field(
        description="关联的采购计划单号列表。 [原字段 'plan_sn']",
        examples=[["PP25010100001"]],
        # - - - - - - - - - -
        validation_alias="plan_sn",
    )
    purchase_numbers: list[str] = Field(
        description="关联的采购单号列表。 [原字段 'purchase_order_sns']",
        examples=[["PO25010100001"]],
        # - - - - - - - - - -
        validation_alias="purchase_order_sns",
    )
    receiving_numbers: list[str] = Field(
        description="关联的收货单号列表。 [原字段 'delivery_order_sns']",
        examples=[["CR25010100001"]],
        # - - - - - - - - - -
        validation_alias="delivery_order_sns",
    )
    supplier_ids: list[int] = Field(
        description="关联的领星供应商 ID 列表。",
        examples=[[888001]],
    )
    supplier_names: list[str] = Field(
        description="关联的领星供应商名称列表。",
        examples=[["示例供应商00001"]],
    )

    # 时间
    batch_time: str = Field(
        description="该批次的生成时间。",
        examples=["2024-11-12 14:06"],
    )
    stock_in_time: str = Field(
        description="该批次的入库时间。 [原字段 'purchase_in_time']",
        examples=["2024-11-12 14:06"],
        # - - - - - - - - - -
        validation_alias="purchase_in_time",
    )
    update_time: str = Field(
        description="该批次最近一次被操作的时间。",
        examples=["2024-11-12 14:06"],
    )


class SellerInventoryBatches(ResponseV1):
    """卖家(本地/海外)仓库出入库批次信息"""

    data: list[SellerInventoryBatch] = Field(
        description="本页的批次和结存明细。",
        examples=[[
            {
                "batch_number": "1000000000000001-1",
                "source_batch_numbers": [],
                "transaction_number": "IB25010100001",
                "transaction_type": 2202,
                "transaction_type_desc": "采购入库",
                "warehouse_id": 885001,
                "warehouse_name": "示例仓库00001",
                "sid": 886001,
                "seller_name": "示例店铺00001",
                "lsku_id": 887001,
                "lsku": "DEMO-LX-SKU-00001",
                "product_name": "示例商品00001",
                "msku": "DEMO-MSKU-00001",
                "fnsku": "X0BA000001",
                "fulfillable_qty": 300,
                "unsellable_qty": 0,
                "pending_qc_qty": 0,
                "ending_balance_qty": 300,
                "fulfillable_locked_qty": 0,
                "unsellable_locked_qty": 0,
                "fulfillable_in_transit_qty": 0,
                "unsellable_in_transit_qty": 0,
                "in_transit_balance_qty": 0,
                "total_qty": 300,
                "age_days": 746,
                "purchase_unit_cost": 26.52,
                "first_mile_unit_cost": 0.0,
                "stock_unit_cost": 26.52,
                "value_amt": 7956.0,
                "transaction_fee": 0.0,
                "first_leg_fee": 0.0,
                "stock_cost": 7956.0,
                "purchase_plan_numbers": ["PP25010100001"],
                "purchase_numbers": ["PO25010100001"],
                "receiving_numbers": ["CR25010100001"],
                "supplier_ids": [888001],
                "supplier_names": ["示例供应商00001"],
                "batch_time": "2024-11-12 14:06",
                "stock_in_time": "2024-11-12 14:06",
                "update_time": "2024-11-12 14:06",
            }
        ]],
    )


# . Seller Inventory Record ----------------------------------------------------------------------------------------------------
class SellerInventoryRecord(BaseModel):
    """卖家(本地/海外)仓库出入库流水信息"""

    # 流水与批次
    batch_record_number: str = Field(
        description="批次流水编号。 [原字段 'batch_state_id']",
        examples=["8000000001-1"],
        # - - - - - - - - - -
        validation_alias="batch_state_id",
    )
    batch_number: str = Field(
        description="库存批次编号。 [原字段 'batch_no']",
        examples=["8000000001-1"],
        # - - - - - - - - - -
        validation_alias="batch_no",
    )
    source_batch_numbers: list[str] = Field(
        description="本批次对应的源头批次编号列表。 [原字段 'source_batch_no']",
        examples=[[]],
        # - - - - - - - - - -
        validation_alias="source_batch_no",
    )
    transaction_number: str = Field(
        description="该笔出入库的单据号。 [原字段 'order_sn']",
        examples=["QC800000001"],
        # - - - - - - - - - -
        validation_alias="order_sn",
    )
    source_transaction_numbers: list[str] = Field(
        description="该笔出入库对应的源头单据号列表。 [原字段 'source_order_sn']",
        examples=[[]],
        # - - - - - - - - - -
        validation_alias="source_order_sn",
    )
    transaction_subtype: int = Field(
        description="该笔批次流水的子类型编号，不是入参筛选的流水主类型。 [原字段 'type']",
        examples=[2801],
        # - - - - - - - - - -
        validation_alias="type",
    )
    transaction_subtype_desc: str = Field(
        description="该笔批次流水的子类型名称。 [原字段 'type_name']",
        examples=["采购质检"],
        # - - - - - - - - - -
        validation_alias="type_name",
    )

    # 仓库、店铺与商品
    warehouse_id: int = Field(
        description="领星仓库 ID。 [原字段 'wid']",
        examples=[8101],
        # - - - - - - - - - -
        validation_alias="wid",
    )
    warehouse_name: str = Field(
        description="仓库名称。 [原字段 'wh_name']",
        examples=["示例仓库01"],
        # - - - - - - - - - -
        validation_alias="wh_name",
    )
    sid: int = Field(
        description="领星店铺 ID。 [原字段 'store_id']",
        examples=[8301],
        # - - - - - - - - - -
        validation_alias="store_id",
    )
    seller_name: str = Field(
        description="店铺名称。 [原字段 'store_name']",
        examples=["示例店铺01"],
        # - - - - - - - - - -
        validation_alias="store_name",
    )
    lsku_id: int = Field(
        description="领星本地商品 ID。 [原字段 'product_id']",
        examples=[820001],
        # - - - - - - - - - -
        validation_alias="product_id",
    )
    lsku: str = Field(
        description="领星本地商品 SKU。 [原字段 'sku']",
        examples=["SDK-DEMO-RECORD-SKU-01"],
        # - - - - - - - - - -
        validation_alias="sku",
    )
    product_name: str = Field(
        description="领星商品名称。",
        examples=["示例商品01"],
    )
    msku: str = Field(
        description="亚马逊卖家 SKU。",
        examples=["SDK-DEMO-RECORD-SKU-01"],
    )
    fnsku: str = Field(
        description="亚马逊 FNSKU。",
        examples=["X000DEMO01"],
    )

    # 时间与操作人
    transaction_time: str = Field(
        description="该笔批次流水的操作时间，对应 date_type=\"transaction_time\" 的筛选口径。 [原字段 'batch_time']",
        examples=["2024-11-12 14:06"],
        # - - - - - - - - - -
        validation_alias="batch_time",
    )
    update_time: str = Field(
        description="该笔批次流水的更新时间，对应 date_type=\"update_time\" 的筛选口径。",
        examples=["2025-03-01 04:19"],
    )
    operator_id: int = Field(
        description="该笔批次流水的操作人 ID。 [原字段 'opt_uid']",
        examples=[850001],
        # - - - - - - - - - -
        validation_alias="opt_uid",
    )
    operator_name: str = Field(
        description="该笔批次流水的操作人名称。 [原字段 'opt_name']",
        examples=["示例操作人01"],
        # - - - - - - - - - -
        validation_alias="opt_name",
    )

    # 在库数量与结存
    fulfillable_qty_chg: int = Field(
        description="该笔批次流水的可用库存增减量（件），不是可售结存。 [原字段 'good_num']",
        examples=[-1],
        # - - - - - - - - - -
        validation_alias="good_num",
    )
    unsellable_qty_chg: int = Field(
        description="该笔批次流水的次品库存增减量（件）。 [原字段 'bad_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="bad_num",
    )
    pending_qc_qty_chg: int = Field(
        description="该笔批次流水的待质检库存增减量（件），不是待质检结存。 [原字段 'qc_num']",
        examples=[-300],
        # - - - - - - - - - -
        validation_alias="qc_num",
    )
    ending_balance_qty: int = Field(
        description="本笔操作后的批次在库结存（件）。同仓、同批次、同商品、同店铺的相邻两笔流水中，若本笔仅变动可用库存，可用「上一笔 ending_balance_qty + 本笔 fulfillable_qty_chg」对账；结存以领星返回为准。 [原字段 'balance_num']",
        examples=[300],
        # - - - - - - - - - -
        validation_alias="balance_num",
    )

    # 在途数量与结存
    fulfillable_in_transit_qty: int = Field(
        description="领星返回的批次流水可用在途数量（件）。 [原字段 'good_transit_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="good_transit_num",
    )
    unsellable_in_transit_qty: int = Field(
        description="领星返回的批次流水次品在途数量（件）。 [原字段 'bad_transit_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="bad_transit_num",
    )
    in_transit_balance_qty: int = Field(
        description="该笔批次流水的在途结存量（件）。 [原字段 'transit_balance_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="transit_balance_num",
    )

    # 金额
    value_amt: float = Field(
        description="该笔批次流水的货值金额。 [原字段 'amount']",
        examples=[7956.0],
        # - - - - - - - - - -
        validation_alias="amount",
    )
    transaction_fee: float = Field(
        description="该笔批次流水的出入库费用。 [原字段 'fee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="fee",
    )
    first_leg_fee: float = Field(
        description="该笔批次流水的头程费用。 [原字段 'head_stock_cost']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="head_stock_cost",
    )
    stock_cost: float = Field(
        description="该条批次流水记录的库存成本金额。",
        examples=[7956.0],
        # - - - - - - - - - -
        validation_alias="stock_cost",
    )

    # 采购与供应商
    purchase_plan_numbers: list[str] = Field(
        description="关联的采购计划单号列表。 [原字段 'plan_sn']",
        examples=[["PP800000002"]],
        # - - - - - - - - - -
        validation_alias="plan_sn",
    )
    purchase_numbers: list[str] = Field(
        description="关联的采购单号列表。 [原字段 'purchase_order_sns']",
        examples=[["PO800000004"]],
        # - - - - - - - - - -
        validation_alias="purchase_order_sns",
    )
    receiving_numbers: list[str] = Field(
        description="关联的收货单号列表。 [原字段 'delivery_order_sns']",
        examples=[["CR800000005"]],
        # - - - - - - - - - -
        validation_alias="delivery_order_sns",
    )
    supplier_ids: list[int] = Field(
        description="关联的供应商 ID 列表。",
        examples=[[8401]],
    )
    supplier_names: list[str] = Field(
        description="关联的供应商名称列表。",
        examples=[["示例供应商01"]],
    )


class SellerInventoryRecords(ResponseV1):
    """卖家(本地/海外)仓库出入库流水信息"""

    data: list[SellerInventoryRecord] = Field(
        description="本页的批次流水明细。",
        examples=[[{
            "batch_record_number": "8000000001-1",
            "batch_number": "8000000001-1",
            "source_batch_numbers": [],
            "transaction_number": "QC800000001",
            "source_transaction_numbers": [],
            "transaction_subtype": 2801,
            "transaction_subtype_desc": "采购质检",
            "warehouse_id": 8101,
            "warehouse_name": "示例仓库01",
            "sid": 8301,
            "seller_name": "示例店铺01",
            "lsku_id": 820001,
            "lsku": "SDK-DEMO-RECORD-SKU-01",
            "product_name": "示例商品01",
            "msku": "SDK-DEMO-RECORD-SKU-01",
            "fnsku": "X000DEMO01",
            "transaction_time": "2024-11-12 14:06",
            "update_time": "2025-03-01 04:19",
            "operator_id": 850001,
            "operator_name": "示例操作人01",
            "fulfillable_qty_chg": 300,
            "unsellable_qty_chg": 0,
            "pending_qc_qty_chg": -300,
            "ending_balance_qty": 300,
            "fulfillable_in_transit_qty": 0,
            "unsellable_in_transit_qty": 0,
            "in_transit_balance_qty": 0,
            "value_amt": 7956.0,
            "transaction_fee": 0.0,
            "first_leg_fee": 0.0,
            "stock_cost": 7956.0,
            "purchase_plan_numbers": ["PP800000002"],
            "purchase_numbers": ["PO800000004"],
            "receiving_numbers": ["CR800000005"],
            "supplier_ids": [8401],
            "supplier_names": ["示例供应商01"],
        }]],
    )


# . Seller Inventory Operation -------------------------------------------------------------------------------------------------
class SellerInventoryOperation(BaseModel):
    """卖家(本地/海外)仓库出入库操作流水信息"""

    # 流水与仓库
    transaction_id: str = Field(
        description="该笔库存流水的 ID。 [原字段 'statement_id']",
        examples=["800000000000000055"],
        # - - - - - - - - - -
        validation_alias="statement_id",
    )
    transaction_number: str = Field(
        description="本笔库存操作的单据号。 [原字段 'order_sn']",
        examples=["WO800000000000000039"],
        # - - - - - - - - - -
        validation_alias="order_sn",
    )
    ref_transaction_number: str = Field(
        description="与本笔库存操作关联的单据号。 [原字段 'ref_order_sn']",
        examples=["IB800000091"],
        # - - - - - - - - - -
        validation_alias="ref_order_sn",
    )
    warehouse_id: int = Field(
        description="领星仓库 ID。 [原字段 'wid']",
        examples=[8101],
        # - - - - - - - - - -
        validation_alias="wid",
    )
    warehouse_name: str = Field(
        description="仓库名称。 [原字段 'ware_house_name']",
        examples=["示例仓库01"],
        # - - - - - - - - - -
        validation_alias="ware_house_name",
    )

    # 商品与店铺
    lsku_id: int = Field(
        description="领星本地商品 ID。 [原字段 'product_id']",
        examples=[820001],
        # - - - - - - - - - -
        validation_alias="product_id",
    )
    lsku: str = Field(
        description="领星本地商品 SKU。 [原字段 'sku']",
        examples=["SDK-DEMO-OPS-SKU-01"],
        # - - - - - - - - - -
        validation_alias="sku",
    )
    # 领星商品名称
    product_name: str = Field(
        description="领星商品名称。",
        examples=["示例商品01"],
    )
    brand_id: int = Field(
        description="品牌 ID。 [原字段 'bid']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="bid",
    )
    brand_name: str = Field(
        description="品牌名称。",
        examples=[""],
    )
    sid: int = Field(
        description="领星店铺 ID。 [原字段 'seller_id']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="seller_id",
    )
    fnsku: str = Field(
        description="亚马逊 FNSKU。",
        examples=["X000DEMO01"],
    )

    # 操作与操作人
    transaction_type: int = Field(
        description="本笔库存流水的主类型编号。 [原字段 'type']",
        examples=[100],
        # - - - - - - - - - -
        validation_alias="type",
    )
    transaction_type_desc: str = Field(
        description="本笔库存流水的主类型名称。 [原字段 'type_text']",
        examples=["库存调整"],
        # - - - - - - - - - -
        validation_alias="type_text",
    )
    transaction_subtype: str = Field(
        description="本笔库存流水的子类型编号，以字符串返回。 [原字段 'sub_type']",
        examples=["10009"],
        # - - - - - - - - - -
        validation_alias="sub_type",
    )
    transaction_subtype_desc: str = Field(
        description="本笔库存流水的子类型名称。 [原字段 'sub_type_text']",
        examples=["库存调整-自发货【配货锁库存】"],
        # - - - - - - - - - -
        validation_alias="sub_type_text",
    )
    transaction_time: str = Field(
        description="本笔库存操作时间，返回领星的时间文本。 [原字段 'opt_time']",
        examples=["2026-11-27 18:03"],
        # - - - - - - - - - -
        validation_alias="opt_time",
    )
    operator_id: int = Field(
        description="本笔库存操作的操作人 ID。 [原字段 'opt_uid']",
        examples=[850001],
        # - - - - - - - - - -
        validation_alias="opt_uid",
    )
    operator_name: str = Field(
        description="本笔库存操作的操作人名称。 [原字段 'opt_real_name']",
        examples=["示例操作人01"],
        # - - - - - - - - - -
        validation_alias="opt_real_name",
    )
    transaction_note: str = Field(
        description="本笔库存操作的备注。 [原字段 'remark']",
        examples=["自发货配货锁定"],
        # - - - - - - - - - -
        validation_alias="remark",
    )

    # 在库数量与结存
    fulfillable_qty_chg: int = Field(
        description="本笔可用库存增减量（件）。 [原字段 'product_good_num']",
        examples=[-1],
        # - - - - - - - - - -
        validation_alias="product_good_num",
    )
    fulfillable_balance_qty: int = Field(
        description="本笔操作后的可用库存结存量（件）。同仓、同商品、同店铺且流水连续时，可用「上一笔 fulfillable_balance_qty + 本笔 fulfillable_qty_chg」对账；结存以领星返回为准。 [原字段 'good_balance_num']",
        examples=[52],
        # - - - - - - - - - -
        validation_alias="good_balance_num",
    )
    fulfillable_locked_qty_chg: int = Field(
        description="本笔可用库存锁定增减量（件）。 [原字段 'product_lock_good_num']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="product_lock_good_num",
    )
    fulfillable_locked_balance_qty: int = Field(
        description="本笔操作后的可用库存锁定结存量（件）。同仓、同商品、同店铺且流水连续时，可用「上一笔 fulfillable_locked_balance_qty + 本笔 fulfillable_locked_qty_chg」对账；结存以领星返回为准。 [原字段 'good_lock_balance_num']",
        examples=[9],
        # - - - - - - - - - -
        validation_alias="good_lock_balance_num",
    )
    unsellable_qty_chg: int = Field(
        description="本笔次品库存增减量（件）。 [原字段 'product_bad_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="product_bad_num",
    )
    unsellable_balance_qty: int = Field(
        description="本笔操作后的次品库存结存量（件）。同仓、同商品、同店铺且流水连续时，可用「上一笔 unsellable_balance_qty + 本笔 unsellable_qty_chg」对账；结存以领星返回为准。 [原字段 'bad_balance_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="bad_balance_num",
    )
    unsellable_locked_qty_chg: int = Field(
        description="本笔次品库存锁定增减量（件）。 [原字段 'product_lock_bad_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="product_lock_bad_num",
    )
    unsellable_locked_balance_qty: int = Field(
        description="本笔操作后的次品库存锁定结存量（件）。同仓、同商品、同店铺且流水连续时，可用「上一笔 unsellable_locked_balance_qty + 本笔 unsellable_locked_qty_chg」对账；结存以领星返回为准。 [原字段 'bad_lock_balance_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="bad_lock_balance_num",
    )
    pending_qc_qty_chg: int = Field(
        description="本笔待质检库存增减量（件）。 [原字段 'product_qc_num']",
        examples=[-300],
        # - - - - - - - - - -
        validation_alias="product_qc_num",
    )
    pending_qc_balance_qty: int = Field(
        description="本笔操作后的待质检库存结存量（件）。同仓、同商品、同店铺且流水连续时，可用「上一笔 pending_qc_balance_qty + 本笔 pending_qc_qty_chg」对账；结存以领星返回为准。 [原字段 'qc_balance_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="qc_balance_num",
    )

    # 在途与总变动
    fulfillable_in_transit_qty_chg: int = Field(
        description="本笔可用库存在途增减量（件）。 [原字段 'good_transit_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="good_transit_num",
    )
    fulfillable_in_transit_balance_qty: int = Field(
        description="本笔操作后的可用库存在途结存量（件）。同仓、同商品、同店铺且流水连续时，可用「上一笔 fulfillable_in_transit_balance_qty + 本笔 fulfillable_in_transit_qty_chg」对账；结存以领星返回为准。 [原字段 'good_transit_balance_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="good_transit_balance_num",
    )
    unsellable_in_transit_qty_chg: int = Field(
        description="本笔次品库存在途增减量（件）。 [原字段 'bad_transit_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="bad_transit_num",
    )
    unsellable_in_transit_balance_qty: int = Field(
        description="本笔操作后的次品库存在途结存量（件）。同仓、同商品、同店铺且流水连续时，可用「上一笔 unsellable_in_transit_balance_qty + 本笔 unsellable_in_transit_qty_chg」对账；结存以领星返回为准。 [原字段 'bad_transit_balance_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="bad_transit_balance_num",
    )
    total_qty_chg: int = Field(
        description="本笔库存总变动量（件）。本笔没有可用或次品在途变动时，可按 total_qty_chg = fulfillable_qty_chg + fulfillable_locked_qty_chg + unsellable_qty_chg + unsellable_locked_qty_chg + pending_qc_qty_chg 对账；以领星返回为准。 [原字段 'product_total']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="product_total",
    )

    # 单位成本与金额
    purchase_unit_cost: FloatOrNone2Zero = Field(
        description="该笔流水的单位采购成本。 [原字段 'single_cg_price']",
        examples=[26.52],
        # - - - - - - - - - -
        validation_alias="single_cg_price",
    )
    value_amt: FloatOrNone2Zero = Field(
        description="该笔流水的总货值。 [原字段 'product_amounts']",
        examples=[7956.0],
        # - - - - - - - - - -
        validation_alias="product_amounts",
    )
    transaction_unit_fee: FloatOrNone2Zero = Field(
        description="该笔流水的单位出入库费用。 [原字段 'single_fee_cost']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="single_fee_cost",
    )
    transaction_fee: FloatOrNone2Zero = Field(
        description="该笔流水的出入库总费用。 [原字段 'fee_cost']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="fee_cost",
    )
    first_mile_unit_cost: FloatOrNone2Zero = Field(
        description="该笔流水的单位头程成本。 [原字段 'head_stock_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="head_stock_price",
    )
    first_leg_fee: FloatOrNone2Zero = Field(
        description="该笔流水的头程总费用。 [原字段 'head_stock_cost']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="head_stock_cost",
    )
    stock_unit_cost: FloatOrNone2Zero = Field(
        description="该笔流水的单位库存成本。 [原字段 'single_stock_price']",
        examples=[26.52],
        # - - - - - - - - - -
        validation_alias="single_stock_price",
    )
    stock_cost: FloatOrNone2Zero = Field(
        description="该笔库存操作流水的库存成本金额，不是单位成本。",
        examples=[7956.0],
        # - - - - - - - - - -
        validation_alias="stock_cost",
    )


class SellerInventoryOperations(ResponseV1):
    """卖家(本地/海外)仓库出入库操作流水信息"""

    data: list[SellerInventoryOperation] = Field(
        description="本页的库存操作流水明细。",
        examples=[[{
            "transaction_id": "800000000000000055",
            "transaction_number": "WO800000000000000039",
            "ref_transaction_number": "",
            "warehouse_id": 8101,
            "warehouse_name": "示例仓库01",
            "lsku_id": 820001,
            "lsku": "SDK-DEMO-OPS-SKU-01",
            "product_name": "示例商品01",
            "brand_id": 0,
            "brand_name": "",
            "sid": 0,
            "fnsku": "",
            "transaction_type": 100,
            "transaction_type_desc": "库存调整",
            "transaction_subtype": "10009",
            "transaction_subtype_desc": "库存调整-自发货【配货锁库存】",
            "transaction_time": "2026-11-27 18:03",
            "operator_id": 850001,
            "operator_name": "示例操作人01",
            "transaction_note": "自发货配货锁定",
            "fulfillable_qty_chg": -1,
            "fulfillable_balance_qty": 52,
            "fulfillable_locked_qty_chg": 1,
            "fulfillable_locked_balance_qty": 9,
            "unsellable_qty_chg": 0,
            "unsellable_balance_qty": 0,
            "unsellable_locked_qty_chg": 0,
            "unsellable_locked_balance_qty": 0,
            "pending_qc_qty_chg": 0,
            "pending_qc_balance_qty": 0,
            "fulfillable_in_transit_qty_chg": 0,
            "fulfillable_in_transit_balance_qty": 0,
            "unsellable_in_transit_qty_chg": 0,
            "unsellable_in_transit_balance_qty": 0,
            "total_qty_chg": 0,
            "purchase_unit_cost": 0.0,
            "value_amt": 0.0,
            "transaction_unit_fee": 0.0,
            "transaction_fee": 0.0,
            "first_mile_unit_cost": 0.0,
            "first_leg_fee": 0.0,
            "stock_unit_cost": 0.0,
            "stock_cost": 0.0,
        }]],
    )


# . Seller Inventory Bin Record ------------------------------------------------------------------------------------------------
class SellerInventoryBinRecord(BaseModel):
    """卖家仓库的一条仓位流水。"""

    # 仓库与仓位
    warehouse_id: int = Field(
        description="领星仓库 ID。 [原字段 'wid']",
        examples=[890101],
        # - - - - - - - - - -
        validation_alias="wid",
    )
    warehouse_name: str = Field(
        description="仓位所属的仓库名称。 [原字段 'ware_house_name']",
        examples=["示例仓库0001"],
        # - - - - - - - - - -
        validation_alias="ware_house_name",
    )
    bin_id: int = Field(
        description="该笔流水对应的仓位 ID。 [原字段 'whb_id']",
        examples=[890202],
        # - - - - - - - - - -
        validation_alias="whb_id",
    )
    bin_name: str = Field(
        description="仓位名称。 [原字段 'whb_name']",
        examples=["示例仓位0002"],
        # - - - - - - - - - -
        validation_alias="whb_name",
    )
    bin_type_desc: str = Field(
        description="仓位类型名称，不是仓位名称。 [原字段 'whb_type_name']",
        examples=["可用暂存"],
        # - - - - - - - - - -
        validation_alias="whb_type_name",
    )

    # 流水与数量变动
    transaction_number: str = Field(
        description="该笔流水关联的单据号。 [原字段 'order_sn']",
        examples=["QC800000002"],
        # - - - - - - - - - -
        validation_alias="order_sn",
    )
    transaction_type: int = Field(
        description="仓位流水主类型编号，对应 transaction_types 筛选项。 [原字段 'type']",
        examples=[28],
        # - - - - - - - - - -
        validation_alias="type",
    )
    transaction_type_desc: str = Field(
        description="仓位流水主类型名称。 [原字段 'type_text']",
        examples=["采购质检"],
        # - - - - - - - - - -
        validation_alias="type_text",
    )
    transaction_time: str = Field(
        description="仓位流水的操作时间，格式为 YYYY-MM-DD HH:MM。 [原字段 'opt_time']",
        examples=["2024-08-06 14:58"],
        # - - - - - - - - - -
        validation_alias="opt_time",
    )
    transaction_qty_chg: int = Field(
        description="本笔流水对当前仓位的库存变动量（件）；正数表示增加，负数表示减少。 [原字段 'num']",
        examples=[200],
        # - - - - - - - - - -
        validation_alias="num",
    )
    transaction_note: str = Field(
        description="本笔仓位流水的备注。 [原字段 'remark']",
        examples=["采购单号：PO800000003\n收货单号：CR800000004"],
        # - - - - - - - - - -
        validation_alias="remark",
    )

    # 店铺与商品
    sid: int = Field(
        description="该笔流水对应的领星店铺 ID。 [原字段 'seller_id']",
        examples=[890401],
        # - - - - - - - - - -
        validation_alias="seller_id",
    )
    lsku_id: int = Field(
        description="领星本地商品 ID。 [原字段 'product_id']",
        examples=[890301],
        # - - - - - - - - - -
        validation_alias="product_id",
    )
    lsku: str = Field(
        description="领星本地商品 SKU。 [原字段 'sku']",
        examples=["BIN-DEMO-SKU-0001"],
        # - - - - - - - - - -
        validation_alias="sku",
    )
    product_name: str = Field(
        description="领星本地商品名称。",
        examples=["示例商品0001"],
    )
    fnsku: str = Field(
        description="亚马逊 FNSKU。",
        examples=["X0BR000001"],
    )

    # 操作人
    operator_id: int = Field(
        description="操作人 ID。 [原字段 'opt_uid']",
        examples=[890501],
        # - - - - - - - - - -
        validation_alias="opt_uid",
    )
    operator_name: str = Field(
        description="操作人姓名。 [原字段 'opt_realname']",
        examples=["示例操作人0001"],
        # - - - - - - - - - -
        validation_alias="opt_realname",
    )


class SellerInventoryBinRecords(ResponseV1):
    """卖家仓库的仓位流水查询结果。"""

    data: list[SellerInventoryBinRecord] = Field(
        description="本页仓位流水明细。",
        examples=[[{
            "warehouse_id": 890101,
            "warehouse_name": "示例仓库0001",
            "bin_id": 890202,
            "bin_name": "示例仓位0002",
            "bin_type_desc": "可用暂存",
            "transaction_number": "QC800000002",
            "transaction_type": 28,
            "transaction_type_desc": "采购质检",
            "transaction_time": "2024-08-06 14:58",
            "transaction_qty_chg": 200,
            "transaction_note": "采购单号：PO800000003\n收货单号：CR800000004",
            "sid": 890401,
            "lsku_id": 890301,
            "lsku": "BIN-DEMO-SKU-0001",
            "product_name": "示例商品0001",
            "fnsku": "X0BR000001",
            "operator_id": 890501,
            "operator_name": "示例操作人0001",
        }]],
    )
