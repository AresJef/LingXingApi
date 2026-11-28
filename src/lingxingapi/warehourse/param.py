# -*- coding: utf-8 -*-
from __future__ import annotations

from typing import Annotated, Literal, Optional
from orjson import dumps as _orjson_dumps
from pydantic import ValidationInfo, Field, field_serializer, field_validator
from lingxingapi import utils
from lingxingapi.base.param import PageOffsetAndLength
from lingxingapi.fields import NonEmptyStr, NonNegativeInt


INVENTORY_SEARCH_FIELD = Literal[
    "msku",
    "lsku",
    "fnsku",
    "product_name",
    "asin",
    "parent_asin",
    "spu",
    "spu_name",
]
_INVENTORY_ADVANCED_SEARCH_FIELDS: dict[INVENTORY_SEARCH_FIELD, tuple[str, str]] = {
    "msku": ("MSKU", "seller_sku"),
    "lsku": ("SKU", "sku"),
    "fnsku": ("FNSKU", "fnsku"),
    "product_name": ("品名", "product_name"),
    "asin": ("ASIN", "asin"),
    "parent_asin": ("父ASIN", "parent_asin"),
    "spu": ("SPU", "spu"),
    "spu_name": ("款名", "spu_name"),
}


SELLER_INVENTORY_DATE_TYPE = Literal["transaction_time", "update_time"]

# 仓库 - 仓库设置 ----------------------------------------------------------------------------------------------------------------
# . Warehouses -----------------------------------------------------------------------------------------------------------------
class Warehouses(PageOffsetAndLength):
    """查询仓库参数"""

    offset: Optional[NonNegativeInt] = Field(
        description="分页偏移量，省略时领星默认使用 0。",
        examples=[0],
        # - - - - - - - - - -
        default=None,
    )
    length: Optional[NonNegativeInt] = Field(
        description="每页请求的记录数，省略时领星默认使用 1000。",
        examples=[50],
        # - - - - - - - - - -
        default=None,
    )
    warehouse_type: Optional[NonNegativeInt] = Field(
        description="仓库类型：1 本地仓，3 海外仓，4 亚马逊平台仓，6 AWD 仓。省略时领星默认查询本地仓。 [原参数 'type']",
        examples=[3],
        # - - - - - - - - - -
        alias="type",
    )
    overseas_warehouse_subtype: Optional[NonNegativeInt] = Field(
        description="海外仓库子类型：1 无 API，2 有 API；仅 warehouse_type=3 时生效，省略则不按子类型筛选。 [原参数 'sub_type']",
        examples=[2],
        # - - - - - - - - - -
        alias="sub_type",
    )
    is_deleted: NonNegativeInt | Annotated[list[NonNegativeInt], Field(min_length=1)] | None = Field(
        description="删除状态：0 查未删除，1 查已删除，传 [0, 1] 同时查询两种状态；省略时领星默认查未删除。 [原参数 'is_delete']",
        examples=[0],
        # - - - - - - - - - -
        alias="is_delete",
    )

    @field_serializer("is_deleted", when_used="unless-none")
    def _serialize_is_deleted(self, value: int | list[int]) -> str:
        return ",".join(map(str, value)) if isinstance(value, list) else str(value)


