# -*- coding: utf-8 -*-
from __future__ import annotations

from pydantic import BaseModel, Field, field_validator, model_validator
from lingxingapi import errors
from lingxingapi.base.schema import ResponseV1, ResponseV2, FlattenDataRecords
from lingxingapi.fields import FloatOrNone2Zero, IntOrNone2Zero, StrOrNone2Blank


# Share ------------------------------------------------------------------------------------------------------------------------
class BaseItem(BaseModel):
    """基础商品信息"""

    asin: StrOrNone2Blank = Field(
        description="亚马逊ASIN",
        examples=["A0AAAAAAW3"],
    )
    parent_asin: StrOrNone2Blank = Field(
        description="父ASIN [原字段 'parentAsin']",
        examples=["A0AAAAAAW3"],
        # - - - - - - - - - -
        validation_alias="parentAsin",
    )
    msku: StrOrNone2Blank = Field(
        description="亚马逊SKU",
        examples=["000-00-AAAA-AA-000AA-AAAA-AA-AAA-B"],
    )
    lsku: StrOrNone2Blank = Field(
        description="领星本地SKU [原字段 'sku']",
        examples=["000-00-AAAA-AA-000AA-AAAA-AA-AAA-B"],
        # - - - - - - - - - -
        validation_alias="sku",
    )
    fnsku: StrOrNone2Blank = Field(
        description="亚马逊FNSKU",
        examples=["A000A00021"],
    )
    product_name: StrOrNone2Blank = Field(
        description="领星本地商品名称 [原字段 'productName']",
        examples=["示名名"],
        # - - - - - - - - - -
        validation_alias="productName",
    )
    title: StrOrNone2Blank = Field(
        description="商品标题",
        examples=["000aa Aaa Aaaaaaaaaa aaa AA Aaaaaaar"],
    )
    thumbnail_url: StrOrNone2Blank = Field(
        description="商品缩略图 [原字段 'url']",
        examples=["https://a.aaaaa-aaaaaa.aaa/aaaaaa/A/00Aa0aaAA0A._AA27_.jpg"],
        # - - - - - - - - - -
        validation_alias="url",
    )


# FBA - FBA货件 (STA) ----------------------------------------------------------------------------------------------------------
# . STA Plans
class StaPlanShipment(BaseModel):
    """亚马逊STA计划货件"""

    shipment_id: str = Field(
        description="货件ID [原字段 'shipmentId']",
        examples=["sh00000a00-a0a0-0a0a-a0a0-00aa00a00022"],
        # - - - - - - - - - -
        validation_alias="shipmentId",
    )
    shipment_confirmation_id: str = Field(
        description="货件确认ID [原字段 'shipmentConfirmationId']",
        examples=["FBA00A0AAAAB"],
        # - - - - - - - - - -
        validation_alias="shipmentConfirmationId",
    )
    shipment_status: str = Field(
        description="货件状态 [原字段 'status']",
        examples=["SHIPPED"],
        # - - - - - - - - - -
        default="",
        validation_alias="status",
    )
    pick_up_id: StrOrNone2Blank = Field(
        description="取件ID [原字段 'pickUpId']",
        examples=["AAA00A0AAAAC"],
        # - - - - - - - - - -
        validation_alias="pickUpId",
    )
    freight_bill_number: StrOrNone2Blank = Field(
        description="运单号 [原字段 'freightBillNumber']",
        examples=["0000000002"],
        # - - - - - - - - - -
        validation_alias="freightBillNumber",
    )


class StaItem(BaseItem):
    """亚马逊STA计划货件商品"""

    prep_owner: StrOrNone2Blank = Field(
        description="预处理方 [原字段 'prepOwner']",
        examples=["SELLER"],
        # - - - - - - - - - -
        validation_alias="prepOwner",
    )
    label_owner: StrOrNone2Blank = Field(
        description="标签处理方 [原字段 'labelOwner']",
        examples=["SELLER"],
        # - - - - - - - - - -
        validation_alias="labelOwner",
    )
    expiration_date: StrOrNone2Blank = Field(
        description="有效日期 [原字段 'expiration']",
        examples=["2025-05-30"],
        # - - - - - - - - - -
        validation_alias="expiration",
    )


class StaPlanItem(StaItem):
    """亚马逊STA计划货件商品"""

    item_qty: int = Field(
        description="货件申报数量 [原字段 'quantity']",
        examples=[234],
        # - - - - - - - - - -
        validation_alias="quantity",
    )


class StaPlan(BaseModel):
    """亚马逊STA计划"""

    sid: int = Field(
        description="领星店铺ID",
        examples=[1131],
    )
    inbound_plan_id: str = Field(
        description="STA计划ID [原字段 'inboundPlanId']",
        examples=["wfa00000a0-a000-0000-0000-aaa0000aa02e"],
        # - - - - - - - - - -
        validation_alias="inboundPlanId",
    )
    plan_name: str = Field(
        description="STA计划名称 [原字段 'planName']",
        examples=["00000000,000aa-0示-示称"],
        # - - - - - - - - - -
        validation_alias="planName",
    )
    status: str = Field(
        description="计划状态",
        examples=["SHIPPED"],
    )
    position_type: str = Field(
        description="分仓类型 (1: 先装箱再分仓, 2: 先分仓再装箱) [原字段 'positionType']",
        examples=["1"],
        # - - - - - - - - - -
        validation_alias="positionType",
    )
    create_time: str = Field(
        description="创建时间 [原字段 'gmtCreate']",
        examples=["2024-12-17 09:51"],
        # - - - - - - - - - -
        validation_alias="gmtCreate",
    )
    plan_create_time: str = Field(
        description="计划创建时间 [原字段 'planCreateTime']",
        examples=["2024-12-17 09:51"],
        # - - - - - - - - - -
        validation_alias="planCreateTime",
    )
    update_time: str = Field(
        description="更新时间 [原字段 'gmtModified']",
        examples=["2025-04-29 21:14"],
        # - - - - - - - - - -
        validation_alias="gmtModified",
    )
    plan_update_time: str = Field(
        description="计划更新时间 [原字段 'planUpdateTime']",
        examples=["2024-12-18 11:56"],
        # - - - - - - - - - -
        validation_alias="planUpdateTime",
    )
    shipments: list[StaPlanShipment] = Field(
        description="货件列表 [原字段 'shipmentList']",
        examples=[
            [
                {
                    "shipment_id": "sh00000a00-a0a0-0a0a-a0a0-00aa00a00022",
                    "shipment_confirmation_id": "FBA00A0AAAAB",
                    "shipment_status": "",
                    "pick_up_id": "AAA00A0AAAAC",
                    "freight_bill_number": "0000000002",
                },
            ],
        ],
        # - - - - - - - - - -
        validation_alias="shipmentList",
    )
    items: list[StaPlanItem] = Field(
        description="计划商品列表 [原字段 'inboundPlanItemList']",
        examples=[
            [
                {
                    "asin": "A0AAAAAAW3",
                    "parent_asin": "A0AAAAAAW3",
                    "msku": "000-00-AAAA-AA-000AA-AAAA-AA-AAA-B",
                    "lsku": "000-00-AAAA-AA-000AA-AAAA-AA-AAA-B",
                    "fnsku": "A000A00021",
                    "product_name": "示名名",
                    "title": "000aa Aaa Aaaaaaaaaa aaa AA Aaaaaaar",
                    "thumbnail_url": "https://a.aaaaa-aaaaaa.aaa/aaaaaa/A/00Aa0aaAA0A._AA27_.jpg",
                    "prep_owner": "SELLER",
                    "label_owner": "SELLER",
                    "expiration_date": "2025-05-30",
                    "item_qty": 234,
                },
            ],
        ],
        # - - - - - - - - - -
        validation_alias="inboundPlanItemList",
    )


class StaPlans(ResponseV2, FlattenDataRecords):
    """亚马逊STA计划列表"""

    data: list[StaPlan] = Field(
        description="STA计划列表 [原字段 'data.records']",
        examples=[
            [
                {
                    "sid": 1131,
                    "inbound_plan_id": "wfa00000a0-a000-0000-0000-aaa0000aa02e",
                    "plan_name": "00000000,000aa-0示-示称",
                    "status": "SHIPPED",
                    "position_type": "1",
                    "create_time": "2024-12-17 09:51",
                    "plan_create_time": "2024-12-17 09:51",
                    "update_time": "2025-04-29 21:14",
                    "plan_update_time": "2024-12-18 11:56",
                    "shipments": [
                        {
                            "shipment_id": "sh00000a00-a0a0-0a0a-a0a0-00aa00a00022",
                            "shipment_confirmation_id": "FBA00A0AAAAB",
                            "shipment_status": "",
                            "pick_up_id": "AAA00A0AAAAC",
                            "freight_bill_number": "0000000002",
                        },
                    ],
                    "items": [
                        {
                            "asin": "A0AAAAAAW3",
                            "parent_asin": "A0AAAAAAW3",
                            "msku": "000-00-AAAA-AA-000AA-AAAA-AA-AAA-B",
                            "lsku": "000-00-AAAA-AA-000AA-AAAA-AA-AAA-B",
                            "fnsku": "A000A00021",
                            "product_name": "示名名",
                            "title": "000aa Aaa Aaaaaaaaaa aaa AA Aaaaaaar",
                            "thumbnail_url": "https://a.aaaaa-aaaaaa.aaa/aaaaaa/A/00Aa0aaAA0A._AA27_.jpg",
                            "prep_owner": "SELLER",
                            "label_owner": "SELLER",
                            "expiration_date": "2025-05-30",
                            "item_qty": 234,
                        },
                    ],
                },
            ],
        ],
    )


# . STA Plan Detail
class StaPlanAddress(BaseModel):
    """亚马逊STA计划发货地址"""

    # 国家代码 [原字段 'countryCode']
    country_code: str = Field(
        description="国家代码 [原字段 'countryCode']",
        examples=["GB"],
        # - - - - - - - - - -
        validation_alias="countryCode",
    )
    # 国家名称 [原字段 'countryName']
    country: str = Field(
        description="国家名称 [原字段 'countryName']",
        examples=["GB"],
        # - - - - - - - - - -
        validation_alias="countryName",
    )
    # 州或省代码 [原字段 'stateOrProvinceCode']
    state: str = Field(
        description="州或省代码 [原字段 'stateOrProvinceCode']",
        examples=["AAAAAAAA AAAAAAG"],
        # - - - - - - - - - -
        validation_alias="stateOrProvinceCode",
    )
    # 城市
    city: str = Field(
        description="城市",
        examples=["AAAAAAB"],
    )
    # 发货地址行1 [原字段 'addressLine1']
    address_line1: str = Field(
        description="发货地址行1 [原字段 'addressLine1']",
        examples=["AAAAAAAAAA AAAAAI"],
        # - - - - - - - - - -
        validation_alias="addressLine1",
    )
    # 发货地址行2 [原字段 'addressLine2']
    address_line2: StrOrNone2Blank = Field(
        description="发货地址行2 [原字段 'addressLine2']",
        examples=["AAAA 000, 0/A, 007"],
        # - - - - - - - - - -
        validation_alias="addressLine2",
    )
    # 邮政编码 [原字段 'postalCode']
    postcode: str = Field(
        description="邮政编码 [原字段 'postalCode']",
        examples=["AA0 0AE"],
        # - - - - - - - - - -
        validation_alias="postalCode",
    )
    # 发货人姓名 [原字段 'shipperName']
    shipper_name: str = Field(
        description="发货人姓名 [原字段 'shipperName']",
        examples=["AAAA AAAA AAAAAAAD"],
        # - - - - - - - - - -
        validation_alias="shipperName",
    )
    # 电子邮件
    email: str = Field(
        description="电子邮件",
        examples=["AAAAAAAAA000000-AA@aaaaaaa.aab"],
        # - - - - - - - - - -
        validation_alias="email",
    )
    # 电话号码 [原字段 'phoneNumber']
    phone: str = Field(
        description="电话号码 [原字段 'phoneNumber']",
        examples=["+000000000001"],
        # - - - - - - - - - -
        validation_alias="phoneNumber",
    )


class StaPlanDetail(BaseModel):
    """亚马逊STA计划详情"""

    # STA计划ID [原字段 'inboundPlanId']
    inbound_plan_id: str = Field(
        description="STA计划ID [原字段 'inboundPlanId']",
        examples=["wfa0000aa0-a000-00a0-a0a0-aa0aaaaa0ab3"],
        # - - - - - - - - - -
        validation_alias="inboundPlanId",
    )
    # 计划名称 [原字段 'planName']
    plan_name: str = Field(
        description="计划名称 [原字段 'planName']",
        examples=["00000000,000aa-0示-示称"],
        # - - - - - - - - - -
        validation_alias="planName",
    )
    # 计划状态
    status: str = Field(
        description="计划状态",
        examples=["SHIPPED"],
    )
    # 分仓类型 (1: 先装箱再分仓, 2: 先分仓再装箱)
    position_type: str = Field(
        description="分仓类型 (1: 先装箱再分仓, 2: 先分仓再装箱) [原字段 'positionType']",
        examples=["2"],
        # - - - - - - - - - -
        validation_alias="positionType",
    )
    # 创建时间 [原字段 'gmtCreate']
    create_time: str = Field(
        description="创建时间 [原字段 'gmtCreate']",
        examples=["2026-08-19 15:16"],
        # - - - - - - - - - -
        validation_alias="gmtCreate",
    )
    # 计划创建时间 [原字段 'planCreateTime']
    plan_create_time: str = Field(
        description="计划创建时间 [原字段 'planCreateTime']",
        examples=["2026-08-19 14:38"],
        # - - - - - - - - - -
        validation_alias="planCreateTime",
    )
    # 更新时间 [原字段 'gmtModified']
    update_time: str = Field(
        description="更新时间 [原字段 'gmtModified']",
        examples=["2026-08-30 13:58"],
        # - - - - - - - - - -
        validation_alias="gmtModified",
    )
    # 计划更新时间 [原字段 'planUpdateTime']
    plan_update_time: str = Field(
        description="计划更新时间 [原字段 'planUpdateTime']",
        examples=["2026-08-29 12:54"],
        # - - - - - - - - - -
        validation_alias="planUpdateTime",
    )
    # 货件列表 [原字段 'shipmentList']
    shipments: list[StaPlanShipment] = Field(
        description="货件列表 [原字段 'shipmentList']",
        examples=[
            [
                {
                    "shipment_id": "sh00000a00-a0a0-0a0a-a0a0-00aa00a00022",
                    "shipment_confirmation_id": "FBA00A0AAAAB",
                    "shipment_status": "SHIPPED",
                    "pick_up_id": "AAA00A0AAAAC",
                    "freight_bill_number": "0000000002",
                },
            ],
        ],
        # - - - - - - - - - -
        validation_alias="shipmentList",
    )
    # 发货地址 [原字段 'addressVO']
    shipment_address: StaPlanAddress = Field(
        description="发货地址 [原字段 'addressVO']",
        examples=[
            {
                "country_code": "GB",
                "country": "GB",
                "state": "AAAAAAAA AAAAAAG",
                "city": "AAAAAAB",
                "address_line1": "AAAAAAAAAA AAAAAI",
                "address_line2": "AAAA 000, 0/A, 007",
                "postcode": "AA0 0AE",
                "shipper_name": "AAAA AAAA AAAAAAAD",
                "email": "AAAAAAAAA000000-AA@aaaaaaa.aab",
                "phone": "+000000000001",
            },
        ],
        # - - - - - - - - - -
        validation_alias="addressVO",
    )
    # 计划商品列表 [原字段 'productList']
    items: list[StaPlanItem] = Field(
        description="计划商品列表 [原字段 'productList']",
        examples=[
            [
                {
                    "asin": "A0AAAAAAW3",
                    "parent_asin": "A0AAAAAAW3",
                    "msku": "000-00-AAAA-AA-000AA-AAAA-AA-AAA-B",
                    "lsku": "000-00-AAAA-AA-000AA-AAAA-AA-AAA-B",
                    "fnsku": "A000A00021",
                    "product_name": "示名名",
                    "title": "000aa Aaa Aaaaaaaaaa aaa AA Aaaaaaar",
                    "thumbnail_url": "https://a.aaaaa-aaaaaa.aaa/aaaaaa/A/00Aa0aaAA0A._AA27_.jpg",
                    "prep_owner": "SELLER",
                    "label_owner": "SELLER",
                    "expiration_date": "2025-05-30",
                    "item_qty": 234,
                },
            ],
        ],
        # - - - - - - - - - -
        validation_alias="productList",
    )


