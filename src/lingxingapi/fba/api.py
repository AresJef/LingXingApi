# -*- coding: utf-8 -*-c
from __future__ import annotations

import datetime
from typing import Literal
from lingxingapi import errors
from lingxingapi.base.api import BaseAPI
from lingxingapi.fba import param, route, schema

# Type Aliases ---------------------------------------------------------------------------------------------------------
STA_STATUS = Literal["ACTIVE", "VOIDED", "SHIPPED", "ERRORED"]
SHIPMENT_STATUS = Literal[
    "WORKING",
    "READY_TO_SHIP",
    "SHIPPED",
    "RECEIVING",
    "CLOSED",
    "CANCELLED",
    "DELETED",
]
ADDRESS_SEARCH_FIELD = Literal["alias_name", "sender_name"]


# API ------------------------------------------------------------------------------------------------------------------
class FbaAPI(BaseAPI):
    """领星API `FBA数据` 接口

    ## Notice
    请勿直接实例化此类
    """

    # 公共 API --------------------------------------------------------------------------------------
    # . FBA货件(STA)
    async def StaPlans(
        self,
        start_date: str | datetime.date | datetime.datetime,
        end_date: str | datetime.date | datetime.datetime,
        date_type: int,
        *,
        plan_name: str | None = None,
        shipment_ids: str | list[str] | None = None,
        statuses: STA_STATUS | list[STA_STATUS] | None = None,
        sids: int | list[int] | None = None,
        page: int = 1,
        length: int = 200,
    ) -> schema.StaPlans:
        """查询STA任务列表。

        ## Docs
        领星接口文档: FBA - FBA货件(STA).[查询STA任务列表](https://apidoc.lingxing.com/new/api-docs/FBA/QuerySTATaskList/)

        Args:
            start_date (str | datetime.date | datetime.datetime): 开始日期（北京时间），双闭区间；按输入自身日历分量取日期，不自动转换时区。
            end_date (str | datetime.date | datetime.datetime): 结束日期（北京时间），双闭区间，采用与 start_date 相同的日期归一化规则。
            date_type (int): 日期类型，1为创建日期，2为计划更新日期（planUpdateTime）。
            plan_name (str | None): STA计划名称，模糊搜索，默认 None（不筛选）。
            shipment_ids (str | list[str] | None): 货件ID或货件单号，精确搜索，默认 None（不筛选）。
            statuses (str | list[str] | None): STA计划状态，可选 ACTIVE、VOIDED、SHIPPED、ERRORED，默认 None（不筛选）。
            sids (int | list[int] | None): 领星店铺ID，默认 None（不筛选）。
            page (int): 分页页码，默认 1。
            length (int): 分页大小，默认 200；服务端上限200，超限由服务端校验并按现有SDK错误映射抛出异常。

        Returns:
            fba.schema.StaPlans: STA计划列表及响应元信息。

        Examples:
            查询STA计划并查看返回数据。

            .. code-block:: python

                result = await client.fba.StaPlans(
                    start_date="2024-01-01",
                    end_date="2026-10-18",
                    date_type=1,
                    length=2,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # 提示信息
                    "message": "success",
                    # 错误信息 [原字段 'errorDetails']
                    "errors": [],
                    # 请求ID [原字段 'requestId']
                    "request_id": "00000000-0000-0000-0000-000000000001",
                    # 响应时间 [原字段 'responseTime']
                    "response_time": "2026-10-19 12:00:00",
                    # 响应数据量
                    "response_count": 2,
                    # 总数据量 [原字段 'data.total']
                    "total_count": 2,
                    # 响应数据 [原字段 'data.records']
                    "data": [
                        {
                            # 领星店铺ID
                            "sid": 1131,
                            # STA计划ID [原字段 'inboundPlanId']
                            "inbound_plan_id": "wfa00000a0-a000-0000-0000-aaa0000aa02e",
                            # STA计划名称 [原字段 'planName']
                            "plan_name": "00000000,000aa-0示-示称",
                            # 计划状态
                            "status": "SHIPPED",
                            # 分仓类型 (1: 先装箱再分仓, 2: 先分仓再装箱) [原字段 'positionType']
                            "position_type": "1",
                            # 创建时间 [原字段 'gmtCreate']
                            "create_time": "2024-12-17 09:51",
                            # 计划创建时间 [原字段 'planCreateTime']
                            "plan_create_time": "2024-12-17 09:51",
                            # 更新时间 [原字段 'gmtModified']
                            "update_time": "2025-04-29 21:14",
                            # 计划更新时间 [原字段 'planUpdateTime']
                            "plan_update_time": "2024-12-18 11:56",
                            # 货件列表 [原字段 'shipmentList']
                            "shipments": [
                                {
                                    # 货件ID [原字段 'shipmentId']
                                    "shipment_id": "sh00000a00-a0a0-0a0a-a0a0-00aa00a00022",
                                    # 货件确认ID [原字段 'shipmentConfirmationId']
                                    "shipment_confirmation_id": "FBA00A0AAAAB",
                                    # 货件状态 [原字段 'status']
                                    "shipment_status": "",
                                    # 取件ID [原字段 'pickUpId']
                                    "pick_up_id": "AAA00A0AAAAC",
                                    # 运单号 [原字段 'freightBillNumber']
                                    "freight_bill_number": "0000000002",
                                },
                            ],
                            # 计划商品列表 [原字段 'inboundPlanItemList']
                            "items": [
                                {
                                    # 亚马逊ASIN
                                    "asin": "A0AAAAAAW3",
                                    # 父ASIN [原字段 'parentAsin']
                                    "parent_asin": "A0AAAAAAW3",
                                    # 亚马逊SKU
                                    "msku": "000-00-AAAA-AA-000AA-AAAA-AA-AAA-B",
                                    # 领星本地SKU [原字段 'sku']
                                    "lsku": "000-00-AAAA-AA-000AA-AAAA-AA-AAA-B",
                                    # 亚马逊FNSKU
                                    "fnsku": "A000A00021",
                                    # 领星本地商品名称 [原字段 'productName']
                                    "product_name": "示名名",
                                    # 商品标题
                                    "title": "000aa Aaa Aaaaaaaaaa aaa AA Aaaaaaar",
                                    # 商品缩略图 [原字段 'url']
                                    "thumbnail_url": "https://a.aaaaa-aaaaaa.aaa/aaaaaa/A/00Aa0aaAA0A._AA27_.jpg",
                                    # 预处理方 [原字段 'prepOwner']
                                    "prep_owner": "SELLER",
                                    # 标签处理方 [原字段 'labelOwner']
                                    "label_owner": "SELLER",
                                    # 有效日期 [原字段 'expiration']
                                    "expiration_date": "2025-05-30",
                                    # 货件申报数量 [原字段 'quantity']
                                    "item_qty": 234,
                                },
                            ],
                        },
                        ...,
                    ],
                }
        """
        url = route.STA_PLANS
        # 解析并验证参数
        args = {
            "start_date": start_date,
            "end_date": end_date,
            "date_type": date_type,
            "plan_name": plan_name,
            "shipment_ids": shipment_ids,
            "statuses": statuses,
            "sids": sids,
            "page": page,
            "length": length,
        }
        try:
            p = param.StaPlans.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.StaPlans.model_validate(data)

    async def StaPlanDetail(
        self,
        sid: int,
        inbound_plan_id: str,
    ) -> schema.StaPlanDetailData:
        """查询单个STA计划的完整详情。

        ## Docs
        - 领星接口文档: FBA - FBA货件(STA).[查询STA任务详情](https://apidoc.lingxing.com/new/api-docs/FBA/StaTaskDetail/)

        Args:
            sid (int): 领星店铺ID。沿用非负整数转换，计划归属由服务端校验。
            inbound_plan_id (str): STA计划ID，来源为StaPlans返回的StaPlan.inbound_plan_id。
                去除两端空白后须为非空字符串；不额外限制UUID外形或长度。

        Returns:
            fba.schema.StaPlanDetailData: 单个STA计划详情，不分页。data为对象，响应和总数量均为1；
                包含计划、货件、发货地址与商品。position_type保留字符串，空货件列表保留为空列表。
                计划不存在或不属于指定店铺时由服务端返回业务错误，沿用SDK错误码映射。

        Examples:
            查询并打印结果。列表只展示一个代表项，计数保留完整结果的原值。

            .. code-block:: python

                result = await client.fba.StaPlanDetail(
                    sid=1131,
                    inbound_plan_id="wfa0000aa0-a000-00a0-a0a0-aa0aaaaa0ab3",
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # 提示信息
                    "message": "操作成功",
                    # 错误信息 [原字段 'errorDetails']
                    "errors": [],
                    # 请求ID [原字段 'requestId']
                    "request_id": "00000000000000000000000000000000.0000000000504",
                    # 响应时间 [原字段 'responseTime']
                    "response_time": "2001-05-07T05:14:37.000",
                    # 响应数据量
                    "response_count": 1,
                    # 总数据量
                    "total_count": 1,
                    # STA计划详情
                    "data": {
                        # STA计划ID [原字段 'inboundPlanId']
                        "inbound_plan_id": "wfa0000aa0-a000-00a0-a0a0-aa0aaaaa0ab3",
                        # 计划名称 [原字段 'planName']
                        "plan_name": "",
                        # 计划状态
                        "status": "SHIPPED",
                        # 分仓类型 (1: 先装箱再分仓, 2: 先分仓再装箱) [原字段 'positionType']
                        "position_type": "2",
                        # 创建时间 [原字段 'gmtCreate']
                        "create_time": "2026-08-19 15:16",
                        # 计划创建时间 [原字段 'planCreateTime']
                        "plan_create_time": "2026-08-19 14:38",
                        # 更新时间 [原字段 'gmtModified']
                        "update_time": "2026-08-30 13:58",
                        # 计划更新时间 [原字段 'planUpdateTime']
                        "plan_update_time": "2026-08-29 12:54",
                        # 货件列表 [原字段 'shipmentList']
                        "shipments": [
                            {
                                # 货件ID [原字段 'shipmentId']
                                "shipment_id": "sh00000a00-a0a0-0a0a-a0a0-00aa00a00022",
                                # 货件确认ID [原字段 'shipmentConfirmationId']
                                "shipment_confirmation_id": "FBA00A0AAAAB",
                                # 货件状态 [原字段 'status']
                                "shipment_status": "SHIPPED",
                                # 取件ID [原字段 'pickUpId']
                                "pick_up_id": "AAA00A0AAAAC",
                                # 运单号 [原字段 'freightBillNumber']
                                "freight_bill_number": "0000000002",
                            },
                        ],
                        # 发货地址 [原字段 'addressVO']
                        "shipment_address": {
                            # 国家代码 [原字段 'countryCode']
                            "country_code": "GB",
                            # 国家名称 [原字段 'countryName']
                            "country": "GB",
                            # 州或省代码 [原字段 'stateOrProvinceCode']
                            "state": "AAAAAAAA AAAAAAG",
                            # 城市
                            "city": "AAAAAAB",
                            # 发货地址行1 [原字段 'addressLine1']
                            "address_line1": "AAAAAAAAAA AAAAAI",
                            # 发货地址行2 [原字段 'addressLine2']
                            "address_line2": "AAAA 000, 0/A, 007",
                            # 邮政编码 [原字段 'postalCode']
                            "postcode": "AA0 0AE",
                            # 发货人姓名 [原字段 'shipperName']
                            "shipper_name": "AAAA AAAA AAAAAAAD",
                            # 电子邮件
                            "email": "AAAAAAAAA000000-AA@aaaaaaa.aab",
                            # 电话号码 [原字段 'phoneNumber']
                            "phone": "+000000000001",
                        },
                        # 计划商品列表 [原字段 'productList']
                        "items": [
                            {
                                # 亚马逊ASIN
                                "asin": "A0AAAAA230",
                                # 父ASIN [原字段 'parentAsin']
                                "parent_asin": "A0AAAAA230",
                                # 亚马逊SKU
                                "msku": "000-000-AA-000AA-0A-AA-AA-Aex",
                                # 领星本地SKU [原字段 'sku']
                                "lsku": "000-000-AA-000AA-0A-AA-AA-Abe",
                                # 亚马逊FNSKU
                                "fnsku": "A000AAAA0I",
                                # 领星本地商品名称 [原字段 'productName']
                                "product_name": "000-AA-A0AAAAA027",
                                # 商品标题
                                "title": "000AA Aaa Aaaaaaaaaa, 000AA aaa AA 000 Aaa Aaaaaaaaaa Aaaaaaaaaaa aaa AA 000 aaa AaaaAaa 0000 0000 0000a 0000a Aaaaaaa Aaaa 0000 0000a Aaaa 0000 0000a 0000a 0000a Aaaa Aaa 0000(0 Aaaaj)",
                                # 商品缩略图 [原字段 'url']
                                "thumbnail_url": "https://a.aaaaa-aaaaaa.aaa/aaaaaa/A/000aaa0aAaA._AA12_.jpg",
                                # 预处理方 [原字段 'prepOwner']
                                "prep_owner": "SELLER",
                                # 标签处理方 [原字段 'labelOwner']
                                "label_owner": "SELLER",
                                # 有效日期 [原字段 'expiration']
                                "expiration_date": "",
                                # 货件申报数量 [原字段 'quantity']
                                "item_qty": 300,
                            },
                        ],
                    },
                }
        """
        url = route.STA_PLAN_DETAIL
        # 解析并验证参数
        args = {
            "sid": sid,
            "inbound_plan_id": inbound_plan_id,
        }
        try:
            p = param.StaID.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.StaPlanDetailData.model_validate(data)

    async def PackingGroups(
        self,
        sid: int,
        inbound_plan_id: str,
    ) -> schema.PackingGroups:
        """查询STA包装组。

        ## Docs
        领星接口文档: FBA - FBA货件(STA).[查询包装组](https://apidoc.lingxing.com/new/api-docs/FBA/ListPackingGroupItems/)

        Args:
            sid (int): 领星店铺ID，沿用非负整数转换。
            inbound_plan_id (str): STA计划ID，来源为StaPlan.inbound_plan_id；去除两端空白后须非空。

        Returns:
            fba.schema.PackingGroups: 包装组列表，不分页；response_count和total_count为包装组数量。
                服务端对不存在、不规范ID或店铺不匹配可能返回成功空列表，不能证明计划存在或店铺归属。
                缺必填参数的服务端响应为业务码400；不额外增加计划存在性或归属校验。

        Examples:
            以下为脱敏后的结构示例；无包装组时data为空列表，两项计数为0。

            .. code-block:: python

                result = await client.fba.PackingGroups(
                    sid=1193,
                    inbound_plan_id="wf00aaaa0a-0a0a-0a0a-000a-0aaa0a000abd",
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # 提示信息
                    "message": "操作成功",
                    # 错误信息 [原字段 'errorDetails']
                    "errors": [],
                    # 请求ID [原字段 'requestId']
                    "request_id": "00000000000000000000000000000000.0000000000441",
                    # 响应时间 [原字段 'responseTime']
                    "response_time": "2001-05-07T05:14:42.000",
                    # 响应数据量
                    "response_count": 1,
                    # 总数据量
                    "total_count": 1,
                    # 包装组列表, 服务端成功空结果返回空列表 [原字段 'data.packingGroupList']
                    "data": [
                        {
                            # 包装组ID [原字段 'packingGroupId']
                            "packing_group_id": "pg000aa000-0000-0000-a0a0-00aa000aa001",
                            # 包装组商品列表 [原字段 'packingGroupItemList']
                            "items": [
                                {
                                    # 亚马逊ASIN
                                    "asin": "A0AAAAA0JH",
                                    # 父ASIN [原字段 'parentAsin']
                                    "parent_asin": "A0AAAAAC57",
                                    # 亚马逊SKU
                                    "msku": "000-AA-000AA-0A0A-Aak",
                                    # 领星本地SKU [原字段 'sku']
                                    "lsku": "000-AA-000AA-0A0A-Aag",
                                    # 亚马逊FNSKU
                                    "fnsku": "A000AAA0AO",
                                    # 领星本地商品名称 [原字段 'productName']
                                    "product_name": "000-AA-A0AAAAA0AH",
                                    # 商品标题
                                    "title": (
                                        "AA-000AA AA-000AA Aaaaaaaaaaa aaa Aaaaa 000 "
                                        "000 Aaa Aaaaaaaaaa aaa Aaaaa AA0000a AA0000a "
                                        "AA0000 AA0000a AA0000a AA0000a AA0000a "
                                        "AA0000a AA0000a AA0000a (0 Aaaaa 0 Aaaabe)"
                                    ),
                                    # 商品缩略图 [原字段 'url']
                                    "thumbnail_url": "https://a.aaaaa-aaaaaa.aaa/aaaaaa/A/00AaAaAa+aA._AA17_.jpg",
                                    # 预处理方 [原字段 'prepOwner']
                                    "prep_owner": "SELLER",
                                    # 标签处理方 [原字段 'labelOwner']
                                    "label_owner": "SELLER",
                                    # 有效日期 [原字段 'expiration']
                                    "expiration_date": "",
                                    # 货件申报数量 [原字段 'quantity']
                                    "item_qty": 44,
                                },
                            ],
                        },
                    ],
                }
        """
        url = route.PACKING_GROUPS
        # 解析并验证参数
        args = {
            "sid": sid,
            "inbound_plan_id": inbound_plan_id,
        }
        try:
            p = param.StaID.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.PackingGroups.model_validate(data)

    async def PackingGroupBoxes(
        self,
        sid: int,
        inbound_plan_id: str,
        packing_group_ids: str | list[str] | tuple[str, ...],
    ) -> schema.PackingGroupBoxes:
        """查询STA包装组装箱信息。

        ## Docs
        领星接口文档: FBA - FBA货件(STA).[查询STA任务包装组装箱信息](https://apidoc.lingxing.com/new/api-docs/FBA/QuerySTATaskBoxInformation/)

        Args:
            sid (int): 领星店铺ID，沿用非负整数转换。必须使用该计划所属店铺的SID；
                SID错配或为0时，服务端仍可能返回箱子，但商品资料为空，成功不表示归属正确。
            inbound_plan_id (str): STA计划ID，来源为StaPlan.inbound_plan_id；裁剪后须非空。
            packing_group_ids (str | list[str] | tuple[str, ...]): 同一计划的包装组ID，
                来源为PackingGroups.packing_group_id。单字符串转为一项列表，list/tuple逐项裁剪非空字符串，
                保留顺序和重复项；不拆分逗号字符串。空列表由服务端以业务码400拒绝。
                无匹配包装组或计划时由服务端拒绝；混合已知、未知ID可能只返回已知项，不能证明全部ID有效。

        Returns:
            fba.schema.PackingGroupBoxes: 包装组及其箱子、商品，不分页；两项计数均为包装组数量。
                商品数量来自quantityInBox，箱内总量来自total；箱号数字字符串转为整数，尺寸和重量转为float。
                商品有效日期null转为空字符串；箱内处理方的空值保留，不用包装组级别的处理方补齐。

        Examples:
            以下为脱敏后的完整非空返回示例。

            .. code-block:: python

                result = await client.fba.PackingGroupBoxes(
                    sid=1193,
                    inbound_plan_id="wf00aaaa0a-0a0a-0a0a-000a-0aaa0a000abd",
                    packing_group_ids=["pg000aa000-0000-0000-a0a0-00aa000aa001"],
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # 提示信息
                    "message": "操作成功",
                    # 错误信息 [原字段 'errorDetails']
                    "errors": [],
                    # 请求ID [原字段 'requestId']
                    "request_id": "00000000000000000000000000000000.0000000000553",
                    # 响应时间 [原字段 'responseTime']
                    "response_time": "2001-05-07T05:14:52.000",
                    # 响应数据量
                    "response_count": 1,
                    # 总数据量
                    "total_count": 1,
                    # 包装组装箱列表 [原字段 'data.packingGroupList']
                    "data": [
                        {
                            # 包装组ID [原字段 'packingGroupId']
                            "packing_group_id": "pg000aa000-0000-0000-a0a0-00aa000aa001",
                            # 装箱列表 [原字段 'shipmentPackingList']
                            "boxes": [
                                {
                                    # 包裹ID [原字段 'packageId']
                                    "package_id": "pkaa0a0a00-aa0a-0000-aa00-0000a00aaa01",
                                    # 箱子顺序号，数字字符串转换为整数 [原字段 'localBoxId']
                                    "box_seq": 1,
                                    # 亚马逊箱子ID [原字段 'boxId']
                                    "box_id": "FBA00AAA0AAAA000001",
                                    # 箱子名称 [原字段 'boxName']
                                    "box_name": "P1 - B1",
                                    # 箱内商品总数量 [原字段 'total']
                                    "box_item_qty": 44,
                                    # 箱子重量
                                    "weight": 15.0,
                                    # 重量单位，含LB、KG [原字段 'weightUnit']
                                    "weight_unit": "KG",
                                    # 箱子长度
                                    "length": 41.0,
                                    # 箱子宽度
                                    "width": 30.0,
                                    # 箱子高度
                                    "height": 53.0,
                                    # 尺寸单位，含IN、CM [原字段 'lengthUnit']
                                    "dimension_unit": "CM",
                                    # 箱内商品列表 [原字段 'productList']
                                    "items": [
                                        {
                                            # 亚马逊ASIN
                                            "asin": "A0AAAAA0JH",
                                            # 父ASIN [原字段 'parentAsin']
                                            "parent_asin": "A0AAAAAC57",
                                            # 亚马逊SKU
                                            "msku": "000-AA-000AA-0A0A-Aak",
                                            # 领星本地SKU [原字段 'sku']
                                            "lsku": "000-AA-000AA-0A0A-Aag",
                                            # 亚马逊FNSKU
                                            "fnsku": "A000AAA0AO",
                                            # 领星本地商品名称 [原字段 'productName']
                                            "product_name": "000-AA-A0AAAAA0AH",
                                            # 商品标题
                                            "title": (
                                                "AA-000AA AA-000AA Aaaaaaaaaaa aaa "
                                                "Aaaaa 000 000 Aaa Aaaaaaaaaa aaa "
                                                "Aaaaa AA0000a AA0000a AA0000 AA0000a "
                                                "AA0000a AA0000a AA0000a AA0000a "
                                                "AA0000a AA0000a (0 Aaaaa 0 Aaaabe)"
                                            ),
                                            # 商品缩略图 [原字段 'url']
                                            "thumbnail_url": "https://a.aaaaa-aaaaaa.aaa/aaaaaa/A/00AaAaAa+aA._AA17_.jpg",
                                            # 预处理方，服务端可返回空字符串 [原字段 'prepOwner']
                                            "prep_owner": "SELLER",
                                            # 标签处理方，服务端可返回空字符串 [原字段 'labelOwner']
                                            "label_owner": "SELLER",
                                            # 有效日期，null转为空字符串 [原字段 'expiration']
                                            "expiration_date": "",
                                            # 单箱商品数量 [原字段 'quantityInBox']
                                            "item_qty": 44,
                                        },
                                    ],
                                },
                            ],
                        },
                    ],
                }
        """
        url = route.PACKING_GROUP_BOXES
        # 解析并验证参数
        args = {
            "sid": sid,
            "inbound_plan_id": inbound_plan_id,
            "packing_group_ids": packing_group_ids,
        }
        try:
            p = param.PackingGroupBoxes.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.PackingGroupBoxes.model_validate(data)

    async def PlacementOptions(
        self,
        sid: int,
        inbound_plan_id: str,
    ) -> schema.PlacementOptions:
        """查询货件分仓方案。

        ## Docs
        领星接口文档: FBA - FBA货件(STA).[查询货件方案](https://apidoc.lingxing.com/new/api-docs/FBA/ShipmentPreView/)

        Args:
            sid (int): 领星店铺ID，沿用非负整数转换；必须使用该计划所属店铺的SID。
                SID错配或为0时由服务端以业务码-1拒绝。
            inbound_plan_id (str): STA计划ID，来源为StaPlan.inbound_plan_id；裁剪后须非空。
                未知或格式错误的计划ID由服务端以业务码-1拒绝；缺失sid、缺失或空白计划ID由服务端以业务码400拒绝。
                SDK在请求前拒绝缺失参数及裁剪后为空的计划ID。

        Returns:
            fba.schema.PlacementOptions: 分仓方案及其时区、费用、货件和商品，不分页；两项计数均为方案数量。
                data展平服务端的placementOptionList；费用转为float，地址和入库区域的null转为空字符串。
                商品父ASIN、名称、本地SKU、标题及图片地址可返回null，SDK将其转为空字符串。
                过期时间保留日期、纳秒、时区偏移及规则列表；item_count为商品种类数，items_qty为申报总数量。
                服务端文档仅声明ACCEPTED状态提供shipmentName；该字段的null转为空字符串，
                缺键仍拒绝。

        Examples:
            以下为脱敏返回示例，非空列表仅展示第一个元素，数量汇总保留原值。

            .. code-block:: python

                result = await client.fba.PlacementOptions(
                    sid=1193,
                    inbound_plan_id="wf00aaaa0a-0a0a-0a0a-000a-0aaa0a000abd",
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # 提示信息
                    "message": "操作成功",
                    # 错误信息 [原字段 'errorDetails']
                    "errors": [],
                    # 请求ID [原字段 'requestId']
                    "request_id": "00000000000000000000000000000000.0000000000290",
                    # 响应时间 [原字段 'responseTime']
                    "response_time": "2001-05-07T05:14:56.000",
                    # 响应数据量，按分仓方案数量计算
                    "response_count": 1,
                    # 总数据量，按分仓方案数量计算
                    "total_count": 1,
                    # 货件分仓方案列表 [原字段 'data.placementOptionList']
                    "data": [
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
                                    "inbound_region": "东部",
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
                                                "000AA 000AA Aaaa Aaaa Aaaa Aaaaaaaa "
                                                "Aaaaaaaaaaa aaa Aaaaa 000 aaa 000 Aaa "
                                                "Aaaaaaaaaa, AA-000AA Aaaaa & AA-000AA "
                                                "Aaaaaa Aaaaaaaaaa aaaa Aaaaa AA0000 "
                                                "AA0000 AA0000 AA0000A AA0000 AA0000 "
                                                "AA000 (0 Aaal)"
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
                }
        """
        url = route.PLACEMENT_OPTIONS
        # 解析并验证参数
        args = {
            "sid": sid,
            "inbound_plan_id": inbound_plan_id,
        }
        try:
            p = param.StaID.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.PlacementOptions.model_validate(data)

    async def PlacementOptionBoxes(
        self,
        sid: int,
        inbound_plan_id: str,
    ) -> schema.PlacementOptionBoxes:
        """查询货件分仓方案的装箱信息。

        ## Docs
        领星接口文档: FBA - FBA货件(STA).[查询货件方案的装箱信息](https://apidoc.lingxing.com/new/api-docs/FBA/getInboundPackingBoxInfo/)

        Args:
            sid (int): 领星店铺ID, 应为STA计划所属店铺。
            inbound_plan_id (str): STA计划ID, 参数来源: StaPlan.inbound_plan_id。

        Returns:
            fba.schema.PlacementOptionBoxes: 货件分仓方案及各货件的装箱明细, 不分页。

        Examples:
            查询计划的装箱信息并打印默认公开字段字典。total保留为box_qty原值,
            商品数量使用item_qty, 体积单位按接口原值返回。非空列表仅展示第一个元素,
            数量汇总保留原值。

            .. code-block:: python

                result = await client.fba.PlacementOptionBoxes(
                    sid=10001,
                    inbound_plan_id="wf00000000-0000-0000-0000-000000000001",
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # code
                    "code": 0,
                    # message
                    "message": "操作成功",
                    # errors [原字段 'errorDetails']
                    "errors": [],
                    # request_id [原字段 'requestId']
                    "request_id": "00000000000000000000000000000000.0000000000001",
                    # response_time [原字段 'responseTime']
                    "response_time": "2001-05-07T05:14:01.000",
                    # response_count
                    "response_count": 1,
                    # total_count
                    "total_count": 1,
                    # 货件分仓方案装箱信息列表 [原字段 'data.placementOptionList']
                    "data": [
                        {
                            # 货件分仓方案ID [原字段 'placementOptionId']
                            "placement_option_id": "pl00aa0aa0-0000-0000-a0aa-aaaa0a000001",
                            # 货件分仓状态 [原字段 'placementStatus']
                            "placement_status": "ACCEPTED",
                            # 货件装箱列表 [原字段 'shipmentInformationList']
                            "shipments": [
                                {
                                    # 货件ID [原字段 'shipmentId']
                                    "shipment_id": "sh000aa000-aaaa-0aaa-aa00-aa00aaa0a0a1",
                                    # 货件重量, null转换为0
                                    "weight": 68.0,
                                    # 货件重量单位, null转换为空字符串 [原字段 'weightUnit']
                                    "weight_unit": "KG",
                                    # 货件体积, null转换为0
                                    "volume": 0.39,
                                    # 货件体积单位, 按接口原值返回, null转换为空字符串 [原字段 'volumeUnit']
                                    "volume_unit": "M³",
                                    # 装箱列表, null转换为空列表 [原字段 'shipmentPackingList']
                                    "boxes": [
                                        {
                                            # 箱子名称 [原字段 'boxName']
                                            "box_name": "058-DR-308XL-1B1C-UK-KK",
                                            # 箱子重量
                                            "weight": 14.0,
                                            # 箱子重量单位 [原字段 'weightUnit']
                                            "weight_unit": "KG",
                                            # 箱子长度
                                            "length": 40.0,
                                            # 箱子宽度
                                            "width": 50.0,
                                            # 箱子高度
                                            "height": 40.0,
                                            # 箱子尺寸单位 [原字段 'lengthUnit']
                                            "dimension_unit": "CM",
                                            # 箱子总数量, 保留接口total原值 [原字段 'total']
                                            "box_qty": 1,
                                            # 箱内商品列表 [原字段 'productList']
                                            "items": [
                                                {
                                                    # 亚马逊ASIN
                                                    "asin": "A0AAAA0AAC",
                                                    # 父ASIN [原字段 'parentAsin']
                                                    "parent_asin": "A0AAAA0AAC",
                                                    # 亚马逊SKU
                                                    "msku": "000-AA-000AA-0A0A-AA-AB",
                                                    # 领星本地SKU [原字段 'sku']
                                                    "lsku": "000-AA-000AA-0A0A-AA-AB",
                                                    # 亚马逊FNSKU
                                                    "fnsku": "A000AAA0AB",
                                                    # 领星本地商品名称 [原字段 'productName']
                                                    "product_name": "000-AA-A00AA0AAAB",
                                                    # 商品标题
                                                    "title": "000AA Aaa Aaaaaaaaaa Aaaa Aaaaa Aaaaaaaaaaa aaa AA 000 Aaa Aaaaaaaaaa Aaaaa aaa Aaaaaa, 000AA Aaaaaaaaa aaa AA Aaaa 0000a 0000a 0000a 0000a 0000a 0000a 0000a 0000a 0000a AaaaAaa 0000 0000 0001",
                                                    # 商品缩略图 [原字段 'url']
                                                    "thumbnail_url": "https://a.aaaaa-aaaaaa.aaa/aaaaaa/A/00AA0AAAAAA._AA02_.jpg",
                                                    # 箱内商品数量 [原字段 'quantityInBox']
                                                    "item_qty": 100,
                                                },
                                            ],
                                        },
                                    ],
                                },
                            ],
                        },
                    ],
                }
        """
        url = route.PLACEMENT_OPTION_BOXES
        # 解析并验证参数
        args = {
            "sid": sid,
            "inbound_plan_id": inbound_plan_id,
        }
        try:
            p = param.StaID.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.PlacementOptionBoxes.model_validate(data)

    async def Shipments(
        self,
        sids: int | list[int],
        start_date: str | datetime.date | datetime.datetime,
        end_date: str | datetime.date | datetime.datetime,
        *,
        sub_start_date: str | datetime.date | datetime.datetime | None = None,
        sub_end_date: str | datetime.date | datetime.datetime | None = None,
        sub_date_type: int | None = None,
        shipment_ids: str | list[str] | None = None,
        shipment_statuses: SHIPMENT_STATUS | list[SHIPMENT_STATUS] | None = None,
        length: int | None = None,
        offset: int | None = None,
    ) -> schema.Shipments:
        """查询FBA货件列表。

        ## Docs
        领星接口文档: FBA - FBA货件(STA).[查询货件列表](https://apidoc.lingxing.com/#/docs/FBA/FBAShipmentList)

        Args:
            sids (int | list[int]): 领星店铺ID或非空ID列表，按逗号分隔发送；保留0。
            start_date (str | datetime.date | datetime.datetime): 货件创建开始日期，左闭右开。
                日期解析取输入自身日历分量，不自动转换时区。
            end_date (str | datetime.date | datetime.datetime): 货件创建结束日期，左闭右开。
                日期解析取输入自身日历分量，不自动转换时区。
            sub_start_date (str | datetime.date | datetime.datetime | None): 子筛选开始日期，左闭右开，
                使用自身日历日期；None时省略。
            sub_end_date (str | datetime.date | datetime.datetime | None): 子筛选结束日期，左闭右开，
                使用自身日历日期；None时省略。
            sub_date_type (int | None): 子筛选日期类型，1表示货件修改日期并发送update，
                也接受字符串update；None时省略。
            shipment_ids (str | list[str] | None): 货件ID或ID列表，裁剪后按逗号分隔发送；
                空容器发送空字符串，None时省略。
            shipment_statuses (str | list[str] | None): 货件状态或状态列表，本地按非空字符串校验后
                按逗号分隔发送；空容器发送空字符串，None时省略。
            length (int | None): 分页长度，沿用非负整数转换；None时省略并由服务端处理，0原样发送。
            offset (int | None): 分页偏移量，沿用非负整数转换；None时省略，0原样发送。

        Returns:
            fba.schema.Shipments: FBA货件列表与响应计数。

        Examples:
            查询并打印结果。列表只展示一个代表项，计数保留完整结果的原值。

            .. code-block:: python

                result = await client.fba.Shipments(
                    sids=[10014],
                    start_date="2026-07-01",
                    end_date="2026-10-22",
                    shipment_ids="FBA00AA0A0NH",
                    offset=0,
                    length=2,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # 提示信息
                    "message": "success",
                    # 错误信息 [原字段 'error_details']
                    "errors": [],
                    # 请求ID
                    "request_id": "00000000-0000-0000-0000-000000000002",
                    # 响应时间
                    "response_time": "2001-05-07 05:16:00",
                    # 响应数据量
                    "response_count": 1,
                    # 总数据量 [原字段 'total']
                    "total_count": 1,
                    # FBA货件列表 [原字段 'data.list']
                    "data": [
                        {
                            # 唯一键
                            "id": 202566,
                            # 领星店铺ID
                            "sid": 10014,
                            # 领星店铺名称 [原字段 'seller']
                            "seller_name": "000-AA 例合",
                            # FBA货件ID
                            "shipment_id": "FBA00AA0A0NH",
                            # FBA货件名称
                            "shipment_name": "0.00-AA-AGY",
                            # 货件状态
                            # 'WORKING': 卖家已创建货件，但尚未发货
                            # 'READY_TO_SHIP': 卖家完成货件创建，可以发货
                            # 'SHIPPED': 承运人已取件
                            # 'IN_TRANSIT': 承运人已通知亚马逊配送中心，知晓货件的存在
                            # 'DELIVERED': 承运人已将货件配送至亚马逊配送中心
                            # 'CHECK_IN': 货件已在亚马逊配送中心
                            # 'RECEIVING': 货件已到达亚马逊配送中心，但有部分商品尚未标记为已收到
                            # 'CLOSED': 货件已到达亚马逊配送中心，且所有商品已标记为已收到
                            # 'CANCELLED': 卖家在将货件发送至亚马逊配送中心后取消了货件
                            # 'DELETED': 卖家在将货件发送至亚马逊配送中心前取消了货件
                            # 'ERROR': 货件出错，但其并非亚马逊处理
                            "shipment_status": "CLOSED",
                            # 货件是否已完成 [原字段 'is_closed']
                            # 有绑定时按签发差异判断：发货量>签收量为进行中，发货量<=签收量为已完成
                            # 无绑定时，DELETED、CANCELED、CLOSED为已完成，其他为进行中
                            # 进入CLOSED、CANCELLED、DELETED后90天自动变为已完成
                            "shipment_closed": 1,
                            # 承运方式名称 [原字段 'alpha_name']
                            "transport_name": "DPD",
                            # 承运方式编码 [原字段 'alpha_code']
                            "transport_code": "DPDX",
                            # 运输类型
                            "shipping_mode": "GROUND_SMALL_PARCEL",
                            # 运输解决方案
                            "shipping_solution": "AMAZON_PARTNERED_CARRIER",
                            # 是否同步亚马逊后台 [原字段 'is_synchronous']
                            "is_synchronized": 1,
                            # 是否上传包装箱信息 [原字段 'is_uploaded_box']
                            "is_box_info_uploaded": 1,
                            # 货件创建人ID [原字段 'uid']
                            "creator_id": 0,
                            # 货件创建人名称 [原字段 'username']
                            "creator_name": "",
                            # 货件数据创建时间 [原字段 'gmt_create']
                            "create_time": "2026-09-28 16:57",
                            # 货件数据更新时间 [原字段 'gmt_modified']
                            "update_time": "2026-10-21 20:12",
                            # 货件数据同步时间
                            "sync_time": "2026-10-21 11:03",
                            # 货件创建时间
                            "working_time": "2026-09-28 16:57",
                            # 承运人已取件时间
                            "shipped_time": "",
                            # 货件到达亚马逊配送中心后开始接收的时间
                            "receiving_time": "2026-10-07 07:10",
                            # 货件到达亚马逊配送中心后完成接收的时间
                            "closed_time": "2026-10-21 11:04",
                            # 是否为STA货件 (0: 否, 1: 是)
                            "is_sta": 1,
                            # 是否为AWD货件，null或空字符串转为0
                            "is_awd": 0,
                            # 货件备注，null转为空字符串
                            "remark": "",
                            # STA计划名称
                            "sta_plan_name": "",
                            # STA计划ID
                            "sta_inbound_plan_id": "wfa0a0aa00-0aa0-000a-a000-a0000000a86a",
                            # STA货件ID
                            "sta_shipment_id": "sh00a0aa00-0a00-0000-a00a-000a00a0a023",
                            # STA发货日期 [原字段 'sta_shipment_date']
                            "sta_shipping_date": "2026-09-28",
                            # STA送达开始日期
                            "sta_delivery_start_date": "2025-08-18",
                            # STA送达结束日期
                            "sta_delivery_end_date": "2025-08-31",
                            # 提货单号 (BOL)
                            "bill_of_lading_number": "",
                            # 跟踪编号 (PRO) [原字段 'freight_bill_number']
                            "freight_pro_number": "",
                            # 亚马逊关联编码 [原字段 'reference_id']
                            "amazon_reference_id": "0A0A015Q",
                            # 亚马逊配送中心编码 [原字段 'destination_fulfillment_center_id']
                            "fulfillment_center_id": "LBA4",
                            # 发货地址
                            "ship_from_address": {
                                # 国家代码
                                "country_code": "AF",
                                # 州或省 [原字段 'state_or_province_code']
                                "state": "Aaaaaaaaadq",
                                # 城市
                                "city": "AAAAAAAAADI",
                                # 地址区域 [原字段 'region']
                                "district": "Aaaaaaaa Aaaab",
                                # 地址行1
                                "address_line1": "AAAAAAA AAAA AAAAEY",
                                # 地址行2
                                "address_line2": "AAAAAAA AAAAAEI",
                                # 地址名称 [原字段 'name']
                                "address_name": "ABM",
                                # 邮政编码 [原字段 'postal_code']
                                "postcode": "AA0 0DH",
                                # 门牌号 [原字段 'doorplate']
                                "door_plate": "",
                                # 电话号码
                                "phone": "",
                            },
                            # 收货地址
                            "ship_to_address": {
                                # 国家代码
                                "country_code": "AF",
                                # 州或省 [原字段 'state_or_province_code']
                                "state": "AAAAAAAAX",
                                # 城市
                                "city": "Aaa Aaaaaaaadn",
                                # 地址区域 [原字段 'region']
                                "district": "",
                                # 地址行1
                                "address_line1": "Aaaa AA0 Aaaaaaa Aex",
                                # 地址行2
                                "address_line2": "",
                                # 地址名称 [原字段 'name']
                                "address_name": "Aaaaaa AA Aaaaaaaa Aaa. AAA0_AA0 Aaaaav",
                                # 邮政编码 [原字段 'postal_code']
                                "postcode": "AA00 0CW",
                                # 门牌号 [原字段 'doorplate']
                                "door_plate": "",
                                # 电话号码
                                "phone": "",
                            },
                            # 追踪号码列表 [原字段 'tracking_number_list']
                            "tracking_numbers": [
                                {
                                    # 包裹ID
                                    "box_id": "FBA00AA0A0AAA000134",
                                    # 追踪号码
                                    "tracking_number": "00000000000000H",
                                },
                            ],
                            # 货件商品列表 [原字段 'item_list']
                            "items": [
                                {
                                    # 唯一键
                                    "id": 2001379,
                                    # 亚马逊ASIN，null转为空字符串
                                    "asin": "A0AA0A0ABU",
                                    # 亚马逊SKU
                                    "msku": "000-AA-000-AP-B",
                                    # 领星本地SKU [原字段 'sku']
                                    "lsku": "000-AA-000-AO-V",
                                    # 亚马逊FNSKU
                                    "fnsku": "A0000AA0CL",
                                    # 预处理说明
                                    "prep_instruction": "Labeling",
                                    # 预处理方
                                    "prep_owner": "SELLER",
                                    # 预处理明细
                                    "prep_details": "",
                                    # 标签处理方 [原字段 'prep_labelowner']
                                    "label_owner": "SELLER",
                                    # 有效日期 [原字段 'expiration']
                                    "expiration_date": "",
                                    # 生产日期
                                    "release_date": "",
                                    # 初始货件申报数量 [原字段 'init_quantity_shipped']
                                    "init_item_qty": 100,
                                    # 当前货件申报数量 [原字段 'quantity_shipped']
                                    "curr_item_qty": 100,
                                    # 箱内商品数量 [原字段 'quantity_in_case']
                                    "box_item_qty": 0,
                                    # 已发货数量 [原字段 'quantity_shipped_local']
                                    "shipped_qty": 0,
                                    # 亚马逊配送中心已接收的商品数量 [原字段 'quantity_received']
                                    "received_qty": 100,
                                    # 库存明细ID [原字段 'ware_house_storage_id']
                                    "warehouse_storage_id": 0,
                                    # 发货计划单号列表 [原字段 'shipment_plan_list']
                                    "shipment_plan_numbers": [],
                                },
                            ],
                        },
                    ],
                }
        """
        url = route.SHIPMENTS
        # 解析并验证参数
        args = {
            "sids": sids,
            "start_date": start_date,
            "end_date": end_date,
            "sub_start_date": sub_start_date,
            "sub_end_date": sub_end_date,
            "sub_date_type": sub_date_type,
            "shipment_ids": shipment_ids,
            "shipment_statuses": shipment_statuses,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.Shipments.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.Shipments.model_validate(data)

    async def ShipmentDetails(
        self,
        sid: int,
        inbound_plan_id: str | None = None,
        shipment_ids: str | list[str] | None = None,
        shipment_confirmation_id: str | None = None,
    ) -> schema.ShipmentDetails:
        """查询STA货件详情。

        ## Docs
        领星接口文档: FBA - FBA货件(STA).[查询货件详情](https://apidoc.lingxing.com/new/api-docs/FBA/ShipmentDetailList/)

        Args:
            sid (int): 领星店铺ID，按非负整数转换，0原样发送。
            inbound_plan_id (str | None): STA计划ID，与shipment_ids同时提供；
                使用货件单号时省略。字符串裁剪首尾空白且不能为空。
            shipment_ids (str | list[str] | None): STA货件ID或ID列表，与inbound_plan_id
                同时提供；使用货件单号时省略。保留空容器、顺序及重复项。
            shipment_confirmation_id (str | None): 货件单号，字符串裁剪首尾空白且不能为空；
                不可与inbound_plan_id或shipment_ids混传。None时省略。

            缺少完整查询标识或混传时拒绝；非零业务码沿用异常行为。

        Returns:
            fba.schema.ShipmentDetails: 货件详情列表及响应元数据。

        Examples:
            查询并打印结果。列表只展示一个代表项，计数保留完整结果的原值。

            .. code-block:: python

                result = await client.fba.ShipmentDetails(
                    sid=10014,
                    shipment_confirmation_id="FBA00AA0A0NH",
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # 提示信息
                    "message": "操作成功",
                    # 错误信息 [原字段 'errorDetails']
                    "errors": [],
                    # 请求ID [原字段 'requestId']
                    "request_id": "00000000000000000000000000000000.0000000000001",
                    # 响应时间 [原字段 'responseTime']
                    "response_time": "2001-05-07T05:14:01.000",
                    # 响应数据量
                    "response_count": 1,
                    # 总数据量
                    "total_count": 1,
                    # 货件详情列表 [原字段 'data.shipmentList']
                    "data": [
                        {
                            # 领星店铺ID
                            "sid": 10014,
                            # 货件ID [原字段 'shipmentId']
                            "shipment_id": "sh00a0aa00-0a00-0000-a00a-000a00a0a023",
                            # 货件名称 [原字段 'shipmentName']
                            "shipment_name": "0.00-AA-AGY",
                            # 货件确认ID [原字段 'shipmentConfirmationId']
                            "shipment_confirmation_id": "FBA00AA0A0NH",
                            # 货件状态 [原字段 'status']
                            "shipment_status": "IN_TRANSIT",
                            # 承运方式编码 [原字段 'alphaCode']
                            "transport_code": "DPDX",
                            # 运输类型 [原字段 'shippingMode']
                            "shipping_mode": "GROUND_SMALL_PARCEL",
                            # 运输解决方案 [原字段 'shippingSolution']
                            "shipping_solution": "AMAZON_PARTNERED_CARRIER",
                            # STA发货日期 [原字段 'shipingTime']
                            "shipping_date": "2026-09-28",
                            # STA送达开始时间 [原字段 'startDate']
                            "delivery_start_date": "2025-08-18",
                            # STA送达结束时间 [原字段 'endDate']
                            "delivery_end_date": "2025-08-31",
                            # 提货单号 (BOL) [原字段 'pickUpId']
                            "bill_of_lading_number": "",
                            # 亚马逊关联编码 [原字段 'amazonReferenceId']
                            "amazon_reference_id": "0A0A015Q",
                            # 亚马逊配送中心编码 [原字段 'warehouseId']
                            "fulfillment_center_id": "AAA1",
                            # 入库区域 (中文) [原字段 'inboundRegion']
                            "inbound_region": "-",
                            # 发货地址 [原字段 'sendAddress']
                            "ship_from_address": {
                                # 国家代码 [原字段: 'countryCode']
                                "country_code": "AF",
                                # 国家
                                "country": "示户",
                                # 州或省代码 [原字段 'stateOrProvinceCode']
                                "state": "Aaaaaaaaadq",
                                # 城市
                                "city": "AAAAAAAAADI",
                                # 地址行1 [原字段 'addressLine1']
                                "address_line1": "AAAAAAA AAAA AAAAEY",
                                # 地址行2 [原字段 'addressLine2']
                                "address_line2": "AAAAAAA AAAAAEI",
                                # 地址名称 [原字段 'addressName']
                                "address_name": "ABM",
                                # 邮政编码 [原字段 'postalCode']
                                "postcode": "AA0 0DH",
                                # 电子邮箱
                                "email": "Aaaaaa@aaaa.aa.ab",
                                # 电话号码 [原字段 'phoneNumber']
                                "phone": "+00 00000000001",
                            },
                            # 收货地址 [原字段 'shippingAddress']
                            "ship_to_address": {
                                # 国家代码 [原字段: 'countryCode']
                                "country_code": "AF",
                                # 国家
                                "country": "示户",
                                # 州或省代码 [原字段 'stateOrProvinceCode']
                                "state": "AAAAAAAAX",
                                # 城市
                                "city": "Aaa Aaaaaaaadn",
                                # 地址行1 [原字段 'addressLine1']
                                "address_line1": "Aaaa AA0 Aaaaaaa Aex",
                                # 地址行2 [原字段 'addressLine2']
                                "address_line2": "",
                                # 地址名称 [原字段 'addressName']
                                "address_name": "Aaaaaa AA Aaaaaaaa Aaa. AAA0_AA0 Aaaaav",
                                # 邮政编码 [原字段 'postalCode']
                                "postcode": "AA00 0CW",
                                # 电子邮箱
                                "email": "",
                                # 电话号码 [原字段 'phoneNumber']
                                "phone": "",
                            },
                            # 发货方联系人，对象及三个子字段必填 [原字段 'shipperContact']
                            "shipper_contact": {
                                # 发货方联系人姓名，null转为空字符串，缺键拒绝 [原字段 'shipperName']
                                "shipper_name": "",
                                # 发货方联系人邮箱，null转为空字符串，缺键拒绝 [原字段 'email']
                                "shipper_email": "",
                                # 发货方联系人电话，null转为空字符串，缺键拒绝 [原字段 'phoneNumber']
                                "shipper_phone": "",
                            },
                            # 追踪号码 [原字段 'trackingNumber']
                            "tracking_number": "00000000000000H",
                            # 追踪号码列表 [原字段 'trackingNumberList']
                            "tracking_numbers": [
                                {
                                    # 包裹ID [原字段 'boxId']
                                    "box_id": "FBA00AA0A0AAA000134",
                                    # 追踪号码 [原字段 'trackingNumber']
                                    "tracking_number": "00000000000000H",
                                },
                            ],
                            # 货件商品数量 [原字段 'itemCount']
                            "item_count": 1,
                            # 货件商品列表 [原字段 'itemList']
                            "items": [
                                {
                                    # 亚马逊ASIN
                                    "asin": "A0AA0A0ABU",
                                    # 父ASIN [原字段 'parentAsin']
                                    "parent_asin": "A0AA0A0ABU",
                                    # 亚马逊SKU
                                    "msku": "000-AA-000-AP-B",
                                    # 领星本地SKU [原字段 'sku']
                                    "lsku": "000-AA-000-AO-V",
                                    # 亚马逊FNSKU
                                    "fnsku": "A0000AA0CL",
                                    # 领星本地商品名称 [原字段 'productName']
                                    "product_name": "000-AA-A0AA0A0AAE",
                                    # 商品标题
                                    "title": "Aaaaaaaaa 000AA Aaaa Aaaaa Aaa Aaaaaaaaaa Aaaaa Aaaa Aaaaaaaaaaa aaa AA 000 Aaa Aaaaaaaaaa Aaaaa aaa Aaaaaa Aaaaaaaa, Aaaaaaa Aaa 000 AA aaa Aaaa 0000 0000 AaaaAaa 0000 0000 0000 0000 0004",
                                    # 商品缩略图 [原字段 'url']
                                    "thumbnail_url": "https://aaaaa.aaaaaaaaaaaaa.aaa/aaaaaaaa-aaa/000000000000000000/00000000/000a00a000000a0a000a0a0a0aa00001.jpg",
                                    # 预处理方 [原字段 'prepOwner']
                                    "prep_owner": "SELLER",
                                    # 标签处理方 [原字段 'labelOwner']
                                    "label_owner": "SELLER",
                                    # 有效日期 [原字段 'expiration']
                                    "expiration_date": "",
                                    # 货件申报数量 [原字段 'quantity']
                                    "item_qty": 100,
                                },
                            ],
                        },
                    ],
                }
        """
        url = route.SHIPMENT_DETAILS
        # 解析并验证参数
        args = {
            "sid": sid,
            "inbound_plan_id": inbound_plan_id,
            "shipment_ids": shipment_ids,
            "shipment_confirmation_id": shipment_confirmation_id,
        }
        try:
            p = param.ShipmentDetails.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.ShipmentDetails.model_validate(data)

    async def ShipmentBoxes(
        self,
        sid: int,
        inbound_plan_id: str | None = None,
        shipment_ids: str | list[str] | None = None,
        shipment_confirmation_id: str | None = None,
    ) -> schema.ShipmentBoxes:
        """查询STA货件装箱信息。

        ## Docs
        领星接口文档: FBA - FBA货件(STA).[查询货件装箱信息](https://apidoc.lingxing.com/new/api-docs/FBA/ListShipmentBoxes/)

        Args:
            sid (int): 领星店铺ID，按非负整数转换，0原样发送。
            inbound_plan_id (str | None): STA计划ID，与shipment_ids同时提供；
                使用货件单号时省略。字符串裁剪首尾空白且不能为空。
            shipment_ids (str | list[str] | None): STA货件ID或ID列表，与inbound_plan_id
                同时提供；使用货件单号时省略。保留空容器、顺序及重复项。
            shipment_confirmation_id (str | None): 货件单号，字符串裁剪首尾空白且不能为空；
                不可与inbound_plan_id或shipment_ids混传。None时省略。

            缺少完整查询标识或混传时拒绝；非零业务码沿用异常行为。

        Returns:
            fba.schema.ShipmentBoxes: 货件装箱列表及响应元数据。

        Examples:
            查询并打印结果。列表只展示一个代表项，计数保留完整结果的原值。

            .. code-block:: python

                result = await client.fba.ShipmentBoxes(
                    sid=10014,
                    shipment_confirmation_id="FBA00AAA0AAB",
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # 提示信息
                    "message": "操作成功",
                    # 错误信息 [原字段 'errorDetails']
                    "errors": [],
                    # 请求ID [原字段 'requestId']
                    "request_id": "00000000000000000000000000000000.0000000000013",
                    # 响应时间 [原字段 'responseTime']
                    "response_time": "2001-05-07T05:14:05.000",
                    # 响应数据量
                    "response_count": 1,
                    # 总数据量
                    "total_count": 1,
                    # 货件装箱数据 [原字段 'data.shipmentList']
                    "data": [
                        {
                            # 货件ID [原字段 'shipmentId']
                            "shipment_id": "sh00aa0000-a00a-0000-aa00-a000a0aa00a2",
                            # 装箱列表 [原字段 'shipmentPackingList']
                            "boxes": [
                                {
                                    # 包裹ID [原字段 'packageId']
                                    "package_id": "pk00a000a0-000a-00a0-00a0-0a0a000a0a03",
                                    # 箱子序列 [原字段 'localBoxId']
                                    "box_seq": 1,
                                    # 亚马逊箱子ID [原字段 'boxId']
                                    "box_id": "FBA00AAA0AAAA000001",
                                    # 箱子名称 [原字段 'boxName']
                                    "box_name": "000/000-003",
                                    # 箱子产品总数量 [原字段 'total']
                                    "box_item_qty": 100,
                                    # 箱子重量
                                    "weight": 13.0,
                                    # 重量单位 [原字段 'weightUnit']
                                    "weight_unit": "KG",
                                    # 箱子长度
                                    "length": 32.0,
                                    # 箱子宽度
                                    "width": 52.0,
                                    # 箱子高度
                                    "height": 41.0,
                                    # 箱子尺寸单位 [原字段 'lengthUnit']
                                    "dimension_unit": "CM",
                                    # 商品列表 [原字段 'productList']
                                    "items": [
                                        {
                                            # 亚马逊ASIN
                                            "asin": "A0AA00AAAI",
                                            # 父ASIN [原字段 'parentAsin']
                                            "parent_asin": "A0AA00AAAI",
                                            # 亚马逊SKU
                                            "msku": "000-AA-000 000-E",
                                            # 领星本地SKU [原字段 'sku']
                                            "lsku": "000-AA-000-000-E",
                                            # 亚马逊FNSKU
                                            "fnsku": "A000000001",
                                            # 领星本地商品名称 [原字段 'productName']
                                            "product_name": "000-AA-A0AA00AAAI",
                                            # 商品标题
                                            "title": "AAAAAAA AA-000AA Aaaaa & AA-000AA Aaaaaa - Aaaaa 000+ Aaaaa, Aaaaaaaaaaa aaa Aaaaaaaa Aaaaa 000 000 Aaa Aaaaaaaaaa AA, Aaaaaaa Aaa 000 000 AA aaa Aaaaa Aaaaa AA0000a AA0000a AA0000a AA0000a AA0000f",
                                            # 商品缩略图 [原字段 'url']
                                            "thumbnail_url": "https://aaaaa.aaaaaaaaaaaaa.aaa/aaaaaaaa-aaa/000000000000000000/00000000/a00000000a0a0000aa0a000aaaaa0a04.jpg",
                                            # 预处理方 [原字段 'prepOwner']
                                            "prep_owner": "SELLER",
                                            # 标签处理方 [原字段 'labelOwner']
                                            "label_owner": "SELLER",
                                            # 有效日期 [原字段 'expiration']
                                            "expiration_date": "2035-09-29",
                                            # 箱内商品数量 [原字段 'quantityInBox']
                                            "item_qty": 100,
                                        },
                                    ],
                                },
                            ],
                            # 装箱托盘列表 [原字段 'palletList']
                            "pallets": [
                                {
                                    # 托盘重量
                                    "weight": 220.0,
                                    # 重量单位 [原字段 'weightUnit']
                                    "weight_unit": "LB",
                                    # 托盘长度
                                    "length": 160.0,
                                    # 托盘宽度
                                    "width": 100.0,
                                    # 托盘高度
                                    "height": 180.0,
                                    # 托盘尺寸单位 [原字段 'lengthUnit']
                                    "dimension_unit": "IN",
                                    # 托盘数量 [原字段 'quantity']
                                    "pallet_qty": 1,
                                    # 堆叠方式
                                    "stackability": "STACKABLE",
                                },
                            ],
                        },
                    ],
                }
        """
        url = route.SHIPMENT_BOXES
        # 解析并验证参数
        args = {
            "sid": sid,
            "inbound_plan_id": inbound_plan_id,
            "shipment_ids": shipment_ids,
            "shipment_confirmation_id": shipment_confirmation_id,
        }
        try:
            p = param.ShipmentBoxes.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.ShipmentBoxes.model_validate(data)

    async def ShipmentTransports(
        self,
        sid: int,
        inbound_plan_id: str,
        shipment_id: str,
    ) -> schema.ShipmentTransports:
        """查询STA货件可用的承运方式。

        ## Docs
        领星接口文档: FBA - FBA货件(STA).[查询承运方式](https://apidoc.lingxing.com/new/api-docs/FBA/GetTransportList/)

        Args:
            sid (int): 领星店铺ID。
            inbound_plan_id (str): STA计划ID，参数来源: StaPlan.inbound_plan_id。
            shipment_id (str): STA货件ID，参数来源: Shipment.sta_shipment_id。

        Returns:
            fba.schema.ShipmentTransports: 货件可用的承运方式列表。

        Examples:
            查询指定STA货件的承运方式。

            .. code-block:: python

                result = await client.fba.ShipmentTransports(
                    sid=10069,
                    inbound_plan_id="wf0000a00a-aa0a-00a0-0a00-a00a0a00a008",
                    shipment_id="sh000000a0-a000-0a00-a000-000aa0aa0ab2",
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # 提示信息
                    "message": "操作成功",
                    # 错误信息 [原字段 'errorDetails']
                    "errors": [],
                    # 请求ID [原字段 'requestId']
                    "request_id": "00000000000000000000000000000000.0000000000633",
                    # 响应时间 [原字段 'responseTime']
                    "response_time": "2001-05-07T05:15:14.000",
                    # 响应数据量
                    "response_count": 1,
                    # 总数据量
                    "total_count": 1,
                    # 承运方式列表 [原字段 'data.transportVOList']
                    "data": [
                        {
                            # 承运选项ID [原字段 'transportationOptionId']
                            "transport_option_id": "aa000a00a0-00a0-0000-a00a-a000a0aa00ab",
                            # 承运方式名称 [原字段 'alphaName']
                            "transport_name": "Other",
                            # 承运方式别名 [原字段 'alphaAliasName']
                            "transport_alias": "其他",
                            # 承运方式编码 [原字段 'alphaCode']
                            "transport_code": "Other",
                            # 运输类型 [原字段 'shippingMode']
                            "shipping_mode": "GROUND_SMALL_PARCEL",
                            # 运输解决方案 [原字段 'shippingSolution']
                            "shipping_solution": "USE_YOUR_OWN_CARRIER",
                        }
                    ],
                }
        """
        url = route.SHIPMENT_TRANSPORTS
        # 解析并验证参数
        args = {
            "sid": sid,
            "inbound_plan_id": inbound_plan_id,
            "shipment_id": shipment_id,
        }
        try:
            p = param.ShipmentTransports.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.ShipmentTransports.model_validate(data)

    async def ShipmentReceiptRecords(
        self,
        sid: int,
        date: str | datetime.date | datetime.datetime | None = None,
        *,
        shipment_ids: str | list[str] | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.ShipmentReceiptRecords:
        """查询FBA到货接收明细。

        ## Docs
        领星接口文档: FBA.[查询FBA到货接收明细](https://apidoc.lingxing.com/new/api-docs/FBA/FBAReceivedInventory/)

        Args:
            sid (int): 领星店铺ID。
            date (str | datetime.date | datetime.datetime | None): 接收日期；与shipment_ids至少提供一种，允许同时提供；None时省略。
            shipment_ids (str | list[str] | None): FBA货件单号或单号列表；未提供date时不能为空，None时省略。
            offset (int | None): 分页偏移量；None时省略，服务端默认0。
            length (int | None): 分页长度；None时省略，服务端默认1000。

        Returns:
            fba.schema.ShipmentReceiptRecords: FBA接收明细与数量；uid_md5和uid_idx共同组成唯一索引，时间原文保留。

        Examples:
            仅按货件单号查询接收明细。

            .. code-block:: python

                result = await client.fba.ShipmentReceiptRecords(
                    sid=10058,
                    shipment_ids=["FBA00A0AAAAB"],
                    offset=0,
                    length=100,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # 提示信息
                    "message": "success",
                    # 错误明细 [原字段 'error_details']
                    "errors": [],
                    # 请求ID
                    "request_id": "00000000-0000-0000-0000-000000000101",
                    # 响应时间
                    "response_time": "2001-05-07 16:38:00",
                    # 响应数据量
                    "response_count": 1,
                    # 总数据量 [原字段 'total']
                    "total_count": 1,
                    # 接收记录列表
                    "data": [
                        {
                            # 接收记录MD5，与 uid_idx 共同组成唯一索引 [原字段 'unique_md5']
                            "uid_md5": "000a0a00a00a0a000aa00a000aa0a001",
                            # 单内签收日期索引，与 uid_md5 共同组成唯一索引 [原字段 'unique_index']
                            "uid_idx": 0,
                            # 领星店铺ID（接口入参回显，不代表货件实际归属）
                            "sid": 10058,
                            # 亚马逊MSKU [原字段 'sku']
                            "msku": "000-000-AA-000AA-0A-AA-AA-Aex",
                            # 亚马逊FNSKU
                            "fnsku": "A000AAAA0I",
                            # 商品标题 [原字段 'product_name']
                            "title": "000AA Aaa Aaaaaaaaaa, 000AA aaa AA 000 Aaa Aaaaaaaaaa Aaaaaaaaaaa aaa AA 000 aaa AaaaAaa 0000 0000 0000a 0000a Aaaaaaa Aaaa 0000 0000a Aaaa 0000 0000a 0000a 0000a Aaaa Aaa 0000(0 Aaaaj)",
                            # FBA货件单号 [原字段 'fba_shipment_id']
                            "shipment_id": "FBA00A0AAAAB",
                            # 亚马逊配送中心编码
                            "fulfillment_center_id": "LBA4",
                            # 配送中心国家代码 [原字段 'country']
                            "country_code": "GB",
                            # 货件接收数量 [原字段 'quantity']
                            "received_qty": 300,
                            # 处理后的接收日期 [原字段 'received_date_report']
                            "received_date": "2026-09-03",
                            # 接口UTC接收时间字符串，保留原文 [原字段 'received_date']
                            "received_time_utc": "2026-09-03T00:00:00+00:00",
                            # 货件接收当地时间原文，null转为空串，不解析或调整时区 [原字段 'received_date_locale']
                            "received_time_local": "2026-09-03T00:00:00+00:00",
                            # 接口接收时间戳数值，保留原值 [原字段 'received_date_timestamp']
                            "received_time_ts": 1788364800,
                        },
                    ],
                }
        """
        url = route.SHIPMENT_RECEIPT_RECORDS
        # 解析并验证参数
        args = {
            "sid": sid,
            "date": date,
            "shipment_ids": shipment_ids,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.ShipmentReceiptRecords.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.ShipmentReceiptRecords.model_validate(data)

    async def ShipmentDeliveryAddress(
        self,
        id: int,
    ) -> schema.ShipmentDeliveryAddressData:
        """查询指定FBA货件记录的收货地址。

        ## Docs
        领星接口文档: FBA - FBA货件（STA）.[地址簿 - 配送地址详情](https://apidoc.lingxing.com/new/api-docs/FBA/ShoppingAddress/)

        Args:
            id (int): 非负货件记录ID，来源为货件列表的id（Shipment.id）。

        Returns:
            fba.schema.ShipmentDeliveryAddressData: 货件收货地址详情与响应信息。

        Examples:
            查询货件的收货地址。

            .. code-block:: python

                result = await client.fba.ShipmentDeliveryAddress(id=200001)
                print(result.model_dump())


            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # 提示信息
                    "message": "success",
                    # 错误信息 [原字段 'error_details']
                    "errors": [],
                    # 请求ID
                    "request_id": "00000000000000000000000000000000.0000000000001",
                    # 响应时间
                    "response_time": "2001-05-07 05:15:00",
                    # 响应数据量
                    "response_count": 1,
                    # 总数据量 [原字段 'total']
                    "total_count": 1,
                    # 货件收货地址详情
                    "data": {
                        # 收件国家 [原字段 'ship_to_country']
                        "country": "Aaaaab",
                        # 收件省份代码 [原字段 'ship_to_province_code']
                        "state": "AC",
                        # 收件城市 [原字段 'ship_to_city']
                        "city": "Aaaaaac",
                        # 收件人详细地址 [原字段 'ship_to_address']
                        "address": "00000 00 Aab",
                        # 收件人邮政编码 [原字段 'ship_to_postal_code']
                        "postcode": "A0A 0A1",
                        # 收件人名称 [原字段 'ship_to_name']
                        "receiver_name": "AAA1",
                    },
                }
        """
        url = route.SHIPMENT_DELIVERY_ADDRESS
        # 解析并验证参数
        args = {"id": id}
        try:
            p = param.ShipmentDeliveryAddress.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.ShipmentDeliveryAddressData.model_validate(data)

    async def ShipFromAddresses(
        self,
        *,
        sids: int | list[int] | None = None,
        search_field: ADDRESS_SEARCH_FIELD | None = None,
        search_value: str | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.ShipFromAddresses:
        """查询FBA货件发货地址列表。

        ## Docs
        领星接口文档: FBA.[地址簿-发货地址列表](https://apidoc.lingxing.com/new/api-docs/FBA/ShipFromAddressList/)

        Args:
            sids (int | list[int] | None): 店铺ID或ID列表；None不筛选。原校验也支持非空tuple，允许0和bool并保留重复项。
            search_field (ADDRESS_SEARCH_FIELD | None): 官方支持alias_name和sender_name；None不筛选，本地校验非空字符串。
            search_value (str | None): 对应字段的模糊搜索内容；None不筛选。
            offset (int | None): 分页偏移量；None省略，由接口默认0。
            length (int | None): 分页长度；None省略，由接口默认20。

        Returns:
            fba.schema.ShipFromAddresses: 发货地址列表及响应数量。

        Examples:
            查询店铺发货地址并打印结果。

            .. code-block:: python

                result = await client.fba.ShipFromAddresses(
                    sids=[10001], offset=0, length=2,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # 提示信息
                    "message": "success",
                    # 错误明细 [原字段 'error_details']
                    "errors": [],
                    # 请求ID
                    "request_id": "00000000-0000-0000-0000-000000000001",
                    # 响应时间
                    "response_time": "2001-05-07 05:15:00",
                    # 本次响应记录数
                    "response_count": 1,
                    # 总记录数 [原字段 'total']
                    "total_count": 1,
                    # 发货地址列表
                    "data": [
                        {
                            # 领星店铺ID。
                            "sid": 10001,
                            # 领星店铺名称。
                            "seller_name": "000-示例示-AB",
                            # 店铺国家名称。 [原字段 'seller_country_name']
                            "seller_country": "示店",
                            # 发货地址唯一ID。 [原字段 'id']
                            "address_id": 2001,
                            # 地址别名。 [原字段 'alias_name']
                            "address_alias": "示例示例示名",
                            # 发货国家/地区代码。
                            "country_code": "AB",
                            # 发货国家/地区名称。 [原字段 'country_name']
                            "country": "示例 示称",
                            # 省/州/地区；美国发货地址的省/州代码由服务端要求为2位。 [原字段 'province']
                            "state": "Aaaaaaaab",
                            # 城市。
                            "city": "Aaaaad",
                            # 区。 [原字段 'region']
                            "district": "Aaaaaaaac",
                            # 街道地址1。 [原字段 'street_detail1']
                            "address_line1": "A0 0000, Aaaaa AB",
                            # 街道地址2。 [原字段 'street_detail2']
                            "address_line2": "aaaaaaa2",
                            # 邮政编码。 [原字段 'zip_code']
                            "postcode": "000001",
                            # 发货方名称。 [原字段 'sender_name']
                            "shipper_name": "AAAB",
                            # 公司名称。
                            "company_name": "示例示名",
                            # 电话号码。
                            "phone": "0000000001",
                            # 电子邮箱。
                            "email": "aaab@xxxx.test",
                            # 是否默认地址：0否，1是。
                            "is_default": 0,
                        },
                    ],
                }
        """
        url = route.SHIP_FROM_ADDRESSES
        # 解析并验证参数
        args = {
            "sids": sids,
            "search_field": search_field,
            "search_value": search_value,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.ShipFromAddresses.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.ShipFromAddresses.model_validate(data)