# . Warehouse Bins -------------------------------------------------------------------------------------------------------------
class WarehouseBins(PageOffsetAndLength):
    """查询本地仓位的参数。仓库和仓位 ID 示例仅用于说明格式。"""

    warehouse_ids: Optional[str] = Field(
        description="按仓库 ID 筛选，接受一个 ID 或非空 ID 列表；省略时不按仓库筛选。 [原参数 'wid']",
        examples=[990101],
        # - - - - - - - - - -
        default=None,
        alias="wid",
    )
    bin_ids: Optional[str] = Field(
        description="按仓位 ID 筛选，接受一个 ID 或非空 ID 列表；省略时不按仓位筛选。 [原参数 'id']",
        examples=[990201],
        # - - - - - - - - - -
        default=None,
        alias="id",
    )
    bin_status: Optional[NonNegativeInt] = Field(
        description="仓位状态筛选：1 禁用，2 启用；省略或传 None 时使用接口默认行为。 [原参数 'status']",
        examples=[2],
        # - - - - - - - - - -
        default=None,
        alias="status",
    )
    bin_type: Optional[NonNegativeInt] = Field(
        description="仓位类型筛选：5 可用，6 次品；省略时不按类型筛选。 [原参数 'type']",
        examples=[5],
        # - - - - - - - - - -
        default=None,
        alias="type",
    )
    offset: Optional[NonNegativeInt] = Field(
        description="分页偏移量。",
        examples=[0],
        # - - - - - - - - - -
        default=None,
    )
    length: Optional[NonNegativeInt] = Field(
        description="每页请求的记录数。 [原参数 'limit']",
        examples=[50],
        # - - - - - - - - - -
        default=None,
        alias="limit",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("warehouse_ids", mode="before")
    @classmethod
    def _validate_warehouse_ids(cls, v) -> str | None:
        if v is None:
            return None
        ids = utils.validate_array_of_unsigned_int(v, "仓库ID warehouse_ids")
        return ",".join(map(str, ids))

    @field_validator("bin_ids", mode="before")
    @classmethod
    def _validate_bin_ids(cls, v) -> str | None:
        if v is None:
            return None
        ids = utils.validate_array_of_unsigned_int(v, "仓库货架(仓位)ID bin_ids")
        return ",".join(map(str, ids))


# 仓库 - 库存&流水 ---------------------------------------------------------------------------------------------------------------
# . FBA Inventory --------------------------------------------------------------------------------------------------------------
class FbaInventory(PageOffsetAndLength):
    """查询FBA库存参数"""

    offset: Optional[NonNegativeInt] = Field(
        description="分页偏移量，省略时使用 0。",
        examples=[0],
        # - - - - - - - - - -
        default=None,
    )
    length: Optional[NonNegativeInt] = Field(
        description="每页请求的记录数，省略时使用 15。",
        examples=[4],
        # - - - - - - - - - -
        default=None,
    )
    sids: str = Field(
        description="领星店铺 ID，接受单个 ID 或非空 ID 列表。 [原参数 'sid']",
        examples=[9001],
        # - - - - - - - - - -
        alias="sid",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("sids", mode="before")
    @classmethod
    def _validate_sids(cls, v) -> str:
        ids = utils.validate_array_of_unsigned_int(v, "领星店铺ID sids")
        return ",".join(map(str, ids))


# . FBA Inventory Detail -------------------------------------------------------------------------------------------------------
class FbaInventoryDetails(PageOffsetAndLength):
    """查询FBA库存详情参数"""

    search_field: Optional[NonEmptyStr] = Field(
        description="普通搜索字段，与 search_value 一起传入；可选 msku、lsku、fnsku、product_name、asin、parent_asin、spu 或 spu_name。",
        examples=["msku"],
        # - - - - - - - - - -
        default=None,
    )
    search_value: Optional[NonEmptyStr] = Field(
        description="普通搜索的值，按 search_field 指定的字段匹配。",
        examples=["EXAMPLE-SKU-001"],
        # - - - - - - - - - -
        default=None,
    )
    advanced_search: dict[INVENTORY_SEARCH_FIELD, str | list[str]] | None = Field(
        description=(
            "高级搜索条件：字典的键是搜索字段，值是单个字符串或字符串列表。同一字段匹配任一值，不同字段同时满足。"
            "与不同字段的普通搜索可叠加；同字段混用时领星可能采用高级条件或返回空结果。 [原参数 'senior_search_list']"
        ),
        examples=[{"lsku": ["EXAMPLE-SKU-006"]}],
        # - - - - - - - - - -
        default=None,
        alias="senior_search_list",
    )
    sids: str | None = Field(
        description="领星店铺 ID，可传单个 ID 或列表；匹配的共享仓汇总行可以保留所属共享店铺的其他明细。 [原参数 'sid']",
        examples=[9501],
        # - - - - - - - - - -
        default=None,
        alias="sid",
    )
    category_ids: Optional[str] = Field(
        description="商品分类 ID，可传单个 ID 或列表。 [原参数 'cid']",
        examples=[None],
        # - - - - - - - - - -
        default=None,
        alias="cid",
    )
    brand_ids: Optional[str] = Field(
        description="商品品牌 ID，可传单个 ID 或列表。 [原参数 'bid']",
        examples=[9701],
        # - - - - - - - - - -
        default=None,
        alias="bid",
    )
    operator_ids: Optional[str] = Field(
        description="Listing 负责人 UID，可传单个 UID 或列表。 [原参数 'asin_principal']",
        examples=[None],
        # - - - - - - - - - -
        default=None,
        alias="asin_principal",
    )
    attr_value_id: Optional[NonNegativeInt] = Field(
        description="SPU 产品属性值 ID。 [原参数 'attribute']",
        examples=[None],
        # - - - - - - - - - -
        default=None,
        alias="attribute",
    )
    fulfillment_channel: Optional[NonEmptyStr] = Field(
        description="配送方式，可传 FBA 或 FBM。 [原参数 'fulfillment_channel_type']",
        examples=["FBA"],
        # - - - - - - - - - -
        default=None,
        alias="fulfillment_channel_type",
    )
    status: Optional[NonNegativeInt] = Field(
        description="Listing 在售状态，0 为停售，1 为在售。",
        examples=[1],
        # - - - - - - - - - -
        default=None,
    )
    # 是否合并父ASIN (0: 不合并, 1: 合并 | 默认: 0) [暂时不支持]
    # merge_parent_asin: Optional[NonNegativeInt] = Field(0, alias="is_parant_asin_merge")
    exclude_zero_stock: Optional[NonNegativeInt] = Field(
        description="是否隐藏零库存记录，0 为不隐藏，1 为隐藏。 [原参数 'is_hide_zero_stock']",
        examples=[1],
        # - - - - - - - - - -
        default=0,
        alias="is_hide_zero_stock",
    )
    include_deleted: Optional[NonNegativeInt] = Field(
        description="是否包含已删除的 Listing，0 为不显示，1 为显示；传 None 时使用接口默认行为。 [原参数 'is_contain_del_ls']",
        examples=[1],
        # - - - - - - - - - -
        default=0,
        alias="is_contain_del_ls",
    )
    include_afn_fulfillable_local: NonNegativeInt = Field(
        description="是否查询各共享店铺用于本地履约的 FBA 可售库存明细。 [原参数 'query_fba_storage_quantity_list']",
        examples=[1],
        # - - - - - - - - - -
        default=1,
        alias="query_fba_storage_quantity_list",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("search_field", mode="before")
    @classmethod
    def _validate_search_field(cls, v) -> str | None:
        if v is None:
            return None
        if v == "msku":
            return "seller_sku"
        if v == "lsku":
            return "sku"
        return v

    @field_validator("sids", mode="before")
    @classmethod
    def _validate_sids(cls, v: object) -> str | None:
        if v is None:
            return None
        ids = utils.validate_array_of_unsigned_int(v, "领星店铺 ID sids")
        return ",".join(map(str, ids))

    @field_serializer("advanced_search")
    def _serialize_advanced_search(
        self, value: dict[INVENTORY_SEARCH_FIELD, str | list[str]] | None
    ) -> str | None:
        if value is None:
            return None
        conditions: list[dict[str, str | list[str]]] = []
        for field, terms in value.items():
            label, wire_field = _INVENTORY_ADVANCED_SEARCH_FIELDS[field]
            conditions.append(
                {
                    "name": label,
                    "search_field": wire_field,
                    "search_value": [terms] if isinstance(terms, str) else terms,
                }
            )
        return _orjson_dumps(conditions).decode("utf-8")

    @field_validator("category_ids", mode="before")
    @classmethod
    def _validate_category_ids(cls, v) -> str | None:
        if v is None:
            return None
        ids = utils.validate_array_of_unsigned_int(v, "产品分类IDs category_ids")
        return ",".join(map(str, ids))

    @field_validator("brand_ids", mode="before")
    @classmethod
    def _validate_brand_ids(cls, v) -> str | None:
        if v is None:
            return None
        ids = utils.validate_array_of_unsigned_int(v, "产品品牌IDs brand_ids")
        return ",".join(map(str, ids))

    @field_validator("operator_ids", mode="before")
    @classmethod
    def _validate_operator_ids(cls, v) -> str | None:
        if v is None:
            return None
        ids = utils.validate_array_of_unsigned_int(v, "产品负责人IDs operator_ids")
        return ",".join(map(str, ids)) if ids else None



# . AWD Inventory --------------------------------------------------------------------------------------------------------------
class AwdInventory(PageOffsetAndLength):
    """查询AWD仓库库存参数"""

    length: Optional[NonNegativeInt] = Field(
        description="每页请求的记录数，领星上限为 200。",
        examples=[20],
        # - - - - - - - - - -
        default=None,
    )

    search_field: Optional[NonEmptyStr] = Field(
        description="普通搜索字段，可选 msku、lsku、fnsku、product_name、asin、parent_asin、spu 或 spu_name；按字段搜索时同时传 search_value，不搜索时可省略。",
        examples=["msku"],
        # - - - - - - - - - -
        default=None,
    )
    search_value: Optional[NonEmptyStr] = Field(
        description="普通搜索值，按 search_field 指定的字段匹配；不搜索时可省略。",
        examples=["AWD-SKU-001"],
        # - - - - - - - - - -
        default=None,
    )
    warehouse_ids: Optional[str] = Field(
        description="领星 AWD 仓库 ID，可传单个 ID 或列表；不是店铺 ID。 [原参数 'wids']",
        examples=[9901],
        # - - - - - - - - - -
        default=None,
        alias="wids",
    )
    category_ids: Optional[str] = Field(
        description="商品分类 ID，可传单个 ID 或列表。 [原参数 'cid']",
        examples=[None],
        # - - - - - - - - - -
        default=None,
        alias="cid",
    )
    brand_ids: Optional[str] = Field(
        description="商品品牌 ID，可传单个 ID 或列表。 [原参数 'bid']",
        examples=[7701],
        # - - - - - - - - - -
        default=None,
        alias="bid",
    )
    operator_ids: Optional[str] = Field(
        description="ASIN 负责人 UID，可传单个 UID 或列表。 [原参数 'asin_principal']",
        examples=[None],
        # - - - - - - - - - -
        default=None,
        alias="asin_principal",
    )
    attr_value_id: Optional[NonNegativeInt] = Field(
        description="SPU 商品属性值 ID。 [原参数 'attribute']",
        examples=[None],
        # - - - - - - - - - -
        default=None,
        alias="attribute",
    )
    status: Optional[NonNegativeInt] = Field(
        description="单个在售状态，0 为停售，1 为在售。",
        examples=[1],
        # - - - - - - - - - -
        default=None,
    )
    exclude_zero_stock: Optional[NonNegativeInt] = Field(
        description="是否隐藏零库存行，0 为不隐藏，1 为隐藏；传 None 时使用接口默认行为。 [原参数 'is_hide_zero_stock']",
        examples=[1],
        # - - - - - - - - - -
        default=0,
        alias="is_hide_zero_stock",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("search_field", mode="before")
    @classmethod
    def _validate_search_field(cls, v) -> str | None:
        if v is None:
            return None
        if v == "msku":
            return "seller_sku"
        if v == "lsku":
            return "sku"
        return v

    @field_validator("warehouse_ids", mode="before")
    @classmethod
    def _validate_warehouse_ids(cls, v) -> str | None:
        if v is None:
            return None
        ids = utils.validate_array_of_unsigned_int(v, "AWD仓库ID warehouse_ids")
        return ",".join(map(str, ids))

    @field_validator("category_ids", mode="before")
    @classmethod
    def _validate_category_ids(cls, v) -> str | None:
        if v is None:
            return None
        ids = utils.validate_array_of_unsigned_int(v, "产品分类IDs category_ids")
        return ",".join(map(str, ids))

    @field_validator("brand_ids", mode="before")
    @classmethod
    def _validate_brand_ids(cls, v) -> str | None:
        if v is None:
            return None
        ids = utils.validate_array_of_unsigned_int(v, "产品品牌IDs brand_ids")
        return ",".join(map(str, ids))

    @field_validator("operator_ids", mode="before")
    @classmethod
    def _validate_operator_ids(cls, v) -> str | None:
        if v is None:
            return None
        ids = utils.validate_array_of_unsigned_int(v, "产品负责人IDs operator_ids")
        return ",".join(map(str, ids))


# . Seller Inventory -----------------------------------------------------------------------------------------------------------
class SellerInventory(PageOffsetAndLength):
    """卖家(本地/海外)仓库库存参数"""

    warehouse_ids: Optional[str] = Field(
        description="领星仓库 ID，可传单个 ID 或非空列表；传 None 不筛选。 [原参数 'wid']",
        examples=[880002],
        # - - - - - - - - - -
        default=None,
        alias="wid",
    )
    lsku: Optional[NonEmptyStr] = Field(
        description="单个领星本地 SKU，由领星做模糊搜索；传 None 不筛选，不接受空字符串或纯空白。 [原参数 'sku']",
        examples=['DEMO-LX-SKU-0001'],
        # - - - - - - - - - -
        default=None,
        alias="sku",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("warehouse_ids", mode="before")
    @classmethod
    def _validate_warehouse_ids(cls, v) -> str | None:
        if v is None:
            return None
        ids = utils.validate_array_of_unsigned_int(v, "仓库ID warehouse_ids")
        return ",".join(map(str, ids))


# . Seller Inventory Bin -------------------------------------------------------------------------------------------------------
class SellerInventoryBins(PageOffsetAndLength):
    """卖家(本地/海外)仓库库存货架(仓位)参数"""

    warehouse_ids: Optional[str] = Field(
        description="领星仓库 ID，可传单个 ID 或非空列表；传 None 不按仓库筛选。 [原参数 'wid']",
        examples=[881001],
        # - - - - - - - - - -
        default=None,
        alias="wid",
    )
    bin_types: Optional[str] = Field(
        description="仓位类型，可传单个值或非空列表；1 待检暂存、2 可用暂存、3 次品暂存、4 拣货暂存、5 可用、6 次品；传 None 不按类型筛选。 [原参数 'bin_type_list']",
        examples=[[1]],
        # - - - - - - - - - -
        default=None,
        alias="bin_type_list",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("warehouse_ids", mode="before")
    @classmethod
    def _validate_warehouse_ids(cls, v) -> str | None:
        if v is None:
            return None
        ids = utils.validate_array_of_unsigned_int(v, "仓库ID warehouse_ids")
        return ",".join(map(str, ids))

    @field_validator("bin_types", mode="before")
    @classmethod
    def _validate_bin_types(cls, v) -> str | None:
        if v is None:
            return None
        types = utils.validate_array_of_unsigned_int(v, "仓库货架(仓位)类型 bin_types")
        return ",".join(map(str, types)) if types else None


# . Seller Inventory Batch -----------------------------------------------------------------------------------------------------
class SellerInventoryBatches(PageOffsetAndLength):
    """卖家仓库批次明细的查询条件。"""

    warehouse_ids: Optional[str] = Field(
        description="按领星仓库 ID 筛选，可传单个 ID 或非空列表；多个仓库取并集。 [原参数 'wids']",
        examples=[885002],
        # - - - - - - - - - -
        default=None,
        alias="wids",
    )
    search_field: Optional[NonEmptyStr] = Field(
        description="搜索字段，与 search_value 一起传入；可选 msku（亚马逊卖家 SKU）、lsku（领星本地 SKU）、fnsku（FNSKU）、product_name（商品名称）、transaction_number（单据号）、batch_number（批次号）、source_batch_number（源头批次号）、purchase_plan_number（采购计划单号）、purchase_number（采购单号）、receiving_number（收货单号）。",
        examples=["purchase_number"],
        # - - - - - - - - - -
        default=None,
    )
    search_value: Optional[NonEmptyStr] = Field(
        description="与 search_field 对应的搜索值；首尾空白不影响搜索，不接受空字符串或纯空白。",
        examples=["PO25010100001"],
        # - - - - - - - - - -
        default=None,
    )
    transaction_types: Optional[str] = Field(
        description="按入库主类型筛选，可传单个编号或非空列表；多个类型取并集。16 换标入库、17 加工入库、18 拆分入库、19 其他入库、22 采购入库、23 委外入库、24 调拨入库、25 盘盈入库、26 退货入库、27 移除入库、45 赠品入库。 [原参数 'stock_in_type_list']",
        examples=[25],
        # - - - - - - - - - -
        default=None,
        alias="stock_in_type_list",
    )
    exclude_zero_stock: Optional[NonNegativeInt] = Field(
        description="是否排除零库存批次：0 保留，1 排除；省略时按领星默认筛选。 [原参数 'show_zero_stock']",
        examples=[0],
        # - - - - - - - - - -
        default=0,
        alias="show_zero_stock",
        ge=0,
        le=1,
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("search_field", mode="before")
    @classmethod
    def _validate_search_field(cls, v) -> str | None:
        if v is None:
            return None
        if v == "seller_sku":
            return "msku"
        if v == "lsku":
            return "sku"
        if v == "transaction_number":
            return "order_sn"
        if v == "purchase_plan_number":
            return "purchase_plan"
        if v == "purchase_number":
            return "purchase_order"
        if v == "receiving_number":
            return "receipt_order"
        return v

    @field_validator("warehouse_ids", mode="before")
    @classmethod
    def _validate_warehouse_ids(cls, v) -> str | None:
        if v is None:
            return None
        ids = utils.validate_array_of_unsigned_int(v, "仓库ID warehouse_ids")
        return ",".join(map(str, ids))

    @field_validator("transaction_types", mode="before")
    @classmethod
    def _validate_transaction_types(cls, v) -> str | None:
        if v is None:
            return None
        types = utils.validate_array_of_unsigned_int(v, "出入库类型 transaction_types")
        return ",".join(map(str, types)) if types else None

    @field_validator("exclude_zero_stock", mode="after")
    @classmethod
    def _validate_exclude_zero_stock(cls, v: None | int) -> int | None:
        return None if v is None else 0 if v else 1


# . Seller Inventory Records ---------------------------------------------------------------------------------------------------
class SellerInventoryRecords(PageOffsetAndLength):
    """查询卖家(本地/海外)仓库出入库批次记录参数"""

    warehouse_ids: Optional[str] = Field(
        description="按领星仓库 ID 筛选，可传单个 ID 或非空列表；多个仓库取并集。 [原参数 'wid_list']",
        examples=[8101],
        # - - - - - - - - - -
        default=None,
        alias="wid_list",
    )
    search_field: Optional[NonEmptyStr] = Field(
        description="搜索字段，与 search_value 一起传入；可选 msku（亚马逊卖家 SKU）、lsku（领星本地 SKU）、fnsku（FNSKU）、product_name（商品名称）、transaction_number（单据号）、batch_number（批次号）、source_batch_number（源头批次号）、purchase_plan_number（采购计划单号）、purchase_number（采购单号）、receiving_number（收货单号）。",
        examples=["purchase_number"],
        # - - - - - - - - - -
        default=None,
    )
    search_value: Optional[NonEmptyStr] = Field(
        description="与 search_field 对应的搜索值；首尾空白不影响搜索，不接受空字符串或纯空白。",
        examples=["PO800000004"],
        # - - - - - - - - - -
        default=None,
    )
    transaction_types: Optional[str] = Field(
        description="按流水主类型筛选，可传单个编号或非空列表；多个类型取并集。16 换标入库、17 加工入库、18 拆分入库、19 其他入库、22 采购入库、23 委外入库、24 调拨入库、25 盘盈入库、26 退货入库、27 移除入库、28 采购质检、29 委外质检、32 委外出库、33 盘亏出库、34 换标出库、35 加工出库、36 拆分出库、37 FBA 出库、38 FBM 出库、39 退货出库、41 调拨出库、42 其他出库、45 赠品入库、46 赠品质检入库、47 VC-PO 出库、48 VC-DF 出库、49 Temu 出库、65 WFS 出库、71 采购上架、72 委外上架、73 赠品上架、201 期初成本调整、202 尾差成本调整。 [原参数 'statement_type_list']",
        examples=[22],
        # - - - - - - - - - -
        default=None,
        alias="statement_type_list",
    )
    date_type: SELLER_INVENTORY_DATE_TYPE | None = Field(
        description="日期筛选依据：transaction_time 为流水操作时间，update_time 为流水更新时间。建议与起止日期一起传。 [原参数 'time_filter_field']",
        examples=["transaction_time"],
        # - - - - - - - - - -
        default=None,
        serialization_alias="time_filter_field",
    )
    start_date: Optional[NonEmptyStr] = Field(
        description="筛选起始日期；可传日期字符串、date 或 datetime，发送格式为 YYYY-MM-DD。",
        examples=["2026-11-27"],
        # - - - - - - - - - -
        default=None,
    )
    end_date: Optional[NonEmptyStr] = Field(
        description="筛选结束日期；可传日期字符串、date 或 datetime，发送格式为 YYYY-MM-DD。",
        examples=["2026-11-27"],
        # - - - - - - - - - -
        default=None,
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("search_field", mode="before")
    @classmethod
    def _validate_search_field(cls, v) -> str | None:
        if v is None:
            return None
        if v == "seller_sku":
            return "msku"
        if v == "lsku":
            return "sku"
        if v == "transaction_number":
            return "order_sn"
        if v == "purchase_plan_number":
            return "purchase_plan"
        if v == "purchase_number":
            return "purchase_order"
        if v == "receiving_number":
            return "receipt_order"
        return v

    @field_validator("warehouse_ids", mode="before")
    @classmethod
    def _validate_warehouse_ids(cls, v) -> str | None:
        if v is None:
            return None
        ids = utils.validate_array_of_unsigned_int(v, "仓库ID warehouse_ids")
        return ",".join(map(str, ids))

    @field_validator("transaction_types", mode="before")
    @classmethod
    def _validate_transaction_types(cls, v) -> str | None:
        if v is None:
            return None
        types = utils.validate_array_of_unsigned_int(v, "出入库类型 transaction_types")
        return ",".join(map(str, types)) if types else None

    @field_serializer("date_type", when_used="unless-none")
    def _serialize_date_type(self, value: SELLER_INVENTORY_DATE_TYPE) -> str:
        return "operate_time" if value == "transaction_time" else value

    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def _validate_date(cls, v: object, info: ValidationInfo) -> str | None:
        if v is None:
            return None
        dt = utils.validate_datetime(v, False, "筛选日期 %s" % info.field_name)
        return "%04d-%02d-%02d" % (dt.year, dt.month, dt.day)


# . Seller Inventory Operations ------------------------------------------------------------------------------------------------
class SellerInventoryOperations(PageOffsetAndLength):
    """卖家(本地/海外)仓库库存操作流水参数"""

    warehouse_ids: Optional[str] = Field(
        description="按仓库 ID 筛选，可传一个 ID 或非空列表；同一维度内多个仓库取并集。 [原参数 'wids']",
        examples=[8101],
        # - - - - - - - - - -
        default=None,
        alias="wids",
    )
    transaction_types: Optional[str] = Field(
        description="按流水主类型筛选，可传一个编号或非空列表；多个主类型取并集，与子类型或仓库筛选同时使用时取交集。常用编号包括 22 采购入库、28 采购质检、33 盘亏出库、38 FBM 出库、100 锁定流水。 [原参数 'types']",
        examples=[22],
        # - - - - - - - - - -
        default=None,
        alias="types",
    )
    transaction_subtypes: Optional[str] = Field(
        description="按流水子类型筛选，可传一个编号或非空列表；多个子类型取并集，同时传主类型时须满足两者，例如主类型 38 和子类型 3801；不匹配时没有结果。 [原参数 'sub_types']",
        examples=[10009],
        # - - - - - - - - - -
        default=None,
        alias="sub_types",
    )
    start_date: Optional[NonEmptyStr] = Field(
        description="操作起始日期，接受日期字符串、date 或 datetime，按输入的日历日发送为 YYYY-MM-DD；与结束日期一起传才可可靠筛选。",
        examples=["2026-11-27"],
        # - - - - - - - - - -
        default=None,
    )
    end_date: Optional[NonEmptyStr] = Field(
        description="操作结束日期，接受日期字符串、date 或 datetime，按输入的日历日发送为 YYYY-MM-DD；与起始日期一起传。领星文档写结束日不包含，若需要严格截止，请复核返回的操作时间。",
        examples=["2026-11-28"],
        # - - - - - - - - - -
        default=None,
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("warehouse_ids", mode="before")
    @classmethod
    def _validate_warehouse_ids(cls, v) -> str | None:
        if v is None:
            return None
        ids = utils.validate_array_of_unsigned_int(v, "仓库ID warehouse_ids")
        return ",".join(map(str, ids))

    @field_validator("transaction_types", mode="before")
    @classmethod
    def _validate_transaction_types(cls, v) -> str | None:
        if v is None:
            return None
        types = utils.validate_array_of_unsigned_int(v, "出入库类型 transaction_types")
        return ",".join(map(str, types)) if types else None

    @field_validator("transaction_subtypes", mode="before")
    @classmethod
    def _validate_transaction_subtypes(cls, v: object) -> str | None:
        if v is None:
            return None
        subtypes = utils.validate_array_of_unsigned_int(
            v, "出入库子类型 transaction_subtypes"
        )
        return ",".join(map(str, subtypes)) if subtypes else None

    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def _validate_date(cls, v: Optional[str], info: ValidationInfo) -> str | None:
        if v is None:
            return None
        dt = utils.validate_datetime(v, False, "操作时间 %s" % info.field_name)
        return "%04d-%02d-%02d" % (dt.year, dt.month, dt.day)


# . Seller Inventory Bin Records -----------------------------------------------------------------------------------------------
class SellerInventoryBinRecords(PageOffsetAndLength):
    """查询卖家(本地/海外)仓库货架(仓位)出入流水参数"""

    warehouse_ids: Optional[str] = Field(
        description="按仓库 ID 筛选，可传一个 ID 或非空列表；多个 ID 取并集。 [原参数 'wid']",
        examples=[890101],
        # - - - - - - - - - -
        default=None,
        alias="wid",
    )
    transaction_types: Optional[str] = Field(
        description="按流水类型筛选，可传一个编号或非空列表；多个编号取并集，与仓库和仓位类型筛选取交集。 [原参数 'type']",
        examples=[22],
        # - - - - - - - - - -
        default=None,
        alias="type",
    )
    bin_types: Optional[str] = Field(
        description="按仓位类型筛选，可传一个类型编号或非空列表；多个编号取并集，不填写具体仓位 ID。1 待检暂存、2 可用暂存、3 次品暂存、4 拣货暂存、5 可用、6 次品。 [原参数 'bin_type_list']",
        examples=[1],
        # - - - - - - - - - -
        default=None,
        alias="bin_type_list",
    )
    start_date: Optional[NonEmptyStr] = Field(
        description="操作起始日期，接受日期字符串、date 或 datetime，按输入的日历日发送为 YYYY-MM-DD；与结束日期一起传，单独传不缩小日期范围。",
        examples=["2024-08-06"],
        # - - - - - - - - - -
        default=None,
    )
    end_date: Optional[NonEmptyStr] = Field(
        description="操作结束日期，接受日期字符串、date 或 datetime，按输入的日历日发送为 YYYY-MM-DD；与起始日期一起传。同日查询可将两端设为同一天；领星文档写结束日不包含，需严格截止时按返回时间复核。",
        examples=["2024-08-07"],
        # - - - - - - - - - -
        default=None,
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("warehouse_ids", mode="before")
    @classmethod
    def _validate_warehouse_ids(cls, v) -> str | None:
        if v is None:
            return None
        ids = utils.validate_array_of_unsigned_int(v, "仓库ID warehouse_ids")
        return ",".join(map(str, ids))

    @field_validator("transaction_types", mode="before")
    @classmethod
    def _validate_transaction_types(cls, v) -> str | None:
        if v is None:
            return None
        types = utils.validate_array_of_unsigned_int(v, "出入库类型 transaction_types")
        return ",".join(map(str, types)) if types else None

    @field_validator("bin_types", mode="before")
    @classmethod
    def _validate_bin_types(cls, v) -> str | None:
        if v is None:
            return None
        types = utils.validate_array_of_unsigned_int(v, "仓库货架(仓位)类型 bin_types")
        return ",".join(map(str, types)) if types else None

    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def _validate_date(cls, v: Optional[str], info: ValidationInfo) -> str | None:
        if v is None:
            return None
        dt = utils.validate_datetime(v, False, "操作时间 %s" % info.field_name)
        return "%04d-%02d-%02d" % (dt.year, dt.month, dt.day)