class StaPlanDetailData(ResponseV2):

    data: StaPlanDetail = Field(
        description="STA计划详情",
        examples=[
            {
                "inbound_plan_id": "wfa0000aa0-a000-00a0-a0a0-aa0aaaaa0ab3",
                "plan_name": "",
                "status": "SHIPPED",
                "position_type": "2",
                "create_time": "2026-08-19 15:16",
                "plan_create_time": "2026-08-19 14:38",
                "update_time": "2026-08-30 13:58",
                "plan_update_time": "2026-08-29 12:54",
                "shipments": [
                    {
                        "shipment_id": "sh00000a00-a0a0-0a0a-a0a0-00aa00a00022",
                        "shipment_confirmation_id": "FBA00A0AAAAB",
                        "shipment_status": "SHIPPED",
                        "pick_up_id": "AAA00A0AAAAC",
                        "freight_bill_number": "0000000002",
                    },
                ],
                "shipment_address": {
                    "country_code": "GB",
                    "country": "GB",
                    "state": "AAAAAAAA AAAAAAG",
                    "city": "AAAAAAB",
                    "address_line1": "AAAAAAAAAA AAAAAI",
                    "address_line2": "AAAA 000, 0/A, 007",
                    "postcode": "AA0 0AE",
                    "shipper_name": "AAAA AAAA AAAAAAAD",
                    "email": "AAAAAAAAA000000-AA@aaaaaaa.aab",
                    "phone": "+000000000001",
                },
                "items": [
                    {
                        "asin": "A0AAAAA230",
                        "parent_asin": "A0AAAAA230",
                        "msku": "000-000-AA-000AA-0A-AA-AA-Aex",
                        "lsku": "000-000-AA-000AA-0A-AA-AA-Abe",
                        "fnsku": "A000AAAA0I",
                        "product_name": "000-AA-A0AAAAA027",
                        "title": "000AA Aaa Aaaaaaaaaa, 000AA aaa AA 000 Aaa Aaaaaaaaaa Aaaaaaaaaaa aaa AA 000 aaa AaaaAaa 0000 0000 0000a 0000a Aaaaaaa Aaaa 0000 0000a Aaaa 0000 0000a 0000a 0000a Aaaa Aaa 0000(0 Aaaaj)",
                        "thumbnail_url": "https://a.aaaaa-aaaaaa.aaa/aaaaaa/A/000aaa0aAaA._AA12_.jpg",
                        "prep_owner": "SELLER",
                        "label_owner": "SELLER",
                        "expiration_date": "",
                        "item_qty": 300,
                    },
                ],
            },
        ],
    )


# . Packing Groups
class PackingGroup(BaseModel):
    """亚马逊STA包装组"""

    # 包装组ID [原字段 'packingGroupId']
    packing_group_id: str = Field(
        description="包装组ID [原字段 'packingGroupId']",
        examples=["pg000aa000-0000-0000-a0a0-00aa000aa001"],
        # - - - - - - - - - -
        validation_alias="packingGroupId",
    )
    # 包装组商品列表 [原字段 'packingGroupItemList']
    items: list[StaPlanItem] = Field(
        description="包装组商品列表 [原字段 'packingGroupItemList']",
        examples=[
            [
                {
                    "asin": "A0AAAAA0JH",
                    "parent_asin": "A0AAAAAC57",
                    "msku": "000-AA-000AA-0A0A-Aak",
                    "lsku": "000-AA-000AA-0A0A-Aag",
                    "fnsku": "A000AAA0AO",
                    "product_name": "000-AA-A0AAAAA0AH",
                    "title": (
                        "AA-000AA AA-000AA Aaaaaaaaaaa aaa Aaaaa 000 000 Aaa "
                        "Aaaaaaaaaa aaa Aaaaa AA0000a AA0000a AA0000 AA0000a AA0000a "
                        "AA0000a AA0000a AA0000a AA0000a AA0000a (0 Aaaaa 0 Aaaabe)"
                    ),
                    "thumbnail_url": "https://a.aaaaa-aaaaaa.aaa/aaaaaa/A/00AaAaAa+aA._AA17_.jpg",
                    "prep_owner": "SELLER",
                    "label_owner": "SELLER",
                    "expiration_date": "",
                    "item_qty": 44,
                },
            ],
        ],
        # - - - - - - - - - -
        validation_alias="packingGroupItemList",
    )


class PackingGroups(ResponseV2):
    """亚马逊STA包装组"""

    data: list[PackingGroup] = Field(
        description="包装组列表, 服务端成功空结果返回空列表 [原字段 'data.packingGroupList']",
        examples=[
            [
                {
                    "packing_group_id": "pg000aa000-0000-0000-a0a0-00aa000aa001",
                    "items": [
                        {
                            "asin": "A0AAAAA0JH",
                            "parent_asin": "A0AAAAAC57",
                            "msku": "000-AA-000AA-0A0A-Aak",
                            "lsku": "000-AA-000AA-0A0A-Aag",
                            "fnsku": "A000AAA0AO",
                            "product_name": "000-AA-A0AAAAA0AH",
                            "title": (
                                "AA-000AA AA-000AA Aaaaaaaaaaa aaa Aaaaa 000 000 Aaa "
                                "Aaaaaaaaaa aaa Aaaaa AA0000a AA0000a AA0000 AA0000a "
                                "AA0000a AA0000a AA0000a AA0000a AA0000a AA0000a (0 "
                                "Aaaaa 0 Aaaabe)"
                            ),
                            "thumbnail_url": "https://a.aaaaa-aaaaaa.aaa/aaaaaa/A/00AaAaAa+aA._AA17_.jpg",
                            "prep_owner": "SELLER",
                            "label_owner": "SELLER",
                            "expiration_date": "",
                            "item_qty": 44,
                        },
                    ],
                },
            ],
        ],
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @model_validator(mode="before")
    def _flatten_data(cls, data: dict) -> dict:
        """从data.packingGroupList展平包装组列表，保留现有异常转换。"""
        try:
            inner: dict = data.pop("data", {})
            data["data"] = inner.get("packingGroupList", [])
        except Exception:
            raise errors.ResponseDataError(cls.__name__, data=data)
        return data


# . Packing Group Boxes
class PackingGroupBoxProduct(StaItem):
    """亚马逊STA包装组装箱商品"""

    prep_owner: StrOrNone2Blank = Field(
        description="预处理方，服务端可返回空字符串 [原字段 'prepOwner']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="prepOwner",
    )
    label_owner: StrOrNone2Blank = Field(
        description="标签处理方，服务端可返回空字符串 [原字段 'labelOwner']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="labelOwner",
    )
    expiration_date: StrOrNone2Blank = Field(
        description="有效日期，null转为空字符串 [原字段 'expiration']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="expiration",
    )
    item_qty: int = Field(
        description="单箱商品数量 [原字段 'quantityInBox']",
        examples=[44],
        # - - - - - - - - - -
        validation_alias="quantityInBox",
    )


class PackingGroupBoxItem(BaseModel):
    """亚马逊STA包装组中的箱子"""

    # 包裹ID [原字段 'packageId']
    package_id: StrOrNone2Blank = Field(
        description="包裹ID [原字段 'packageId']",
        examples=["pkaa0a0a00-aa0a-0000-aa00-0000a00aaa01"],
        # - - - - - - - - - -
        validation_alias="packageId",
    )
    # 箱子顺序号 [原字段 'localBoxId']
    box_seq: int = Field(
        description="箱子顺序号，数字字符串转换为整数 [原字段 'localBoxId']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="localBoxId",
    )
    # 亚马逊箱子ID [原字段 'boxId']
    box_id: StrOrNone2Blank = Field(
        description="亚马逊箱子ID [原字段 'boxId']",
        examples=["FBA00AAA0AAAA000001"],
        # - - - - - - - - - -
        validation_alias="boxId",
    )
    # 箱子名称 [原字段 'boxName']
    box_name: str = Field(
        description="箱子名称 [原字段 'boxName']",
        examples=["P1 - B1"],
        # - - - - - - - - - -
        validation_alias="boxName",
    )
    # 箱内商品总数量 [原字段 'total']
    box_item_qty: int = Field(
        description="箱内商品总数量 [原字段 'total']",
        examples=[44],
        # - - - - - - - - - -
        validation_alias="total",
    )
    # 箱子重量
    weight: float = Field(
        description="箱子重量",
        examples=[15.0],
    )
    # 重量单位 [原字段 'weightUnit']
    weight_unit: str = Field(
        description="重量单位，含LB、KG [原字段 'weightUnit']",
        examples=["KG"],
        # - - - - - - - - - -
        validation_alias="weightUnit",
    )
    # 箱子长度
    length: float = Field(
        description="箱子长度",
        examples=[41.0],
    )
    # 箱子宽度
    width: float = Field(
        description="箱子宽度",
        examples=[30.0],
    )
    # 箱子高度
    height: float = Field(
        description="箱子高度",
        examples=[53.0],
    )
    # 箱子尺寸单位 [原字段 'lengthUnit']
    dimension_unit: str = Field(
        description="尺寸单位，含IN、CM [原字段 'lengthUnit']",
        examples=["CM"],
        # - - - - - - - - - -
        validation_alias="lengthUnit",
    )
    # 箱内商品列表 [原字段 'productList']
    items: list[PackingGroupBoxProduct] = Field(
        description="箱内商品列表 [原字段 'productList']",
        examples=[
            [
                {
                    "asin": "A0AAAAA0JH",
                    "parent_asin": "A0AAAAAC57",
                    "msku": "000-AA-000AA-0A0A-Aak",
                    "lsku": "000-AA-000AA-0A0A-Aag",
                    "fnsku": "A000AAA0AO",
                    "product_name": "000-AA-A0AAAAA0AH",
                    "title": (
                        "AA-000AA AA-000AA Aaaaaaaaaaa aaa Aaaaa 000 000 Aaa "
                        "Aaaaaaaaaa aaa Aaaaa AA0000a AA0000a AA0000 AA0000a AA0000a "
                        "AA0000a AA0000a AA0000a AA0000a AA0000a (0 Aaaaa 0 Aaaabe)"
                    ),
                    "thumbnail_url": "https://a.aaaaa-aaaaaa.aaa/aaaaaa/A/00AaAaAa+aA._AA17_.jpg",
                    "prep_owner": "",
                    "label_owner": "",
                    "expiration_date": "",
                    "item_qty": 44,
                },
            ],
        ],
        # - - - - - - - - - -
        validation_alias="productList",
    )


class PackingGroupBox(BaseModel):
    """亚马逊STA包装组装箱信息"""

    # 包装组ID [原字段 'packingGroupId']
    packing_group_id: str = Field(
        description="包装组ID [原字段 'packingGroupId']",
        examples=["pg000aa000-0000-0000-a0a0-00aa000aa001"],
        # - - - - - - - - - -
        validation_alias="packingGroupId",
    )
    # 装箱列表 [原字段 'shipmentPackingList']
    boxes: list[PackingGroupBoxItem] = Field(
        description="装箱列表 [原字段 'shipmentPackingList']",
        examples=[
            [
                {
                    "package_id": "pkaa0a0a00-aa0a-0000-aa00-0000a00aaa01",
                    "box_seq": 1,
                    "box_id": "FBA00AAA0AAAA000001",
                    "box_name": "P1 - B1",
                    "box_item_qty": 44,
                    "weight": 15.0,
                    "weight_unit": "KG",
                    "length": 41.0,
                    "width": 30.0,
                    "height": 53.0,
                    "dimension_unit": "CM",
                    "items": [
                        {
                            "asin": "A0AAAAA0JH",
                            "parent_asin": "A0AAAAAC57",
                            "msku": "000-AA-000AA-0A0A-Aak",
                            "lsku": "000-AA-000AA-0A0A-Aag",
                            "fnsku": "A000AAA0AO",
                            "product_name": "000-AA-A0AAAAA0AH",
                            "title": (
                                "AA-000AA AA-000AA Aaaaaaaaaaa aaa Aaaaa 000 000 Aaa "
                                "Aaaaaaaaaa aaa Aaaaa AA0000a AA0000a AA0000 AA0000a "
                                "AA0000a AA0000a AA0000a AA0000a AA0000a AA0000a (0 "
                                "Aaaaa 0 Aaaabe)"
                            ),
                            "thumbnail_url": "https://a.aaaaa-aaaaaa.aaa/aaaaaa/A/00AaAaAa+aA._AA17_.jpg",
                            "prep_owner": "",
                            "label_owner": "",
                            "expiration_date": "",
                            "item_qty": 44,
                        },
                    ],
                },
            ],
        ],
        # - - - - - - - - - -
        validation_alias="shipmentPackingList",
    )


class PackingGroupBoxes(ResponseV2):
    """亚马逊STA包装组装箱信息"""

    data: list[PackingGroupBox] = Field(
        description="包装组装箱列表 [原字段 'data.packingGroupList']",
        examples=[
            [
                {
                    "packing_group_id": "pg000aa000-0000-0000-a0a0-00aa000aa001",
                    "boxes": [
                        {
                            "package_id": "pkaa0a0a00-aa0a-0000-aa00-0000a00aaa01",
                            "box_seq": 1,
                            "box_id": "FBA00AAA0AAAA000001",
                            "box_name": "P1 - B1",
                            "box_item_qty": 44,
                            "weight": 15.0,
                            "weight_unit": "KG",
                            "length": 41.0,
                            "width": 30.0,
                            "height": 53.0,
                            "dimension_unit": "CM",
                            "items": [
                                {
                                    "asin": "A0AAAAA0JH",
                                    "parent_asin": "A0AAAAAC57",
                                    "msku": "000-AA-000AA-0A0A-Aak",
                                    "lsku": "000-AA-000AA-0A0A-Aag",
                                    "fnsku": "A000AAA0AO",
                                    "product_name": "000-AA-A0AAAAA0AH",
                                    "title": (
                                        "AA-000AA AA-000AA Aaaaaaaaaaa aaa Aaaaa 000 "
                                        "000 Aaa Aaaaaaaaaa aaa Aaaaa AA0000a AA0000a "
                                        "AA0000 AA0000a AA0000a AA0000a AA0000a "
                                        "AA0000a AA0000a AA0000a (0 Aaaaa 0 Aaaabe)"
                                    ),
                                    "thumbnail_url": "https://a.aaaaa-aaaaaa.aaa/aaaaaa/A/00AaAaAa+aA._AA17_.jpg",
                                    "prep_owner": "",
                                    "label_owner": "",
                                    "expiration_date": "",
                                    "item_qty": 44,
                                },
                            ],
                        },
                    ],
                },
            ],
        ],
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @model_validator(mode="before")
    def _flatten_data(cls, data: dict[str, object]) -> dict[str, object]:
        """展平data.packingGroupList，沿用现有转换与异常行为。"""
        try:
            inner: dict = data.pop("data", {})
            data["data"] = inner.get("packingGroupList", [])
        except Exception:
            raise errors.ResponseDataError(cls.__name__, data=data)
        return data


# . Placement Options
class PlacementOptionExpirationOffsetRules(BaseModel):
    """亚马逊FBA货件计划分仓选项过期时间规则"""

    # 时区过渡列表
    transitions: list = Field(
        description="时区过渡列表",
        examples=[[]],
    )

    # 时区过渡规则列表 [原字段 'transitionRules']
    transition_rules: list = Field(
        description="时区过渡规则列表 [原字段 'transitionRules']",
        examples=[[]],
        # - - - - - - - - - -
        validation_alias="transitionRules",
    )

    # 时区是否固定偏移 [原字段 'fixedOffset']
    fixed_offset: bool = Field(
        description="时区是否固定偏移 [原字段 'fixedOffset']",
        examples=[True],
        # - - - - - - - - - -
        validation_alias="fixedOffset",
    )


class PlacementOptionExpirationOffset(BaseModel):
    """亚马逊FBA货件计划分仓选项过期时间偏移"""

    # 时区ID [原字段 'id']
    timezone_id: str = Field(
        description="时区ID [原字段 'id']",
        examples=["Z"],
        # - - - - - - - - - -
        validation_alias="id",
    )

    # 时区偏移秒数 [原字段 'totalSeconds']
    seconds: int = Field(
        description="时区偏移秒数 [原字段 'totalSeconds']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="totalSeconds",
    )

    # 时区规则
    rules: PlacementOptionExpirationOffsetRules = Field(
        description="时区规则",
        examples=[
            {
                # 时区过渡列表
                "transitions": [],
                # 时区过渡规则列表 [原字段 'transitionRules']
                "transition_rules": [],
                # 时区是否固定偏移 [原字段 'fixedOffset']
                "fixed_offset": True,
            },
        ],
    )


class PlacementOptionExpiration(BaseModel):
    """亚马逊FBA货件计划分仓选项过期时间"""

    # 年份值
    year: int = Field(
        description="年份值",
        examples=[2026],
    )

    # 月份值 [原字段 'monthValue']
    month: int = Field(
        description="月份值 [原字段 'monthValue']",
        examples=[10],
        # - - - - - - - - - -
        validation_alias="monthValue",
    )

    # 天数值 [原字段 'dayOfMonth']
    day: int = Field(
        description="天数值 [原字段 'dayOfMonth']",
        examples=[4],
        # - - - - - - - - - -
        validation_alias="dayOfMonth",
    )

    # 小时值
    hour: int = Field(
        description="小时值",
        examples=[3],
    )

    # 分钟值
    minute: int = Field(
        description="分钟值",
        examples=[43],
    )

    # 秒值
    second: int = Field(
        description="秒值",
        examples=[45],
    )

    # 纳秒值
    nano: int = Field(
        description="纳秒值",
        examples=[24000000],
    )

    # 年内日序 [原字段 'dayOfYear']
    day_of_year: int = Field(
        description="年内日序 [原字段 'dayOfYear']",
        examples=[277],
        # - - - - - - - - - -
        validation_alias="dayOfYear",
    )

    # 月份名称 [原字段 'month']
    month_name: str = Field(
        description="月份名称 [原字段 'month']",
        examples=["OCTOBER"],
        # - - - - - - - - - -
        validation_alias="month",
    )

    # 星期名称 [原字段 'dayOfWeek']
    weekday_name: str = Field(
        description="星期名称 [原字段 'dayOfWeek']",
        examples=["SUNDAY"],
        # - - - - - - - - - -
        validation_alias="dayOfWeek",
    )

    # 时区偏移
    offset: PlacementOptionExpirationOffset = Field(
        description="时区偏移",
        examples=[
            {
                # 时区ID [原字段 'id']
                "timezone_id": "Z",
                # 时区偏移秒数 [原字段 'totalSeconds']
                "seconds": 0,
                # 时区规则
                "rules": {
                    # 时区过渡列表
                    "transitions": [],
                    # 时区过渡规则列表 [原字段 'transitionRules']
                    "transition_rules": [],
                    # 时区是否固定偏移 [原字段 'fixedOffset']
                    "fixed_offset": True,
                },
            },
        ],
        # - - - - - - - - - -
        validation_alias="offset",
    )


class PlacementOptionFee(BaseModel):
    """亚马逊FBA货件计划分仓选项费用"""

    # 费用项目，如Placement Services、Fulfillment Fee Discount [原字段 'target']
    charge: str = Field(
        description="费用项目，如Placement Services、Fulfillment Fee Discount [原字段 'target']",
        examples=["Placement Services"],
        # - - - - - - - - - -
        validation_alias="target",
    )

    # 费用类型，如FEE、DISCOUNT
    type: str = Field(
        description="费用类型，如FEE、DISCOUNT",
        examples=["FEE"],
    )

    # 费用金额 [原字段 'amount']
    fee_amt: float = Field(
        description="费用金额 [原字段 'amount']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="amount",
    )

    # 费用币种代码 [原字段 'code']
    currency_code: str = Field(
        description="费用币种代码 [原字段 'code']",
        examples=["GBP"],
        # - - - - - - - - - -
        validation_alias="code",
    )


class PlacementOptionShipmentAddress(BaseModel):
    """亚马逊FBA货件分仓方案收货地址"""

    # 国家代码 [原字段 'countryCode']
    country_code: StrOrNone2Blank = Field(
        description="国家代码 [原字段 'countryCode']",
        examples=["AC"],
        # - - - - - - - - - -
        validation_alias="countryCode",
    )

    # 州或省代码 [原字段 'stateOrProvinceCode']
    state: StrOrNone2Blank = Field(
        description="州或省代码 [原字段 'stateOrProvinceCode']",
        examples=["Aaaa Aaaaaaan"],
        # - - - - - - - - - -
        validation_alias="stateOrProvinceCode",
    )

    # 城市
    city: StrOrNone2Blank = Field(
        description="城市",
        examples=["Aaaaaaad"],
    )

    # 地址行1 [原字段 'addressLine1']
    address_line1: StrOrNone2Blank = Field(
        description="地址行1 [原字段 'addressLine1']",
        examples=["Aaaa 0, Aaaaa Aaaf,"],
        # - - - - - - - - - -
        validation_alias="addressLine1",
    )

    # 地址行2 [原字段 'addressLine2']
    address_line2: StrOrNone2Blank = Field(
        description="地址行2 [原字段 'addressLine2']",
        examples=["Aaaaa Ai"],
        # - - - - - - - - - -
        validation_alias="addressLine2",
    )

    # 地址名称 [原字段 'name']
    address_name: StrOrNone2Blank = Field(
        description="地址名称 [原字段 'name']",
        examples=["Aaaaaa AA AAAA (AE)"],
        # - - - - - - - - - -
        validation_alias="name",
    )

    # 邮政编码 [原字段 'postalCode']
    postcode: StrOrNone2Blank = Field(
        description="邮政编码 [原字段 'postalCode']",
        examples=["AA0 0AG"],
        # - - - - - - - - - -
        validation_alias="postalCode",
    )

    # 公司名称，null转为空字符串 [原字段 'companyName']
    company_name: StrOrNone2Blank = Field(
        description="公司名称，null转为空字符串 [原字段 'companyName']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="companyName",
    )

    # 电子邮箱，null转为空字符串
    email: StrOrNone2Blank = Field(
        description="电子邮箱，null转为空字符串",
        examples=[""],
    )

    # 电话号码，null转为空字符串 [原字段 'phoneNumber']
    phone: StrOrNone2Blank = Field(
        description="电话号码，null转为空字符串 [原字段 'phoneNumber']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="phoneNumber",
    )


class PlacementOptionItem(BaseItem):
    """亚马逊FBA货件计划分仓选项货件商品"""

    # 货件申报数量 [原字段 'quantity']
    item_qty: int = Field(
        description="货件申报数量 [原字段 'quantity']",
        examples=[300],
        # - - - - - - - - - -
        validation_alias="quantity",
    )


class PlacementOptionShipment(BaseModel):
    """亚马逊FBA货件计划分仓选项货件"""

    # 货件ID [原字段 'shipmentId']
    shipment_id: str = Field(
        description="货件ID [原字段 'shipmentId']",
        examples=["sh000aa000-aaaa-0aaa-aa00-aa00aaa0a0b3"],
        # - - - - - - - - - -
        validation_alias="shipmentId",
    )

    # 货件名称，null转为空字符串，字段必须存在 [原字段 'shipmentName']
    shipment_name: StrOrNone2Blank = Field(
        description="货件名称，null转为空字符串，字段必须存在 [原字段 'shipmentName']",
        examples=["AAA AAA (00/00/0000 00:00)-AAA1"],
        # - - - - - - - - - -
        validation_alias="shipmentName",
    )

    # 亚马逊配送中心编码 [原字段 'wareHouseId']
    fulfillment_center_id: str = Field(
        description="亚马逊配送中心编码 [原字段 'wareHouseId']",
        examples=["AAA1"],
        # - - - - - - - - - -
        validation_alias="wareHouseId",
    )

    # 入库区域（中文），null转为空字符串 [原字段 'postalCodeMark']
    inbound_region: StrOrNone2Blank = Field(
        description="入库区域（中文），null转为空字符串 [原字段 'postalCodeMark']",
        examples=["西部"],
        # - - - - - - - - - -
        validation_alias="postalCodeMark",
    )

    # 收货地址 [原字段 'address']
    ship_to_address: PlacementOptionShipmentAddress = Field(
        description="收货地址 [原字段 'address']",
        examples=[
            {
                # 国家代码 [原字段 'countryCode']
                "country_code": "AC",
                # 州或省代码 [原字段 'stateOrProvinceCode']
                "state": "Aaaa Aaaaaaan",
                # 城市
                "city": "Aaaaaaad",
                # 地址行1 [原字段 'addressLine1']
                "address_line1": "Aaaa 0, Aaaaa Aaaf,",
                # 地址行2 [原字段 'addressLine2']
                "address_line2": "Aaaaa Ai",
                # 地址名称 [原字段 'name']
                "address_name": "Aaaaaa AA AAAA (AE)",
                # 邮政编码 [原字段 'postalCode']
                "postcode": "AA0 0AG",
                # 公司名称，null转为空字符串 [原字段 'companyName']
                "company_name": "",
                # 电子邮箱，null转为空字符串
                "email": "",
                # 电话号码，null转为空字符串 [原字段 'phoneNumber']
                "phone": "",
            },
        ],
        # - - - - - - - - - -
        validation_alias="address",
    )

    # 货件商品种类数 [原字段 'itemCount']
    item_count: int = Field(
        description="货件商品种类数 [原字段 'itemCount']",
        examples=[3],
        # - - - - - - - - - -
        validation_alias="itemCount",
    )

    # 货件商品申报总数量 [原字段 'quantity']
    items_qty: int = Field(
        description="货件商品申报总数量 [原字段 'quantity']",
        examples=[444],
        # - - - - - - - - - -
        validation_alias="quantity",
    )

    # 货件商品列表 [原字段 'itemList']
    items: list[PlacementOptionItem] = Field(
        description="货件商品列表 [原字段 'itemList']",
        examples=[
            [
                {
                    # 亚马逊ASIN
                    "asin": "A0AA00AAJP",
                    # 父ASIN [原字段 'parentAsin']
                    "parent_asin": "A0AA00AAJP",
                    # 亚马逊SKU
                    "msku": "000-AA-000AA-0A0A-Aam",
                    # 领星本地SKU [原字段 'sku']
                    "lsku": "000-AA-000AA-0A0A-Aai",
                    # 亚马逊FNSKU
                    "fnsku": "A000AAAA0N",
                    # 领星本地商品名称 [原字段 'productName']
                    "product_name": "000-AA-A0AA00AAAI",
                    # 商品标题
                    "title": (
                        "000AA 000AA Aaaa Aaaa Aaaa Aaaaaaaa Aaaaaaaaaaa aaa Aaaaa 000 "
                        "aaa 000 Aaa Aaaaaaaaaa, AA-000AA Aaaaa & AA-000AA Aaaaaa "
                        "Aaaaaaaaaa aaaa Aaaaa AA0000 AA0000 AA0000 AA0000A AA0000 AA0000"
                        " AA000 (0 Aaal)"
                    ),
                    # 商品缩略图 [原字段 'url']
                    "thumbnail_url": "https://a.aaaaa-aaaaaa.aaa/aaaaaa/A/00AaaaAAAaA._AA26_.jpg",
                    # 货件申报数量 [原字段 'quantity']
                    "item_qty": 300,
                },
            ],
        ],
        # - - - - - - - - - -
        validation_alias="itemList",
    )


class PlacementOption(BaseModel):
    """亚马逊FBA货件计划分仓选项"""

    # 货件分仓方案ID [原字段 'placementOptionId']
    placement_option_id: str = Field(
        description="货件分仓方案ID [原字段 'placementOptionId']",
        examples=["pl00aa0aa0-0000-0000-a0aa-aaaa0a000001"],
        # - - - - - - - - - -
        validation_alias="placementOptionId",
    )

    # 货件分仓状态，如OFFERED、ACCEPTED、EXPIRED [原字段 'placementStatus']
    placement_status: str = Field(
        description="货件分仓状态，如OFFERED、ACCEPTED、EXPIRED [原字段 'placementStatus']",
        examples=["ACCEPTED"],
        # - - - - - - - - - -
        validation_alias="placementStatus",
    )

    # 货件分仓过期时间，保留日期、纳秒和时区规则
    expiration: PlacementOptionExpiration = Field(
        description="货件分仓过期时间，保留日期、纳秒和时区规则",
        examples=[
            {
                # 年份值
                "year": 2026,
                # 月份值 [原字段 'monthValue']
                "month": 10,
                # 天数值 [原字段 'dayOfMonth']
                "day": 4,
                # 小时值
                "hour": 3,
                # 分钟值
                "minute": 43,
                # 秒值
                "second": 45,
                # 纳秒值
                "nano": 24000000,
                # 年内日序 [原字段 'dayOfYear']
                "day_of_year": 277,
                # 月份名称 [原字段 'month']
                "month_name": "OCTOBER",
                # 星期名称 [原字段 'dayOfWeek']
                "weekday_name": "SUNDAY",
                # 时区偏移
                "offset": {
                    # 时区ID [原字段 'id']
                    "timezone_id": "Z",
                    # 时区偏移秒数 [原字段 'totalSeconds']
                    "seconds": 0,
                    # 时区规则
                    "rules": {
                        # 时区过渡列表
                        "transitions": [],
                        # 时区过渡规则列表 [原字段 'transitionRules']
                        "transition_rules": [],
                        # 时区是否固定偏移 [原字段 'fixedOffset']
                        "fixed_offset": True,
                    },
                },
            },
        ],
    )

    # 分仓方案总费用 [原字段 'feeCount']
    fee_amt: float = Field(
        description="分仓方案总费用 [原字段 'feeCount']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="feeCount",
    )

    # 费用列表
    fees: list[PlacementOptionFee] = Field(
        description="费用列表",
        examples=[
            [
                {
                    # 费用项目，如Placement Services、Fulfillment Fee Discount [原字段 'target']
                    "charge": "Placement Services",
                    # 费用类型，如FEE、DISCOUNT
                    "type": "FEE",
                    # 费用金额 [原字段 'amount']
                    "fee_amt": 0.0,
                    # 费用币种代码 [原字段 'code']
                    "currency_code": "GBP",
                },
            ],
        ],
        # - - - - - - - - - -
        validation_alias="fees",
    )

    # 货件列表 [原字段 'shipmentInformationList']
    shipments: list[PlacementOptionShipment] = Field(
        description="货件列表 [原字段 'shipmentInformationList']",
        examples=[
            [
                {
                    # 货件ID [原字段 'shipmentId']
                    "shipment_id": "sh000aa000-aaaa-0aaa-aa00-aa00aaa0a0b3",
                    # 货件名称，服务端仅在ACCEPTED时提供，当前SDK要求存在 [原字段 'shipmentName']
                    "shipment_name": "AAA AAA (00/00/0000 00:00)-AAA1",
                    # 亚马逊配送中心编码 [原字段 'wareHouseId']
                    "fulfillment_center_id": "AAA1",
                    # 入库区域（中文），null转为空字符串 [原字段 'postalCodeMark']
                    "inbound_region": "",
                    # 收货地址 [原字段 'address']
                    "ship_to_address": {
                        # 国家代码 [原字段 'countryCode']
                        "country_code": "AC",
                        # 州或省代码 [原字段 'stateOrProvinceCode']
                        "state": "Aaaa Aaaaaaan",
                        # 城市
                        "city": "Aaaaaaad",
                        # 地址行1 [原字段 'addressLine1']
                        "address_line1": "Aaaa 0, Aaaaa Aaaf,",
                        # 地址行2 [原字段 'addressLine2']
                        "address_line2": "Aaaaa Ai",
                        # 地址名称 [原字段 'name']
                        "address_name": "Aaaaaa AA AAAA (AE)",
                        # 邮政编码 [原字段 'postalCode']
                        "postcode": "AA0 0AG",
                        # 公司名称，null转为空字符串 [原字段 'companyName']
                        "company_name": "",
                        # 电子邮箱，null转为空字符串
                        "email": "",
                        # 电话号码，null转为空字符串 [原字段 'phoneNumber']
                        "phone": "",
                    },
                    # 货件商品种类数 [原字段 'itemCount']
                    "item_count": 3,
                    # 货件商品申报总数量 [原字段 'quantity']
                    "items_qty": 444,
                    # 货件商品列表 [原字段 'itemList']
                    "items": [
                        {
                            # 亚马逊ASIN
                            "asin": "A0AA00AAJP",
                            # 父ASIN [原字段 'parentAsin']
                            "parent_asin": "A0AA00AAJP",
                            # 亚马逊SKU
                            "msku": "000-AA-000AA-0A0A-Aam",
                            # 领星本地SKU [原字段 'sku']
                            "lsku": "000-AA-000AA-0A0A-Aai",
                            # 亚马逊FNSKU
                            "fnsku": "A000AAAA0N",
                            # 领星本地商品名称 [原字段 'productName']
                            "product_name": "000-AA-A0AA00AAAI",
                            # 商品标题
                            "title": (
                                "000AA 000AA Aaaa Aaaa Aaaa Aaaaaaaa Aaaaaaaaaaa aaa "
                                "Aaaaa 000 aaa 000 Aaa Aaaaaaaaaa, AA-000AA Aaaaa & "
                                "AA-000AA Aaaaaa Aaaaaaaaaa aaaa Aaaaa AA0000 AA0000 "
                                "AA0000 AA0000A AA0000 AA0000 AA000 (0 Aaal)"
                            ),
                            # 商品缩略图 [原字段 'url']
                            "thumbnail_url": "https://a.aaaaa-aaaaaa.aaa/aaaaaa/A/00AaaaAAAaA._AA26_.jpg",
                            # 货件申报数量 [原字段 'quantity']
                            "item_qty": 300,
                        },
                    ],
                },
            ],
        ],
        # - - - - - - - - - -
        validation_alias="shipmentInformationList",
    )


class PlacementOptions(ResponseV2):
    """亚马逊FBA货件分仓方案数据"""

    # 货件分仓方案列表
    data: list[PlacementOption] = Field(
        description="货件分仓方案列表 [原字段 'data.placementOptionList']",
        examples=[
            [
                {
                    # 货件分仓方案ID [原字段 'placementOptionId']
                    "placement_option_id": "pl00aa0aa0-0000-0000-a0aa-aaaa0a000001",
                    # 货件分仓状态，如OFFERED、ACCEPTED、EXPIRED [原字段 'placementStatus']
                    "placement_status": "ACCEPTED",
                    # 货件分仓过期时间，保留日期、纳秒和时区规则
                    "expiration": {
                        # 年份值
                        "year": 2026,
                        # 月份值 [原字段 'monthValue']
                        "month": 10,
                        # 天数值 [原字段 'dayOfMonth']
                        "day": 4,
                        # 小时值
                        "hour": 3,
                        # 分钟值
                        "minute": 43,
                        # 秒值
                        "second": 45,
                        # 纳秒值
                        "nano": 24000000,
                        # 年内日序 [原字段 'dayOfYear']
                        "day_of_year": 277,
                        # 月份名称 [原字段 'month']
                        "month_name": "OCTOBER",
                        # 星期名称 [原字段 'dayOfWeek']
                        "weekday_name": "SUNDAY",
                        # 时区偏移
                        "offset": {
                            # 时区ID [原字段 'id']
                            "timezone_id": "Z",
                            # 时区偏移秒数 [原字段 'totalSeconds']
                            "seconds": 0,
                            # 时区规则
                            "rules": {
                                # 时区过渡列表
                                "transitions": [],
                                # 时区过渡规则列表 [原字段 'transitionRules']
                                "transition_rules": [],
                                # 时区是否固定偏移 [原字段 'fixedOffset']
                                "fixed_offset": True,
                            },
                        },
                    },
                    # 分仓方案总费用 [原字段 'feeCount']
                    "fee_amt": 0.0,
                    # 费用列表
                    "fees": [
                        {
                            # 费用项目，如Placement Services、Fulfillment Fee Discount [原字段 'target']
                            "charge": "Placement Services",
                            # 费用类型，如FEE、DISCOUNT
                            "type": "FEE",
                            # 费用金额 [原字段 'amount']
                            "fee_amt": 0.0,
                            # 费用币种代码 [原字段 'code']
                            "currency_code": "GBP",
                        },
                    ],
                    # 货件列表 [原字段 'shipmentInformationList']
                    "shipments": [
                        {
                            # 货件ID [原字段 'shipmentId']
                            "shipment_id": "sh000aa000-aaaa-0aaa-aa00-aa00aaa0a0b3",
                            # 货件名称，服务端仅在ACCEPTED时提供，当前SDK要求存在 [原字段 'shipmentName']
                            "shipment_name": "AAA AAA (00/00/0000 00:00)-AAA1",
                            # 亚马逊配送中心编码 [原字段 'wareHouseId']
                            "fulfillment_center_id": "AAA1",
                            # 入库区域（中文），null转为空字符串 [原字段 'postalCodeMark']
                            "inbound_region": "",
                            # 收货地址 [原字段 'address']
                            "ship_to_address": {
                                # 国家代码 [原字段 'countryCode']
                                "country_code": "AC",
                                # 州或省代码 [原字段 'stateOrProvinceCode']
                                "state": "Aaaa Aaaaaaan",
                                # 城市
                                "city": "Aaaaaaad",
                                # 地址行1 [原字段 'addressLine1']
                                "address_line1": "Aaaa 0, Aaaaa Aaaf,",
                                # 地址行2 [原字段 'addressLine2']
                                "address_line2": "Aaaaa Ai",
                                # 地址名称 [原字段 'name']
                                "address_name": "Aaaaaa AA AAAA (AE)",
                                # 邮政编码 [原字段 'postalCode']
                                "postcode": "AA0 0AG",
                                # 公司名称，null转为空字符串 [原字段 'companyName']
                                "company_name": "",
                                # 电子邮箱，null转为空字符串
                                "email": "",
                                # 电话号码，null转为空字符串 [原字段 'phoneNumber']
                                "phone": "",
                            },
                            # 货件商品种类数 [原字段 'itemCount']
                            "item_count": 3,
                            # 货件商品申报总数量 [原字段 'quantity']
                            "items_qty": 444,
                            # 货件商品列表 [原字段 'itemList']
                            "items": [
                                {
                                    # 亚马逊ASIN
                                    "asin": "A0AA00AAJP",
                                    # 父ASIN [原字段 'parentAsin']
                                    "parent_asin": "A0AA00AAJP",
                                    # 亚马逊SKU
                                    "msku": "000-AA-000AA-0A0A-Aam",
                                    # 领星本地SKU [原字段 'sku']
                                    "lsku": "000-AA-000AA-0A0A-Aai",
                                    # 亚马逊FNSKU
                                    "fnsku": "A000AAAA0N",
                                    # 领星本地商品名称 [原字段 'productName']
                                    "product_name": "000-AA-A0AA00AAAI",
                                    # 商品标题
                                    "title": (
                                        "000AA 000AA Aaaa Aaaa Aaaa Aaaaaaaa Aaaaaaaaaaa "
                                        "aaa Aaaaa 000 aaa 000 Aaa Aaaaaaaaaa, AA-000AA "
                                        "Aaaaa & AA-000AA Aaaaaa Aaaaaaaaaa aaaa Aaaaa "
                                        "AA0000 AA0000 AA0000 AA0000A AA0000 AA0000 AA000"
                                        " (0 Aaal)"
                                    ),
                                    # 商品缩略图 [原字段 'url']
                                    "thumbnail_url": "https://a.aaaaa-aaaaaa.aaa/aaaaaa/A/00AaaaAAAaA._AA26_.jpg",
                                    # 货件申报数量 [原字段 'quantity']
                                    "item_qty": 300,
                                },
                            ],
                        },
                    ],
                },
            ],
        ],
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @model_validator(mode="before")
    def _flatten_data(cls, data: dict) -> dict:
        """展平data.placementOptionList，沿用现有转换与异常行为。"""
        try:
            inner: dict = data.pop("data", {})
            data["data"] = inner.get("placementOptionList", [])
        except Exception:
            raise errors.ResponseDataError(cls.__name__, data=data)
        return data


# . Placement Option Boxes
class PlacementOptionShipmentBoxItem(BaseItem):
    """亚马逊FBA货件计划分仓选项装箱商品"""

    # 箱内商品总数量 [原字段 'quantityInBox']
    item_qty: int = Field(
        description="箱内商品数量 [原字段 'quantityInBox']",
        examples=[
            100,
        ],
        # - - - - - - - - - -
        validation_alias="quantityInBox",
    )


class PlacementOptionShipmentBox(BaseModel):
    """亚马逊FBA货件计划分仓选项装箱"""

    # 箱子名称 [原字段 'boxName']
    box_name: str = Field(
        description="箱子名称 [原字段 'boxName']",
        examples=[
            "058-DR-308XL-1B1C-UK-KK",
        ],
        # - - - - - - - - - -
        validation_alias="boxName",
    )
    # 箱子重量
    weight: float = Field(
        description="箱子重量",
        examples=[
            14.0,
        ],
    )
    # 重量单位 [原字段 'weightUnit']
    weight_unit: str = Field(
        description="箱子重量单位 [原字段 'weightUnit']",
        examples=[
            "KG",
        ],
        # - - - - - - - - - -
        validation_alias="weightUnit",
    )
    # 箱子长度
    length: float = Field(
        description="箱子长度",
        examples=[
            40.0,
        ],
    )
    # 箱子宽度
    width: float = Field(
        description="箱子宽度",
        examples=[
            50.0,
        ],
    )
    # 箱子高度
    height: float = Field(
        description="箱子高度",
        examples=[
            40.0,
        ],
    )
    # 箱子尺寸单位 [原字段 'lengthUnit']
    dimension_unit: str = Field(
        description="箱子尺寸单位 [原字段 'lengthUnit']",
        examples=[
            "CM",
        ],
        # - - - - - - - - - -
        validation_alias="lengthUnit",
    )
    # 箱子总数量 [原字段 'total']
    box_qty: int = Field(
        description="箱子总数量, 保留接口total原值 [原字段 'total']",
        examples=[
            1,
        ],
        # - - - - - - - - - -
        validation_alias="total",
    )
    # 箱内商品列表 [原字段 'productList']
    items: list[PlacementOptionShipmentBoxItem] = Field(
        description="箱内商品列表 [原字段 'productList']",
        examples=[
            [
                {
                    "asin": "A0AAAA0AAC",
                    "parent_asin": "A0AAAA0AAC",
                    "msku": "000-AA-000AA-0A0A-AA-AB",
                    "lsku": "000-AA-000AA-0A0A-AA-AB",
                    "fnsku": "A000AAA0AB",
                    "product_name": "000-AA-A00AA0AAAB",
                    "title": "000AA Aaa Aaaaaaaaaa Aaaa Aaaaa Aaaaaaaaaaa aaa AA 000 Aaa Aaaaaaaaaa Aaaaa aaa Aaaaaa, 000AA Aaaaaaaaa aaa AA Aaaa 0000a 0000a 0000a 0000a 0000a 0000a 0000a 0000a 0000a AaaaAaa 0000 0000 0001",
                    "thumbnail_url": "https://a.aaaaa-aaaaaa.aaa/aaaaaa/A/00AA0AAAAAA._AA02_.jpg",
                    "item_qty": 100,
                },
            ],
        ],
        # - - - - - - - - - -
        validation_alias="productList",
    )


class PlacementOptionShipmentBoxes(BaseModel):
    """亚马逊FBA货件计划分仓选项装箱"""

    # 货件ID [原字段 'shipmentId']
    shipment_id: str = Field(
        description="货件ID [原字段 'shipmentId']",
        examples=[
            "sh000aa000-aaaa-0aaa-aa00-aa00aaa0a0a1",
        ],
        # - - - - - - - - - -
        validation_alias="shipmentId",
    )
    # 货件重量
    weight: FloatOrNone2Zero = Field(
        description="货件重量, null转换为0",
        examples=[
            68.0,
        ],
    )
    # 货件重量单位 [原字段 'weightUnit']
    weight_unit: StrOrNone2Blank = Field(
        description="货件重量单位, null转换为空字符串 [原字段 'weightUnit']",
        examples=[
            "KG",
        ],
        # - - - - - - - - - -
        validation_alias="weightUnit",
    )
    # 货件体积
    volume: FloatOrNone2Zero = Field(
        description="货件体积, null转换为0",
        examples=[
            0.39,
        ],
    )
    # 货件体积单位 [原字段 'volumeUnit']
    volume_unit: StrOrNone2Blank = Field(
        description="货件体积单位, 按接口原值返回, null转换为空字符串 [原字段 'volumeUnit']",
        examples=[
            "M³",
        ],
        # - - - - - - - - - -
        validation_alias="volumeUnit",
    )
    # 装箱列表 [原字段 'shipmentPackingList']
    boxes: list[PlacementOptionShipmentBox] = Field(
        description="装箱列表, null转换为空列表 [原字段 'shipmentPackingList']",
        examples=[
            [
                {
                    "box_name": "058-DR-308XL-1B1C-UK-KK",
                    "weight": 14.0,
                    "weight_unit": "KG",
                    "length": 40.0,
                    "width": 50.0,
                    "height": 40.0,
                    "dimension_unit": "CM",
                    "box_qty": 1,
                    "items": [
                        {
                            "asin": "A0AAAA0AAC",
                            "parent_asin": "A0AAAA0AAC",
                            "msku": "000-AA-000AA-0A0A-AA-AB",
                            "lsku": "000-AA-000AA-0A0A-AA-AB",
                            "fnsku": "A000AAA0AB",
                            "product_name": "000-AA-A00AA0AAAB",
                            "title": "000AA Aaa Aaaaaaaaaa Aaaa Aaaaa Aaaaaaaaaaa aaa AA 000 Aaa Aaaaaaaaaa Aaaaa aaa Aaaaaa, 000AA Aaaaaaaaa aaa AA Aaaa 0000a 0000a 0000a 0000a 0000a 0000a 0000a 0000a 0000a AaaaAaa 0000 0000 0001",
                            "thumbnail_url": "https://a.aaaaa-aaaaaa.aaa/aaaaaa/A/00AA0AAAAAA._AA02_.jpg",
                            "item_qty": 100,
                        },
                    ],
                },
            ],
        ],
        # - - - - - - - - - -
        validation_alias="shipmentPackingList",
    )

    @field_validator("boxes", mode="before")
    def _validate_boxes(cls, v: object) -> object:
        """接口返回null时提供空装箱列表, 其他输入继续交由既有字段验证。"""
        return [] if v is None else v


class PlacementOptionShipmentsBoxes(BaseModel):
    """亚马逊FBA货件计划分仓选项装箱信息"""

    # 货件分仓方案ID [原字段 'placementOptionId']
    placement_option_id: str = Field(
        description="货件分仓方案ID [原字段 'placementOptionId']",
        examples=[
            "pl00aa0aa0-0000-0000-a0aa-aaaa0a000001",
        ],
        # - - - - - - - - - -
        validation_alias="placementOptionId",
    )
    # 货件分仓状态 [原字段 'placementStatus']
    placement_status: str = Field(
        description="货件分仓状态 [原字段 'placementStatus']",
        examples=[
            "ACCEPTED",
        ],
        # - - - - - - - - - -
        validation_alias="placementStatus",
    )
    # 货件装箱列表 [原字段 'shipmentInformationList']
    shipments: list[PlacementOptionShipmentBoxes] = Field(
        description="货件装箱列表 [原字段 'shipmentInformationList']",
        examples=[
            [
                {
                    "shipment_id": "sh000aa000-aaaa-0aaa-aa00-aa00aaa0a0a1",
                    "weight": 68.0,
                    "weight_unit": "KG",
                    "volume": 0.39,
                    "volume_unit": "M³",
                    "boxes": [
                        {
                            "box_name": "058-DR-308XL-1B1C-UK-KK",
                            "weight": 14.0,
                            "weight_unit": "KG",
                            "length": 40.0,
                            "width": 50.0,
                            "height": 40.0,
                            "dimension_unit": "CM",
                            "box_qty": 1,
                            "items": [
                                {
                                    "asin": "A0AAAA0AAC",
                                    "parent_asin": "A0AAAA0AAC",
                                    "msku": "000-AA-000AA-0A0A-AA-AB",
                                    "lsku": "000-AA-000AA-0A0A-AA-AB",
                                    "fnsku": "A000AAA0AB",
                                    "product_name": "000-AA-A00AA0AAAB",
                                    "title": "000AA Aaa Aaaaaaaaaa Aaaa Aaaaa Aaaaaaaaaaa aaa AA 000 Aaa Aaaaaaaaaa Aaaaa aaa Aaaaaa, 000AA Aaaaaaaaa aaa AA Aaaa 0000a 0000a 0000a 0000a 0000a 0000a 0000a 0000a 0000a AaaaAaa 0000 0000 0001",
                                    "thumbnail_url": "https://a.aaaaa-aaaaaa.aaa/aaaaaa/A/00AA0AAAAAA._AA02_.jpg",
                                    "item_qty": 100,
                                },
                            ],
                        },
                    ],
                },
            ],
        ],
        # - - - - - - - - - -
        validation_alias="shipmentInformationList",
    )


class PlacementOptionBoxes(ResponseV2):
    """亚马逊FBA货件计划分仓选项装箱数据"""

    data: list[PlacementOptionShipmentsBoxes] = Field(
        description="货件分仓方案装箱信息列表 [原字段 'data.placementOptionList']",
        examples=[
            [
                {
                    "placement_option_id": "pl00aa0aa0-0000-0000-a0aa-aaaa0a000001",
                    "placement_status": "ACCEPTED",
                    "shipments": [
                        {
                            "shipment_id": "sh000aa000-aaaa-0aaa-aa00-aa00aaa0a0a1",
                            "weight": 68.0,
                            "weight_unit": "KG",
                            "volume": 0.39,
                            "volume_unit": "M³",
                            "boxes": [
                                {
                                    "box_name": "058-DR-308XL-1B1C-UK-KK",
                                    "weight": 14.0,
                                    "weight_unit": "KG",
                                    "length": 40.0,
                                    "width": 50.0,
                                    "height": 40.0,
                                    "dimension_unit": "CM",
                                    "box_qty": 1,
                                    "items": [
                                        {
                                            "asin": "A0AAAA0AAC",
                                            "parent_asin": "A0AAAA0AAC",
                                            "msku": "000-AA-000AA-0A0A-AA-AB",
                                            "lsku": "000-AA-000AA-0A0A-AA-AB",
                                            "fnsku": "A000AAA0AB",
                                            "product_name": "000-AA-A00AA0AAAB",
                                            "title": "000AA Aaa Aaaaaaaaaa Aaaa Aaaaa Aaaaaaaaaaa aaa AA 000 Aaa Aaaaaaaaaa Aaaaa aaa Aaaaaa, 000AA Aaaaaaaaa aaa AA Aaaa 0000a 0000a 0000a 0000a 0000a 0000a 0000a 0000a 0000a AaaaAaa 0000 0000 0001",
                                            "thumbnail_url": "https://a.aaaaa-aaaaaa.aaa/aaaaaa/A/00AA0AAAAAA._AA02_.jpg",
                                            "item_qty": 100,
                                        },
                                    ],
                                },
                            ],
                        },
                    ],
                },
            ],
        ],
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @model_validator(mode="before")
    def _flatten_data(cls, data: dict[str, object]) -> dict[str, object]:
        """提取data.placementOptionList, 保留既有缺省值及异常行为。"""
        try:
            inner: dict = data.pop("data", {})
            data["data"] = inner.get("placementOptionList", [])
        except Exception:
            raise errors.ResponseDataError(cls.__name__, data=data)
        return data


# . Shipments
class ShipmentAddress(BaseModel):
    """亚马逊FBA货件发货地址"""

    # 国家代码
    country_code: str = Field(
        description="国家代码",
        examples=["AC"],
    )
    # 州或省 [原字段 'state_or_province_code']
    state: str = Field(
        description="州或省 [原字段 'state_or_province_code']",
        examples=["Aaaaaaaak"],
        # - - - - - - - - - -
        validation_alias="state_or_province_code",
    )
    # 城市
    city: str = Field(
        description="城市",
        examples=["Aaaaay"],
    )
    # 地址区域 [原字段 'region']
    district: str = Field(
        description="地址区域 [原字段 'region']",
        examples=["AaaaaAaaaAv"],
        # - - - - - - - - - -
        validation_alias="region",
    )
    # 地址行1
    address_line1: str = Field(
        description="地址行1",
        examples=["AaaaA示AaaaaAa000Aan"],
    )
    # 地址行2
    address_line2: str = Field(
        description="地址行2",
        examples=["0AaaAaaa0000AaaaAaaAd"],
    )
    # 地址名称 [原字段 'name']
    address_name: str = Field(
        description="地址名称 [原字段 'name']",
        examples=["Aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaq"],
        # - - - - - - - - - -
        validation_alias="name",
    )
    # 邮政编码 [原字段 'postal_code']
    postcode: str = Field(
        description="邮政编码 [原字段 'postal_code']",
        examples=["000001"],
        # - - - - - - - - - -
        validation_alias="postal_code",
    )
    # 门牌号 [原字段 'doorplate']
    door_plate: str = Field(
        description="门牌号 [原字段 'doorplate']",
        examples=[""],
        # - - - - - - - - - -
        default="",
        validation_alias="doorplate",
    )
    # 电话号码
    phone: str = Field(
        description="电话号码",
        examples=["00000000007"],
        # - - - - - - - - - -
        default="",
    )


class ShipmentTrackingNumber(BaseModel):
    """亚马逊FBA货件追踪号码"""

    # 包裹ID
    box_id: str = Field(
        description="包裹ID",
        examples=["FBA00AA0A0AAA000134"],
    )
    # 追踪号码
    tracking_number: str = Field(
        description="追踪号码",
        examples=["00000000000000H"],
    )


class ShipmentItem(BaseModel):
    """亚马逊FBA货件商品"""

    # 唯一键
    id: int = Field(
        description="唯一键",
        examples=[2000002],
    )
    asin: StrOrNone2Blank = Field(
        description="亚马逊ASIN，null转为空字符串",
        examples=["A0AA00AAAI"],
    )
    # 亚马逊SKU
    msku: str = Field(
        description="亚马逊SKU",
        examples=["000-AA-000 000-E"],
    )
    # 领星本地SKU [原字段 'sku']
    lsku: str = Field(
        description="领星本地SKU [原字段 'sku']",
        examples=["000-AA-000-000-E"],
        # - - - - - - - - - -
        validation_alias="sku",
    )
    # 亚马逊FNSKU
    fnsku: str = Field(
        description="亚马逊FNSKU",
        examples=["A000000001"],
    )
    # 预处理说明
    prep_instruction: str = Field(
        description="预处理说明",
        examples=["Labeling"],
    )
    # 预处理方
    prep_owner: str = Field(
        description="预处理方",
        examples=["SELLER"],
    )
    # 预处理明细
    prep_details: str = Field(
        description="预处理明细",
        examples=[""],
    )
    # 标签处理方 [原字段 'prep_labelowner']
    label_owner: str = Field(
        description="标签处理方 [原字段 'prep_labelowner']",
        examples=["SELLER"],
        # - - - - - - - - - -
        validation_alias="prep_labelowner",
    )
    # 有效日期 [原字段 'expiration']
    expiration_date: str = Field(
        description="有效日期 [原字段 'expiration']",
        examples=["2035-09-29"],
        # - - - - - - - - - -
        validation_alias="expiration",
    )
    # 生产日期
    release_date: str = Field(
        description="生产日期",
        examples=[""],
    )
    # 初始货件申报数量 [原字段 'init_quantity_shipped']
    init_item_qty: int = Field(
        description="初始货件申报数量 [原字段 'init_quantity_shipped']",
        examples=[200],
        # - - - - - - - - - -
        validation_alias="init_quantity_shipped",
    )
    # 当前货件申报数量 [原字段 'quantity_shipped']
    curr_item_qty: int = Field(
        description="当前货件申报数量 [原字段 'quantity_shipped']",
        examples=[200],
        # - - - - - - - - - -
        validation_alias="quantity_shipped",
    )
    # 箱内商品数量 [原字段 'quantity_in_case']
    box_item_qty: int = Field(
        description="箱内商品数量 [原字段 'quantity_in_case']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="quantity_in_case",
    )
    # 已发货数量 [原字段 'quantity_shipped_local']
    shipped_qty: int = Field(
        description="已发货数量 [原字段 'quantity_shipped_local']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="quantity_shipped_local",
    )
    # 亚马逊配送中心已接收的商品数量 [原字段 'quantity_received']
    received_qty: int = Field(
        description="亚马逊配送中心已接收的商品数量 [原字段 'quantity_received']",
        examples=[200],
        # - - - - - - - - - -
        validation_alias="quantity_received",
    )
    # 库存明细ID [原字段 'ware_house_storage_id']
    warehouse_storage_id: int = Field(
        description="库存明细ID [原字段 'ware_house_storage_id']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="ware_house_storage_id",
    )
    # 发货计划单号列表 [原字段 'shipment_plan_list']
    shipment_plan_numbers: list = Field(
        description="发货计划单号列表 [原字段 'shipment_plan_list']",
        examples=[[]],
        # - - - - - - - - - -
        validation_alias="shipment_plan_list",
    )


class Shipment(BaseModel):
    """亚马逊FBA货件"""

    # 唯一键
    id: int = Field(
        description="唯一键",
        examples=[202566],
    )
    # 领星店铺ID
    sid: int = Field(
        description="领星店铺ID",
        examples=[10014],
    )
    # 领星店铺名称 [原字段 'seller']
    seller_name: str = Field(
        description="领星店铺名称 [原字段 'seller']",
        examples=["000-AA 例合"],
        # - - - - - - - - - -
        validation_alias="seller",
    )
    # FBA货件ID
    shipment_id: str = Field(
        description="FBA货件ID",
        examples=["FBA00AA0A0NH"],
    )
    # FBA货件名称
    shipment_name: str = Field(
        description="FBA货件名称",
        examples=["0.00-AA-AGY"],
    )
    # 货件状态
    # 'WORKING': 卖家已创建货件，但尚未发货
    # 'READY_TO_SHIP': 卖家完成货件穿件, 可以发货
    # 'SHIPPED': 承运人已取件
    # 'IN_TRANSIT': 承运人已通知亚马逊配送中心，知晓货件的存在
    # 'DELIVERED': 承运人已将货件配送至亚马逊配送中心
    # 'CHECK_IN': 货件已在亚马逊配送中心
    # 'RECEIVING': 货件已到达亚马逊配送中心，但有部分商品尚未标记为已收到
    # 'CLOSED': 货件已到达亚马逊配送中心，且所有商品已标记为已收到
    # 'CANCELLED': 卖家在将货件发送至亚马逊配送中心后取消了货件
    # 'DELETED': 卖家在将货件发送至亚马逊配送中心前取消了货件
    # 'ERROR': 货件出错，但其并非亚马逊处理
    shipment_status: str = Field(
        description="货件状态",
        examples=["CLOSED"],
    )
    # 货件事否已完成 [原字段 'is_closed']
    # 有绑定, 按签发差异判断: 1. 发货量>签收量='进行中'; 2. 发货量<=签收量='已完成'
    # 无绑定, 用货件状态判断: DELETED, CANCELED, CLOSED为已完成, 其他为进行中
    # 额外情况: 当货件状态进入CLOSED, CANCELLED, DELETED 之后90天, 自动变为'已完成'
    shipment_closed: int = Field(
        description="货件是否已完成 [原字段 'is_closed']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="is_closed",
    )
    # 承运方式名称 [原字段 'alpha_name']
    transport_name: str = Field(
        description="承运方式名称 [原字段 'alpha_name']",
        examples=["DPD"],
        # - - - - - - - - - -
        validation_alias="alpha_name",
    )
    # 承运方式编码 [原字段 'alpha_code']
    transport_code: str = Field(
        description="承运方式编码 [原字段 'alpha_code']",
        examples=["DPDX"],
        # - - - - - - - - - -
        validation_alias="alpha_code",
    )
    # 运输类型
    shipping_mode: str = Field(
        description="运输类型",
        examples=["GROUND_SMALL_PARCEL"],
    )
    # 运输解决方案
    shipping_solution: str = Field(
        description="运输解决方案",
        examples=["AMAZON_PARTNERED_CARRIER"],
    )
    # 是否同步亚马逊后台 [原字段 'is_synchronous']
    is_synchronized: int = Field(
        description="是否同步亚马逊后台 [原字段 'is_synchronous']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="is_synchronous",
    )
    # 是否上传包装箱信息 [原字段 'is_uploaded_box']
    is_box_info_uploaded: int = Field(
        description="是否上传包装箱信息 [原字段 'is_uploaded_box']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="is_uploaded_box",
    )
    # 货件创建人ID [原字段 'uid']
    creator_id: int = Field(
        description="货件创建人ID [原字段 'uid']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="uid",
    )
    # 货件创建人名称 [原字段 'username']
    creator_name: str = Field(
        description="货件创建人名称 [原字段 'username']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="username",
    )
    # 货件数据创建时间 [原字段 'gmt_create']
    create_time: str = Field(
        description="货件数据创建时间 [原字段 'gmt_create']",
        examples=["2026-09-28 16:57"],
        # - - - - - - - - - -
        validation_alias="gmt_create",
    )
    # 货件数据更新时间 [原字段 'gmt_modified']
    update_time: str = Field(
        description="货件数据更新时间 [原字段 'gmt_modified']",
        examples=["2026-10-21 20:12"],
        # - - - - - - - - - -
        validation_alias="gmt_modified",
    )
    # 货件数据同步时间
    sync_time: str = Field(
        description="货件数据同步时间",
        examples=["2026-10-21 11:03"],
    )
    # 货件创建时间
    working_time: str = Field(
        description="货件创建时间",
        examples=["2026-09-28 16:57"],
    )
    # 承运人已取件时间
    shipped_time: str = Field(
        description="承运人已取件时间",
        examples=["2026-10-17 16:08"],
    )
    # 货件到达亚马逊配送中心后, 开始接收时间
    receiving_time: str = Field(
        description="货件到达亚马逊配送中心后开始接收的时间",
        examples=["2026-10-07 07:10"],
    )
    # 货件到达亚马逊配送中心后, 完成接收时间
    closed_time: str = Field(
        description="货件到达亚马逊配送中心后完成接收的时间",
        examples=["2026-10-21 11:04"],
    )
    # 是否为STA货件 (0: 否, 1: 是)
    is_sta: int = Field(
        description="是否为STA货件 (0: 否, 1: 是)",
        examples=[1],
    )
    is_awd: IntOrNone2Zero = Field(
        description="是否为AWD货件，null或空字符串转为0",
        examples=[0],
    )
    remark: StrOrNone2Blank = Field(
        description="货件备注，null转为空字符串",
        examples=["示例备注"],
    )
    # STA计划名称
    sta_plan_name: str = Field(
        description="STA计划名称",
        examples=["00000000,000aa-00示-例例"],
    )
    # STA计划ID
    sta_inbound_plan_id: str = Field(
        description="STA计划ID",
        examples=["wfa0a0aa00-0aa0-000a-a000-a0000000a86a"],
    )
    # STA货件ID
    sta_shipment_id: str = Field(
        description="STA货件ID",
        examples=["sh00a0aa00-0a00-0000-a00a-000a00a0a023"],
    )
    # STA发货日期 [原字段 'sta_shipment_date']
    sta_shipping_date: str = Field(
        description="STA发货日期 [原字段 'sta_shipment_date']",
        examples=["2026-09-28"],
        # - - - - - - - - - -
        validation_alias="sta_shipment_date",
    )
    # STA送达开始时间
    sta_delivery_start_date: str = Field(
        description="STA送达开始日期",
        examples=["2026-10-25"],
    )
    # STA送达结束时间
    sta_delivery_end_date: str = Field(
        description="STA送达结束日期",
        examples=["2026-11-07"],
    )
    # 提货单号 (BOL)
    bill_of_lading_number: str = Field(
        description="提货单号 (BOL)",
        examples=["00000000000001"],
    )
    # 跟踪编号 (PRO) [原字段 'freight_bill_number']
    freight_pro_number: str = Field(
        description="跟踪编号 (PRO) [原字段 'freight_bill_number']",
        examples=["00000000000001"],
        # - - - - - - - - - -
        validation_alias="freight_bill_number",
    )
    # 亚马逊关联编码 [原字段 'reference_id']
    amazon_reference_id: str = Field(
        description="亚马逊关联编码 [原字段 'reference_id']",
        examples=["0A0A015Q"],
        # - - - - - - - - - -
        validation_alias="reference_id",
    )
    # 亚马逊配送中心编码 [原字段 'destination_fulfillment_center_id']
    fulfillment_center_id: str = Field(
        description="亚马逊配送中心编码 [原字段 'destination_fulfillment_center_id']",
        examples=["LBA4"],
        # - - - - - - - - - -
        validation_alias="destination_fulfillment_center_id",
    )
    # 发货地址
    ship_from_address: ShipmentAddress = Field(
        description="发货地址",
        examples=[
            {
                "country_code": "AC",
                "state": "Aaaaaaaak",
                "city": "Aaaaay",
                "district": "AaaaaAaaaAv",
                "address_line1": "AaaaA示AaaaaAa000Aan",
                "address_line2": "0AaaAaaa0000AaaaAaaAd",
                "address_name": "Aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaq",
                "postcode": "000001",
                "door_plate": "",
                "phone": "00000000007",
            },
        ],
    )
    # 收货地址
    ship_to_address: ShipmentAddress = Field(
        description="收货地址",
        examples=[
            {
                "country_code": "AE",
                "state": "Aaaa Aaaaaaau",
                "city": "Aaaaaaah",
                "district": "",
                "address_line1": "Aaaa 0, Aaaaa Aaam,",
                "address_line2": "Aaaaa Ap",
                "address_name": "Aaaaaa AA AAAA (AE)",
                "postcode": "AA0 0AH",
                "door_plate": "",
                "phone": "",
            },
        ],
    )
    # 追踪号码列表 [原字段 'tracking_number_list']
    tracking_numbers: list[ShipmentTrackingNumber] = Field(
        description="追踪号码列表 [原字段 'tracking_number_list']",
        examples=[
            [
                {
                    "box_id": "FBA00AA0A0AAA000134",
                    "tracking_number": "00000000000000H",
                },
            ],
        ],
        # - - - - - - - - - -
        validation_alias="tracking_number_list",
    )
    # 货件商品列表 [原字段 'item_list']
    items: list[ShipmentItem] = Field(
        description="货件商品列表 [原字段 'item_list']",
        examples=[
            [
                {
                    "id": 2000002,
                    "asin": "A0AA00AAAI",
                    "msku": "000-AA-000 000-E",
                    "lsku": "000-AA-000-000-E",
                    "fnsku": "A000000001",
                    "prep_instruction": "Labeling",
                    "prep_owner": "SELLER",
                    "prep_details": "",
                    "label_owner": "SELLER",
                    "expiration_date": "2035-09-29",
                    "release_date": "",
                    "init_item_qty": 200,
                    "curr_item_qty": 200,
                    "box_item_qty": 0,
                    "shipped_qty": 0,
                    "received_qty": 200,
                    "warehouse_storage_id": 0,
                    "shipment_plan_numbers": [],
                },
            ],
        ],
        # - - - - - - - - - -
        validation_alias="item_list",
    )


class Shipments(ResponseV1):
    """亚马逊FBA货件列表"""

    data: list[Shipment] = Field(
        description="FBA货件列表 [原字段 'data.list']",
        examples=[
            [
                {
                    "id": 202566,
                    "sid": 10014,
                    "seller_name": "000-AA 例合",
                    "shipment_id": "FBA00AA0A0NH",
                    "shipment_name": "0.00-AA-AGY",
                    "shipment_status": "CLOSED",
                    "shipment_closed": 1,
                    "transport_name": "DPD",
                    "transport_code": "DPDX",
                    "shipping_mode": "GROUND_SMALL_PARCEL",
                    "shipping_solution": "AMAZON_PARTNERED_CARRIER",
                    "is_synchronized": 1,
                    "is_box_info_uploaded": 1,
                    "creator_id": 0,
                    "creator_name": "",
                    "create_time": "2026-09-28 16:57",
                    "update_time": "2026-10-21 20:12",
                    "sync_time": "2026-10-21 11:03",
                    "working_time": "2026-09-28 16:57",
                    "shipped_time": "",
                    "receiving_time": "2026-10-07 07:10",
                    "closed_time": "2026-10-21 11:04",
                    "is_sta": 1,
                    "is_awd": 0,
                    "remark": "",
                    "sta_plan_name": "",
                    "sta_inbound_plan_id": "wfa0a0aa00-0aa0-000a-a000-a0000000a86a",
                    "sta_shipment_id": "sh00a0aa00-0a00-0000-a00a-000a00a0a023",
                    "sta_shipping_date": "2026-09-28",
                    "sta_delivery_start_date": "",
                    "sta_delivery_end_date": "",
                    "bill_of_lading_number": "",
                    "freight_pro_number": "",
                    "amazon_reference_id": "0A0A015Q",
                    "fulfillment_center_id": "LBA4",
                    "ship_from_address": {
                        "country_code": "AF",
                        "state": "Aaaaaaaaadq",
                        "city": "AAAAAAAAADI",
                        "district": "",
                        "address_line1": "AAAAAAA AAAA AAAAEY",
                        "address_line2": "AAAAAAA AAAAAEI",
                        "address_name": "ABM",
                        "postcode": "AA0 0DH",
                        "door_plate": "",
                        "phone": "",
                    },
                    "ship_to_address": {
                        "country_code": "AF",
                        "state": "AAAAAAAAX",
                        "city": "Aaa Aaaaaaaadn",
                        "district": "",
                        "address_line1": "Aaaa AA0 Aaaaaaa Aex",
                        "address_line2": "",
                        "address_name": "Aaaaaa AA Aaaaaaaa Aaa. AAA0_AA0 Aaaaav",
                        "postcode": "AA00 0CW",
                        "door_plate": "",
                        "phone": "",
                    },
                    "tracking_numbers": [
                        {
                            "box_id": "FBA00AA0A0AAA000134",
                            "tracking_number": "00000000000000H",
                        },
                    ],
                    "items": [
                        {
                            "id": 2001379,
                            "asin": "A0AA0A0ABU",
                            "msku": "000-AA-000-AP-B",
                            "lsku": "000-AA-000-AO-V",
                            "fnsku": "A0000AA0CL",
                            "prep_instruction": "Labeling",
                            "prep_owner": "SELLER",
                            "prep_details": "",
                            "label_owner": "SELLER",
                            "expiration_date": "",
                            "release_date": "",
                            "init_item_qty": 100,
                            "curr_item_qty": 100,
                            "box_item_qty": 0,
                            "shipped_qty": 0,
                            "received_qty": 100,
                            "warehouse_storage_id": 0,
                            "shipment_plan_numbers": [],
                        },
                    ],
                },
            ],
        ],
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @model_validator(mode="before")
    def _flatten_data(cls, data: dict[str, object]) -> dict[str, object]:
        """提取data.list，保留既有缺省值及异常行为。"""
        try:
            inner: dict = data.pop("data", {})
            data["data"] = inner.get("list", [])
        except Exception:
            raise errors.ResponseDataError(cls.__name__, data=data)
        return data


# . Shipment Details
class ShipmentDetailAddress(BaseModel):
    """亚马逊FBA货件详情发货地址"""

    # 国家代码 [原字段: 'countryCode']
    country_code: StrOrNone2Blank = Field(
        description="国家代码 [原字段: 'countryCode']",
        examples=["AF"],
        # - - - - - - - - - -
        validation_alias="countryCode",
    )
    # 国家
    country: StrOrNone2Blank = Field(
        description="国家",
        examples=["示户"],
    )
    # 州或省代码 [原字段 'stateOrProvinceCode']
    state: StrOrNone2Blank = Field(
        description="州或省代码 [原字段 'stateOrProvinceCode']",
        examples=["Aaaaaaaaadq"],
        # - - - - - - - - - -
        validation_alias="stateOrProvinceCode",
    )
    # 城市
    city: StrOrNone2Blank = Field(
        description="城市",
        examples=["AAAAAAAAADI"],
    )
    # 地址行1 [原字段 'addressLine1']
    address_line1: StrOrNone2Blank = Field(
        description="地址行1 [原字段 'addressLine1']",
        examples=["AAAAAAA AAAA AAAAEY"],
        # - - - - - - - - - -
        validation_alias="addressLine1",
    )
    # 地址行2 [原字段 'addressLine2']
    address_line2: StrOrNone2Blank = Field(
        description="地址行2 [原字段 'addressLine2']",
        examples=["AAAAAAA AAAAAEI"],
        # - - - - - - - - - -
        validation_alias="addressLine2",
    )
    # 地址名称 [原字段 'addressName']
    address_name: StrOrNone2Blank = Field(
        description="地址名称 [原字段 'addressName']",
        examples=["ABM"],
        # - - - - - - - - - -
        validation_alias="addressName",
    )
    # 邮政编码 [原字段 'postalCode']
    postcode: StrOrNone2Blank = Field(
        description="邮政编码 [原字段 'postalCode']",
        examples=["AA0 0DH"],
        # - - - - - - - - - -
        validation_alias="postalCode",
    )
    # 电子邮箱
    email: StrOrNone2Blank = Field(
        description="电子邮箱",
        examples=["Aaaaaa@aaaa.aa.ab"],
    )
    # 电话号码 [原字段 'phoneNumber']
    phone: StrOrNone2Blank = Field(
        description="电话号码 [原字段 'phoneNumber']",
        examples=["+00 00000000001"],
        # - - - - - - - - - -
        validation_alias="phoneNumber",
    )


class ShipmentDetailShipperContact(BaseModel):
    """货件发货方联系人；子字段null转空字符串，缺键仍拒绝。"""

    shipper_name: StrOrNone2Blank = Field(
        description="发货方联系人姓名，null转为空字符串，缺键拒绝 [原字段 'shipperName']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="shipperName",
    )
    shipper_email: StrOrNone2Blank = Field(
        description="发货方联系人邮箱，null转为空字符串，缺键拒绝 [原字段 'email']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="email",
    )
    shipper_phone: StrOrNone2Blank = Field(
        description="发货方联系人电话，null转为空字符串，缺键拒绝 [原字段 'phoneNumber']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="phoneNumber",
    )


class ShipmentDetailTrackingNumber(BaseModel):
    """亚马逊FBA货件追踪号码"""

    # 包裹ID [原字段 'boxId']
    box_id: str = Field(
        description="包裹ID [原字段 'boxId']",
        examples=["FBA00AA0A0AAA000134"],
        # - - - - - - - - - -
        validation_alias="boxId",
    )
    # 追踪号码 [原字段 'trackingNumber']
    tracking_number: str = Field(
        description="追踪号码 [原字段 'trackingNumber']",
        examples=["00000000000000H"],
        # - - - - - - - - - -
        validation_alias="trackingNumber",
    )


class ShipmentDetail(BaseModel):
    """亚马逊FBA货件详情"""

    # 领星店铺ID
    sid: int = Field(
        description="领星店铺ID",
        examples=[10014],
    )
    # 货件ID [原字段 'shipmentId']
    shipment_id: str = Field(
        description="货件ID [原字段 'shipmentId']",
        examples=["sh00a0aa00-0a00-0000-a00a-000a00a0a023"],
        # - - - - - - - - - -
        validation_alias="shipmentId",
    )
    # 货件名称 [原字段 'shipmentName']
    shipment_name: str = Field(
        description="货件名称 [原字段 'shipmentName']",
        examples=["0.00-AA-AGY"],
        # - - - - - - - - - -
        validation_alias="shipmentName",
    )
    # 货件确认ID [原字段 'shipmentConfirmationId']
    shipment_confirmation_id: str = Field(
        description="货件确认ID [原字段 'shipmentConfirmationId']",
        examples=["FBA00AA0A0NH"],
        # - - - - - - - - - -
        validation_alias="shipmentConfirmationId",
    )
    # 货件状态 [原字段 'status']
    shipment_status: str = Field(
        description="货件状态 [原字段 'status']",
        examples=["IN_TRANSIT"],
        # - - - - - - - - - -
        validation_alias="status",
    )
    # 承运方式编码 [原字段 'alphaCode']
    transport_code: str = Field(
        description="承运方式编码 [原字段 'alphaCode']",
        examples=["DPDX"],
        # - - - - - - - - - -
        validation_alias="alphaCode",
    )
    # 运输类型 [原字段 'shippingMode']
    shipping_mode: str = Field(
        description="运输类型 [原字段 'shippingMode']",
        examples=["GROUND_SMALL_PARCEL"],
        # - - - - - - - - - -
        validation_alias="shippingMode",
    )
    # 运输解决方案 [原字段 'shippingSolution']
    shipping_solution: str = Field(
        description="运输解决方案 [原字段 'shippingSolution']",
        examples=["AMAZON_PARTNERED_CARRIER"],
        # - - - - - - - - - -
        validation_alias="shippingSolution",
    )
    # STA发货日期 [原字段 'shipingTime']
    shipping_date: StrOrNone2Blank = Field(
        description="STA发货日期 [原字段 'shipingTime']",
        examples=["2026-09-28"],
        # - - - - - - - - - -
        validation_alias="shipingTime",
    )
    # STA送达开始时间 [原字段 'startDate']
    delivery_start_date: StrOrNone2Blank = Field(
        description="STA送达开始时间 [原字段 'startDate']",
        examples=["2026-10-18"],
        # - - - - - - - - - -
        validation_alias="startDate",
    )
    # STA送达结束时间 [原字段 'endDate']
    delivery_end_date: StrOrNone2Blank = Field(
        description="STA送达结束时间 [原字段 'endDate']",
        examples=["2026-10-25"],
        # - - - - - - - - - -
        validation_alias="endDate",
    )
    # 提货单号 (BOL) [原字段 'pickUpId']
    bill_of_lading_number: StrOrNone2Blank = Field(
        description="提货单号 (BOL) [原字段 'pickUpId']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="pickUpId",
    )
    # 亚马逊关联编码 [原字段 'amazonReferenceId']
    amazon_reference_id: str = Field(
        description="亚马逊关联编码 [原字段 'amazonReferenceId']",
        examples=["0A0A015Q"],
        # - - - - - - - - - -
        validation_alias="amazonReferenceId",
    )
    # 亚马逊配送中心编码 [原字段 'warehouseId']
    fulfillment_center_id: str = Field(
        description="亚马逊配送中心编码 [原字段 'warehouseId']",
        examples=["AAA1"],
        # - - - - - - - - - -
        validation_alias="warehouseId",
    )
    # 入库区域 (中文) [原字段 'inboundRegion']
    inbound_region: str = Field(
        description="入库区域 (中文) [原字段 'inboundRegion']",
        examples=["中部"],
        # - - - - - - - - - -
        validation_alias="inboundRegion",
    )
    # 发货地址 [原字段 'sendAddress']
    ship_from_address: ShipmentDetailAddress = Field(
        description="发货地址 [原字段 'sendAddress']",
        examples=[
            {
                "country_code": "AF",
                "country": "示户",
                "state": "Aaaaaaaaadq",
                "city": "AAAAAAAAADI",
                "address_line1": "AAAAAAA AAAA AAAAEY",
                "address_line2": "AAAAAAA AAAAAEI",
                "address_name": "ABM",
                "postcode": "AA0 0DH",
                "email": "Aaaaaa@aaaa.aa.ab",
                "phone": "+00 00000000001",
            },
        ],
        # - - - - - - - - - -
        validation_alias="sendAddress",
    )
    # 收货地址 [原字段 'shippingAddress']
    ship_to_address: ShipmentDetailAddress = Field(
        description="收货地址 [原字段 'shippingAddress']",
        examples=[
            {
                "country_code": "AF",
                "country": "示户",
                "state": "Aaaa Aaaaaaap",
                "city": "Aaaaaaab",
                "address_line1": "Aaaa 0, Aaaaa Aaag,",
                "address_line2": "Aaaaa Ai",
                "address_name": "Aaaaaa AA AAAA (AB)",
                "postcode": "AA0 0AG",
                "email": "",
                "phone": "",
            },
        ],
        # - - - - - - - - - -
        validation_alias="shippingAddress",
    )
    # 发货方联系人 [原字段 'shipperContact']
    shipper_contact: ShipmentDetailShipperContact = Field(
        description="发货方联系人，对象及三个子字段必填 [原字段 'shipperContact']",
        examples=[{"shipper_name": "", "shipper_email": "", "shipper_phone": ""}],
        # - - - - - - - - - -
        validation_alias="shipperContact",
    )
    # 追踪号码 [原字段 'trackingNumber']
    tracking_number: StrOrNone2Blank = Field(
        description="追踪号码 [原字段 'trackingNumber']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="trackingNumber",
    )
    # 追踪号码列表 [原字段 'trackingNumberList']
    tracking_numbers: list[ShipmentDetailTrackingNumber] = Field(
        description="追踪号码列表 [原字段 'trackingNumberList']",
        examples=[
            [
                {
                    "box_id": "FBA00AA0A0AAA000134",
                    "tracking_number": "00000000000000H",
                },
            ],
        ],
        # - - - - - - - - - -
        validation_alias="trackingNumberList",
    )
    # 货件商品数量 [原字段 'itemCount']
    item_count: int = Field(
        description="货件商品数量 [原字段 'itemCount']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="itemCount",
    )
    # 货件商品列表 [原字段 'itemList']
    items: list[StaPlanItem] = Field(
        description="货件商品列表 [原字段 'itemList']",
        examples=[
            [
                {
                    "asin": "A0AA00AAAI",
                    "parent_asin": "A0AA00AAAI",
                    "msku": "000-AA-000 000-E",
                    "lsku": "000-AA-000-000-E",
                    "fnsku": "A000000001",
                    "product_name": "000-AA-A0AA00AAAI",
                    "title": "AAAAAAA AA-000AA Aaaaa & AA-000AA Aaaaaa - Aaaaa 000+ Aaaaa, Aaaaaaaaaaa aaa Aaaaaaaa Aaaaa 000 000 Aaa Aaaaaaaaaa AA, Aaaaaaa Aaa 000 000 AA aaa Aaaaa Aaaaa AA0000a AA0000a AA0000a AA0000a AA0000f",
                    "thumbnail_url": "https://aaaaa.aaaaaaaaaaaaa.aaa/aaaaaaaa-aaa/000000000000000000/00000000/a00000000a0a0000aa0a000aaaaa0a04.jpg",
                    "prep_owner": "SELLER",
                    "label_owner": "SELLER",
                    "expiration_date": "2035-09-29",
                    "item_qty": 200,
                },
            ],
        ],
        # - - - - - - - - - -
        validation_alias="itemList",
    )


class ShipmentDetails(ResponseV2):
    """亚马逊FBA货件详情数据"""

    data: list[ShipmentDetail] = Field(
        description="货件详情列表 [原字段 'data.shipmentList']",
        examples=[
            [
                {
                    "sid": 10014,
                    "shipment_id": "sh00a0aa00-0a00-0000-a00a-000a00a0a023",
                    "shipment_name": "0.00-AA-AGY",
                    "shipment_confirmation_id": "FBA00AA0A0NH",
                    "shipment_status": "IN_TRANSIT",
                    "transport_code": "DPDX",
                    "shipping_mode": "GROUND_SMALL_PARCEL",
                    "shipping_solution": "AMAZON_PARTNERED_CARRIER",
                    "shipping_date": "2026-09-28",
                    "delivery_start_date": "",
                    "delivery_end_date": "",
                    "bill_of_lading_number": "",
                    "amazon_reference_id": "0A0A015Q",
                    "fulfillment_center_id": "AAA1",
                    "inbound_region": "-",
                    "ship_from_address": {
                        "country_code": "AF",
                        "country": "示户",
                        "state": "Aaaaaaaaadq",
                        "city": "AAAAAAAAADI",
                        "address_line1": "AAAAAAA AAAA AAAAEY",
                        "address_line2": "AAAAAAA AAAAAEI",
                        "address_name": "ABM",
                        "postcode": "AA0 0DH",
                        "email": "Aaaaaa@aaaa.aa.ab",
                        "phone": "+00 00000000001",
                    },
                    "ship_to_address": {
                        "country_code": "AF",
                        "country": "示户",
                        "state": "AAAAAAAAX",
                        "city": "Aaa Aaaaaaaadn",
                        "address_line1": "Aaaa AA0 Aaaaaaa Aex",
                        "address_line2": "",
                        "address_name": "Aaaaaa AA Aaaaaaaa Aaa. AAA0_AA0 Aaaaav",
                        "postcode": "AA00 0CW",
                        "email": "",
                        "phone": "",
                    },
                    "shipper_contact": {
                        "shipper_name": "",
                        "shipper_email": "",
                        "shipper_phone": "",
                    },
                    "tracking_number": "",
                    "tracking_numbers": [
                        {
                            "box_id": "FBA00AA0A0AAA000134",
                            "tracking_number": "00000000000000H",
                        },
                    ],
                    "item_count": 1,
                    "items": [
                        {
                            "asin": "A0AA0A0ABU",
                            "parent_asin": "A0AA0A0ABU",
                            "msku": "000-AA-000-AP-B",
                            "lsku": "000-AA-000-AO-V",
                            "fnsku": "A0000AA0CL",
                            "product_name": "000-AA-A0AA0A0AAE",
                            "title": "Aaaaaaaaa 000AA Aaaa Aaaaa Aaa Aaaaaaaaaa Aaaaa Aaaa Aaaaaaaaaaa aaa AA 000 Aaa Aaaaaaaaaa Aaaaa aaa Aaaaaa Aaaaaaaa, Aaaaaaa Aaa 000 AA aaa Aaaa 0000 0000 AaaaAaa 0000 0000 0000 0000 0004",
                            "thumbnail_url": "https://aaaaa.aaaaaaaaaaaaa.aaa/aaaaaaaa-aaa/000000000000000000/00000000/000a00a000000a0a000a0a0a0aa00001.jpg",
                            "prep_owner": "SELLER",
                            "label_owner": "SELLER",
                            "expiration_date": "",
                            "item_qty": 100,
                        },
                    ],
                },
            ],
        ],
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @model_validator(mode="before")
    def _flatten_data(cls, data: dict[str, object]) -> dict[str, object]:
        """提取data.shipmentList，保留既有缺省值及异常行为。"""
        try:
            inner: dict = data.pop("data", {})
            data["data"] = inner.get("shipmentList", [])
        except Exception:
            raise errors.ResponseDataError(cls.__name__, data=data)
        return data


# . Shipment Boxes
class ShipmentBoxItem(StaItem):
    """亚马逊FBA货件装箱商品"""

    # 箱内商品总数量 [原字段 'quantityInBox']
    item_qty: int = Field(
        description="箱内商品数量 [原字段 'quantityInBox']",
        examples=[100],
        # - - - - - - - - - -
        validation_alias="quantityInBox",
    )


class ShipmentBox(BaseModel):
    """亚马逊FBA货件装箱商品"""

    # 包裹ID [原字段 'packageId']
    package_id: StrOrNone2Blank = Field(
        description="包裹ID [原字段 'packageId']",
        examples=["pk00a000a0-000a-00a0-00a0-0a0a000a0a03"],
        # - - - - - - - - - -
        validation_alias="packageId",
    )
    # 箱子序列 [原字段 'localBoxId']
    box_seq: int = Field(
        description="箱子序列 [原字段 'localBoxId']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="localBoxId",
    )
    # 亚马逊箱子ID [原字段 'boxId']
    box_id: StrOrNone2Blank = Field(
        description="亚马逊箱子ID [原字段 'boxId']",
        examples=["FBA00AAA0AAAA000001"],
        # - - - - - - - - - -
        validation_alias="boxId",
    )
    # 箱子名称 [原字段 'boxName']
    box_name: str = Field(
        description="箱子名称 [原字段 'boxName']",
        examples=["000/000-003"],
        # - - - - - - - - - -
        validation_alias="boxName",
    )
    # 箱子产品总数量 [原字段 'total']
    box_item_qty: int = Field(
        description="箱子产品总数量 [原字段 'total']",
        examples=[100],
        # - - - - - - - - - -
        validation_alias="total",
    )
    # 箱子重量
    weight: float = Field(
        description="箱子重量",
        examples=[13.0],
    )
    # 重量单位 [原字段 'weightUnit']
    weight_unit: str = Field(
        description="重量单位 [原字段 'weightUnit']",
        examples=["KG"],
        # - - - - - - - - - -
        validation_alias="weightUnit",
    )
    # 箱子长度
    length: float = Field(
        description="箱子长度",
        examples=[32.0],
    )
    # 箱子宽度
    width: float = Field(
        description="箱子宽度",
        examples=[52.0],
    )
    # 箱子高度
    height: float = Field(
        description="箱子高度",
        examples=[41.0],
    )
    # 箱子尺寸单位 [原字段 'lengthUnit']
    dimension_unit: str = Field(
        description="箱子尺寸单位 [原字段 'lengthUnit']",
        examples=["CM"],
        # - - - - - - - - - -
        validation_alias="lengthUnit",
    )
    # 商品列表 [原字段 'productList']
    items: list[ShipmentBoxItem] = Field(
        description="商品列表 [原字段 'productList']",
        examples=[
            [
                {
                    "asin": "A0AA00AAAI",
                    "parent_asin": "A0AA00AAAI",
                    "msku": "000-AA-000 000-E",
                    "lsku": "000-AA-000-000-E",
                    "fnsku": "A000000001",
                    "product_name": "000-AA-A0AA00AAAI",
                    "title": "AAAAAAA AA-000AA Aaaaa & AA-000AA Aaaaaa - Aaaaa 000+ Aaaaa, Aaaaaaaaaaa aaa Aaaaaaaa Aaaaa 000 000 Aaa Aaaaaaaaaa AA, Aaaaaaa Aaa 000 000 AA aaa Aaaaa Aaaaa AA0000a AA0000a AA0000a AA0000a AA0000f",
                    "thumbnail_url": "https://aaaaa.aaaaaaaaaaaaa.aaa/aaaaaaaa-aaa/000000000000000000/00000000/a00000000a0a0000aa0a000aaaaa0a04.jpg",
                    "prep_owner": "SELLER",
                    "label_owner": "SELLER",
                    "expiration_date": "2035-09-29",
                    "item_qty": 100,
                },
            ],
        ],
        # - - - - - - - - - -
        validation_alias="productList",
    )


class ShipmentPallet(BaseModel):
    """亚马逊FBA货件装箱托盘"""

    # 托盘重量
    weight: float = Field(
        description="托盘重量",
        examples=[220.0],
    )
    # 重量单位 [原字段 'weightUnit']
    weight_unit: str = Field(
        description="重量单位 [原字段 'weightUnit']",
        examples=["LB"],
        # - - - - - - - - - -
        validation_alias="weightUnit",
    )
    # 托盘长度
    length: float = Field(
        description="托盘长度",
        examples=[160.0],
    )
    # 托盘宽度
    width: float = Field(
        description="托盘宽度",
        examples=[100.0],
    )
    # 托盘高度
    height: float = Field(
        description="托盘高度",
        examples=[180.0],
    )
    # 托盘尺寸单位 [原字段 'lengthUnit']
    dimension_unit: str = Field(
        description="托盘尺寸单位 [原字段 'lengthUnit']",
        examples=["IN"],
        # - - - - - - - - - -
        validation_alias="lengthUnit",
    )
    # 托盘数量 [原字段 'quantity']
    pallet_qty: int = Field(
        description="托盘数量 [原字段 'quantity']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="quantity",
    )
    # 堆叠方式
    stackability: str = Field(
        description="堆叠方式",
        examples=["STACKABLE"],
    )


class ShipmentPackings(BaseModel):
    """亚马逊FBA货件装箱商品"""

    # 货件ID [原字段 'shipmentId']
    shipment_id: str = Field(
        description="货件ID [原字段 'shipmentId']",
        examples=["sh00aa0000-a00a-0000-aa00-a000a0aa00a2"],
        # - - - - - - - - - -
        validation_alias="shipmentId",
    )
    # 装箱列表 [原字段 'shipmentPackingList']
    boxes: list[ShipmentBox] = Field(
        description="装箱列表 [原字段 'shipmentPackingList']",
        examples=[
            [
                {
                    "package_id": "pk00a000a0-000a-00a0-00a0-0a0a000a0a03",
                    "box_seq": 1,
                    "box_id": "FBA00AAA0AAAA000001",
                    "box_name": "000/000-003",
                    "box_item_qty": 100,
                    "weight": 13.0,
                    "weight_unit": "KG",
                    "length": 32.0,
                    "width": 52.0,
                    "height": 41.0,
                    "dimension_unit": "CM",
                    "items": [
                        {
                            "asin": "A0AA00AAAI",
                            "parent_asin": "A0AA00AAAI",
                            "msku": "000-AA-000 000-E",
                            "lsku": "000-AA-000-000-E",
                            "fnsku": "A000000001",
                            "product_name": "000-AA-A0AA00AAAI",
                            "title": "AAAAAAA AA-000AA Aaaaa & AA-000AA Aaaaaa - Aaaaa 000+ Aaaaa, Aaaaaaaaaaa aaa Aaaaaaaa Aaaaa 000 000 Aaa Aaaaaaaaaa AA, Aaaaaaa Aaa 000 000 AA aaa Aaaaa Aaaaa AA0000a AA0000a AA0000a AA0000a AA0000f",
                            "thumbnail_url": "https://aaaaa.aaaaaaaaaaaaa.aaa/aaaaaaaa-aaa/000000000000000000/00000000/a00000000a0a0000aa0a000aaaaa0a04.jpg",
                            "prep_owner": "SELLER",
                            "label_owner": "SELLER",
                            "expiration_date": "2035-09-29",
                            "item_qty": 100,
                        },
                    ],
                },
            ],
        ],
        # - - - - - - - - - -
        validation_alias="shipmentPackingList",
    )
    # 装箱托盘列表 [原字段 'palletList']
    pallets: list[ShipmentPallet] = Field(
        description="装箱托盘列表 [原字段 'palletList']",
        examples=[
            [],
        ],
        # - - - - - - - - - -
        validation_alias="palletList",
    )


class ShipmentBoxes(ResponseV2):
    """亚马逊FBA货件装箱数据"""

    data: list[ShipmentPackings] = Field(
        description="货件装箱数据 [原字段 'data.shipmentList']",
        examples=[
            [
                {
                    "shipment_id": "sh00aa0000-a00a-0000-aa00-a000a0aa00a2",
                    "boxes": [
                        {
                            "package_id": "pk00a000a0-000a-00a0-00a0-0a0a000a0a03",
                            "box_seq": 1,
                            "box_id": "FBA00AAA0AAAA000001",
                            "box_name": "000/000-003",
                            "box_item_qty": 100,
                            "weight": 13.0,
                            "weight_unit": "KG",
                            "length": 32.0,
                            "width": 52.0,
                            "height": 41.0,
                            "dimension_unit": "CM",
                            "items": [
                                {
                                    "asin": "A0AA00AAAI",
                                    "parent_asin": "A0AA00AAAI",
                                    "msku": "000-AA-000 000-E",
                                    "lsku": "000-AA-000-000-E",
                                    "fnsku": "A000000001",
                                    "product_name": "000-AA-A0AA00AAAI",
                                    "title": "AAAAAAA AA-000AA Aaaaa & AA-000AA Aaaaaa - Aaaaa 000+ Aaaaa, Aaaaaaaaaaa aaa Aaaaaaaa Aaaaa 000 000 Aaa Aaaaaaaaaa AA, Aaaaaaa Aaa 000 000 AA aaa Aaaaa Aaaaa AA0000a AA0000a AA0000a AA0000a AA0000f",
                                    "thumbnail_url": "https://aaaaa.aaaaaaaaaaaaa.aaa/aaaaaaaa-aaa/000000000000000000/00000000/a00000000a0a0000aa0a000aaaaa0a04.jpg",
                                    "prep_owner": "SELLER",
                                    "label_owner": "SELLER",
                                    "expiration_date": "2035-09-29",
                                    "item_qty": 100,
                                },
                            ],
                        },
                    ],
                    "pallets": [],
                },
            ],
        ],
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @model_validator(mode="before")
    def _flatten_data(cls, data: dict[str, object]) -> dict[str, object]:
        """提取data.shipmentList，保留既有缺省值及异常行为。"""
        try:
            inner: dict = data.pop("data", {})
            data["data"] = inner.get("shipmentList", [])
        except Exception:
            raise errors.ResponseDataError(cls.__name__, data=data)
        return data


# . Shipment Transports
class ShipmentTransport(BaseModel):
    """亚马逊FBA货件承运选项。"""

    # 承运选项ID [原字段 'transportationOptionId']
    transport_option_id: str = Field(
        description="承运选项ID [原字段 'transportationOptionId']",
        examples=["aa000a00a0-00a0-0000-a00a-a000a0aa00ab"],
        # - - - - - - - - - -
        validation_alias="transportationOptionId",
    )
    # 承运方式名称 [原字段 'alphaName']
    transport_name: str = Field(
        description="承运方式名称 [原字段 'alphaName']",
        examples=["Other"],
        # - - - - - - - - - -
        validation_alias="alphaName",
    )
    transport_alias: StrOrNone2Blank = Field(
        description="承运方式别名, 显式null转为空字符串, 缺键拒绝 [原字段 'alphaAliasName']",
        examples=["其他"],
        # - - - - - - - - - -
        validation_alias="alphaAliasName",
    )
    # 承运方式编码 [原字段 'alphaCode']
    transport_code: str = Field(
        description="承运方式编码 [原字段 'alphaCode']",
        examples=["Other"],
        # - - - - - - - - - -
        validation_alias="alphaCode",
    )
    # 运输类型 [原字段 'shippingMode']
    shipping_mode: str = Field(
        description="运输类型 (GROUND_SMALL_PARCEL: 小包裹快递SPD; FREIGHT_LTL: 汽运零担LTL) [原字段 'shippingMode']",
        examples=["GROUND_SMALL_PARCEL"],
        # - - - - - - - - - -
        validation_alias="shippingMode",
    )
    # 运输解决方案 [原字段 'shippingSolution']
    shipping_solution: str = Field(
        description="运输解决方案 (USE_YOUR_OWN_CARRIER: 其他承运人; AMAZON_PARTNERED_CARRIER: 亚马逊合作承运人) [原字段 'shippingSolution']",
        examples=["USE_YOUR_OWN_CARRIER"],
        # - - - - - - - - - -
        validation_alias="shippingSolution",
    )


class ShipmentTransports(ResponseV2):
    """亚马逊FBA货件承运方式查询结果。"""

    data: list[ShipmentTransport] = Field(
        description="承运方式列表, 由data.transportVOList展开",
        examples=[
            [
                {
                    "transport_option_id": "aa000a00a0-00a0-0000-a00a-a000a0aa00ab",
                    "transport_name": "Other",
                    "transport_alias": "其他",
                    "transport_code": "Other",
                    "shipping_mode": "GROUND_SMALL_PARCEL",
                    "shipping_solution": "USE_YOUR_OWN_CARRIER",
                }
            ]
        ],
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @model_validator(mode="before")
    def _flatten_data(cls, data: dict[str, object]) -> dict[str, object]:
        try:
            inner: dict = data.pop("data", {})
            data["data"] = inner.get("transportVOList", [])
        except Exception:
            raise errors.ResponseDataError(cls.__name__, data=data)
        return data


# . Shipment Receipt Records
class ShipmentReceiptRecord(BaseModel):
    """亚马逊FBA货件接收记录"""

    # 接收记录MD5，与 uid_idx 共同组成唯一索引 [原字段 'unique_md5']
    uid_md5: str = Field(
        description="接收记录MD5，与 uid_idx 共同组成唯一索引 [原字段 'unique_md5']",
        examples=["000a0a00a00a0a000aa00a000aa0a001"],
        # - - - - - - - - - -
        validation_alias="unique_md5",
    )
    uid_idx: int = Field(
        description="单内签收日期索引，与 uid_md5 共同组成唯一索引 [原字段 'unique_index']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="unique_index",
    )
    # 领星店铺ID
    sid: int = Field(
        description="领星店铺ID（接口入参回显，不代表货件实际归属）",
        examples=[10058],
    )
    # 亚马逊SKU [原字段 'sku']
    msku: str = Field(
        description="亚马逊MSKU [原字段 'sku']",
        examples=["000-000-AA-000AA-0A-AA-AA-Aex"],
        # - - - - - - - - - -
        validation_alias="sku",
    )
    # 亚马逊FNSKU
    fnsku: str = Field(
        description="亚马逊FNSKU",
        examples=["A000AAAA0I"],
    )
    # 商品标题 [原字段 'product_name']
    title: str = Field(
        description="商品标题 [原字段 'product_name']",
        examples=[
            "000AA Aaa Aaaaaaaaaa, 000AA aaa AA 000 Aaa Aaaaaaaaaa Aaaaaaaaaaa aaa AA 000 aaa AaaaAaa 0000 0000 0000a 0000a Aaaaaaa Aaaa 0000 0000a Aaaa 0000 0000a 0000a 0000a Aaaa Aaa 0000(0 Aaaaj)"
        ],
        # - - - - - - - - - -
        validation_alias="product_name",
    )
    # 货件ID [原字段 'fba_shipment_id']
    shipment_id: str = Field(
        description="FBA货件单号 [原字段 'fba_shipment_id']",
        examples=["FBA00A0AAAAB"],
        # - - - - - - - - - -
        validation_alias="fba_shipment_id",
    )
    # 亚马逊配送中心编码
    fulfillment_center_id: str = Field(
        description="亚马逊配送中心编码",
        examples=["LBA4"],
    )
    # 亚马逊配送中心国家代码 [原字段 'country']
    country_code: str = Field(
        description="配送中心国家代码 [原字段 'country']",
        examples=["GB"],
        # - - - - - - - - - -
        validation_alias="country",
    )
    # 货件接收数量 [原字段 'quantity']
    received_qty: int = Field(
        description="货件接收数量 [原字段 'quantity']",
        examples=[300],
        # - - - - - - - - - -
        validation_alias="quantity",
    )
    # 货件接收日期 [原字段 'received_date_report']
    received_date: str = Field(
        description="处理后的接收日期 [原字段 'received_date_report']",
        examples=["2026-09-03"],
        # - - - - - - - - - -
        validation_alias="received_date_report",
    )
    # 货件接收时间 (UTC) [原字段 'received_date']
    received_time_utc: str = Field(
        description="接口UTC接收时间字符串，保留原文 [原字段 'received_date']",
        examples=["2026-09-03T00:00:00+00:00"],
        # - - - - - - - - - -
        validation_alias="received_date",
    )
    received_time_local: StrOrNone2Blank = Field(
        description="货件接收当地时间原文，null转为空串，不解析或调整时区 [原字段 'received_date_locale']",
        examples=["2026-09-03T00:00:00+00:00"],
        # - - - - - - - - - -
        validation_alias="received_date_locale",
    )
    # 货件接收时间 (时间戳) [原字段 'received_date_timestamp']
    received_time_ts: int = Field(
        description="接口接收时间戳数值，保留原值 [原字段 'received_date_timestamp']",
        examples=[1788364800],
        # - - - - - - - - - -
        validation_alias="received_date_timestamp",
    )


class ShipmentReceiptRecords(ResponseV1):
    """亚马逊FBA货件接收记录"""

    data: list[ShipmentReceiptRecord] = Field(
        description="FBA货件接收明细列表",
        examples=[
            [
                {
                    "uid_md5": "000a0a00a00a0a000aa00a000aa0a001",
                    "uid_idx": 0,
                    "sid": 10058,
                    "msku": "000-000-AA-000AA-0A-AA-AA-Aex",
                    "fnsku": "A000AAAA0I",
                    "title": "000AA Aaa Aaaaaaaaaa, 000AA aaa AA 000 Aaa Aaaaaaaaaa Aaaaaaaaaaa aaa AA 000 aaa AaaaAaa 0000 0000 0000a 0000a Aaaaaaa Aaaa 0000 0000a Aaaa 0000 0000a 0000a 0000a Aaaa Aaa 0000(0 Aaaaj)",
                    "shipment_id": "FBA00A0AAAAB",
                    "fulfillment_center_id": "LBA4",
                    "country_code": "GB",
                    "received_qty": 300,
                    "received_date": "2026-09-03",
                    "received_time_utc": "2026-09-03T00:00:00+00:00",
                    "received_time_local": "2026-09-03T00:00:00+00:00",
                    "received_time_ts": 1788364800,
                }
            ]
        ],
    )


# . Shipment Delivery Address
class ShipmentDeliveryAddress(BaseModel):
    """亚马逊FBA货件收货地址"""

    # 收件国家 [原字段 'ship_to_country']
    country: str = Field(
        description="收件国家。 [原字段 'ship_to_country']",
        examples=["Aaaaab"],
        # - - - - - - - - - -
        validation_alias="ship_to_country",
    )

    # 收件省份代码 [原字段 'ship_to_province_code']
    state: str = Field(
        description="收件省份代码。 [原字段 'ship_to_province_code']",
        examples=["AC"],
        # - - - - - - - - - -
        validation_alias="ship_to_province_code",
    )

    # 收件城市 [原字段 'ship_to_city']
    city: str = Field(
        description="收件城市。 [原字段 'ship_to_city']",
        examples=["Aaaaaac"],
        # - - - - - - - - - -
        validation_alias="ship_to_city",
    )

    # 收件人详细地址 [原字段 'ship_to_address']
    address: str = Field(
        description="收件人详细地址。 [原字段 'ship_to_address']",
        examples=["00000 00 Aab"],
        # - - - - - - - - - -
        validation_alias="ship_to_address",
    )

    # 收件人邮政编码 [原字段 'ship_to_postal_code']
    postcode: str = Field(
        description="收件人邮政编码。 [原字段 'ship_to_postal_code']",
        examples=["A0A 0A1"],
        # - - - - - - - - - -
        validation_alias="ship_to_postal_code",
    )

    # 收件人名称 [原字段 'ship_to_name']
    receiver_name: str = Field(
        description="收件人名称。 [原字段 'ship_to_name']",
        examples=["AAA1"],
        # - - - - - - - - - -
        validation_alias="ship_to_name",
    )


class ShipmentDeliveryAddressData(ResponseV1):
    """亚马逊FBA货件收货地址"""

    data: ShipmentDeliveryAddress = Field(
        description="货件收货地址详情。",
        examples=[
            {
                "country": "Aaaaab",
                "state": "AC",
                "city": "Aaaaaac",
                "address": "00000 00 Aab",
                "postcode": "A0A 0A1",
                "receiver_name": "AAA1",
            }
        ],
    )


# . Ship From Addresses
class ShipFromAddress(BaseModel):

    # 领星店铺ID
    sid: int = Field(
        description="领星店铺ID。",
        examples=[10001],
    )
    # 领星店铺名称
    seller_name: str = Field(
        description="领星店铺名称。",
        examples=["000-示例示-AB"],
    )
    # 店铺国家名称 [原字段 'seller_country_name']
    seller_country: str = Field(
        description="店铺国家名称。 [原字段 'seller_country_name']",
        examples=["示店"],
        # - - - - - - - - - -
        validation_alias="seller_country_name",
    )
    # 地址ID [原字段 'id' | 唯一键]
    address_id: int = Field(
        description="发货地址唯一ID。 [原字段 'id']",
        examples=[2001],
        # - - - - - - - - - -
        validation_alias="id",
    )
    # 地址别名 [原字段 'alias_name']
    address_alias: str = Field(
        description="地址别名。 [原字段 'alias_name']",
        examples=["示例示例示名"],
        # - - - - - - - - - -
        validation_alias="alias_name",
    )
    # 国家代码
    country_code: str = Field(
        description="发货国家/地区代码。",
        examples=["AB"],
    )
    # 国家名称 [原字段 'country_name']
    country: str = Field(
        description="发货国家/地区名称。 [原字段 'country_name']",
        examples=["示例 示称"],
        # - - - - - - - - - -
        validation_alias="country_name",
    )
    # 州或省 [原字段 'province']
    state: str = Field(
        description="省/州/地区；美国发货地址的省/州代码由服务端要求为2位。 [原字段 'province']",
        examples=["Aaaaaaaab"],
        # - - - - - - - - - -
        validation_alias="province",
    )
    # 城市
    city: str = Field(
        description="城市。",
        examples=["Aaaaad"],
    )
    # 区域 [原字段 'region']
    district: str = Field(
        description="区。 [原字段 'region']",
        examples=["Aaaaaaaac"],
        # - - - - - - - - - -
        validation_alias="region",
    )
    # 地址行1 [原字段 'street_detail1']
    address_line1: str = Field(
        description="街道地址1。 [原字段 'street_detail1']",
        examples=["A0 0000, Aaaaa AB"],
        # - - - - - - - - - -
        validation_alias="street_detail1",
    )
    # 地址行2 [原字段 'street_detail2']
    address_line2: str = Field(
        description="街道地址2。 [原字段 'street_detail2']",
        examples=["aaaaaaa2"],
        # - - - - - - - - - -
        validation_alias="street_detail2",
    )
    # 邮政编码 [原字段 'zip_code']
    postcode: str = Field(
        description="邮政编码。 [原字段 'zip_code']",
        examples=["000001"],
        # - - - - - - - - - -
        validation_alias="zip_code",
    )
    # 发件人名称 [原字段 'sender_name']
    shipper_name: str = Field(
        description="发货方名称。 [原字段 'sender_name']",
        examples=["AAAB"],
        # - - - - - - - - - -
        validation_alias="sender_name",
    )
    # 公司名称
    company_name: str = Field(
        description="公司名称。",
        examples=["示例示名"],
        # - - - - - - - - - -
        validation_alias="company_name",
    )
    # 电话号码
    phone: str = Field(
        description="电话号码。",
        examples=["0000000001"],
    )
    # 电子邮箱
    email: str = Field(
        description="电子邮箱。",
        examples=["aaab@xxxx.test"],
    )
    # 是否为默认地址
    is_default: int = Field(
        description="是否默认地址：0否，1是。",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="is_default",
    )


class ShipFromAddresses(ResponseV1):
    """亚马逊FBA货件发货地址"""

    data: list[ShipFromAddress] = Field(
        description="发货地址列表。",
        examples=[
            [
                {
                    "sid": 10001,
                    "seller_name": "000-示例示-AB",
                    "seller_country": "示店",
                    "address_id": 2001,
                    "address_alias": "示例示例示名",
                    "country_code": "AB",
                    "country": "示例 示称",
                    "state": "Aaaaaaaab",
                    "city": "Aaaaad",
                    "district": "Aaaaaaaac",
                    "address_line1": "A0 0000, Aaaaa AB",
                    "address_line2": "aaaaaaa2",
                    "postcode": "000001",
                    "shipper_name": "AAAB",
                    "company_name": "示例示名",
                    "phone": "0000000001",
                    "email": "aaab@xxxx.test",
                    "is_default": 0,
                }
            ]
        ],
    )
