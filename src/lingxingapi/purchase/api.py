# -*- coding: utf-8 -*-
from __future__ import annotations

import datetime
from lingxingapi import errors
from lingxingapi.base.api import BaseAPI
from lingxingapi.base.param import PageOffsetAndLength
from lingxingapi.base.schema import ResponseResult
from lingxingapi.purchase import param, route, schema


# API ------------------------------------------------------------------------------------------------------------------
class PurchaseAPI(BaseAPI):
    """领星API `采购数据` 接口

    ## Notice
    请勿直接实例化此类
    """

    async def Suppliers(
        self,
        *,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.Suppliers:
        """查询供应商列表及采购结算资料。

        ## Docs
        领星接口文档: 采购.[查询供应商列表](https://apidoc.lingxing.com/new/api-docs/Purchase/Supplier/)

        Args:
            offset (int | None): 跳过的记录数，不是页码；省略时从首条开始。
            length (int | None): 每页请求的记录数；省略时由领星采用默认页长 1000。

        Returns:
            purchase.schema.Suppliers: 当前页的供应商列表、当前页条数和总条数；翻到末尾时列表为空，总条数仍保留。

        Examples:
            读取首页，每页请求两条供应商记录。

            .. code-block:: python

                result = await client.purchase.Suppliers(offset=0, length=2)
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
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 当前页条数
                    "response_count": 2,
                    # 供应商总条数
                    "total_count": 4,
                    # 当前页的供应商列表
                    "data": [
                        {
                            # 领星供应商 ID
                            "supplier_id": 9001,
                            # 供应商名称
                            "supplier_name": "示例供应商03",
                            # 供应商编码
                            "supplier_code": "ZZ90001",
                            # 统一社会信用代码
                            "credit_code": "",
                            # 供应商启用状态标记
                            "status": 1,
                            # 供应商启用状态名称 [原字段 'status_text']
                            "status_desc": "启用",
                            # 供应商删除标记（0：未删除，1：已删除） [原字段 'is_delete']
                            "is_deleted": 0,
                            # 供应商等级 [原字段 'level_text']
                            "supplier_level": "",
                            # 供应商员工规模代码 [原字段 'employees']
                            "employees_level": 0,
                            # 供应商员工规模描述 [原字段 'employees_text']
                            "employees_desc": "",
                            # 供应商联系人
                            "contact_person": "",
                            # 供应商联系电话 [原字段 'contact_number']
                            "phone": "",
                            # 供应商联系邮箱
                            "email": "",
                            # 供应商联系 QQ
                            "qq": "",
                            # 供应商传真
                            "fax": "",
                            # 供应商详细地址 [原字段 'address_full']
                            "address": "",
                            # 供应商网址 [原字段 'url']
                            "website_url": "",
                            # 供应商开户行 [原字段 'open_bank']
                            "bank": "",
                            # 供应商银行账户户名 [原字段 'account_name']
                            "bank_account_name": "",
                            # 供应商银行卡号 [原字段 'bank_card_number']
                            "bank_account_number": "",
                            # 供应商收款账户列表 [原字段 'payment_account_group']
                            "payment_accounts": [],
                            # 采购跟进人员 ID 列表 [原字段 'purchaser']
                            "purchase_staff_ids": [],
                            # 采购方主体 ID [原字段 'purchaser_id']
                            "purchasing_entity_id": 0,
                            # 采购方主体名称 [原字段 'purchaser_id_text']
                            "purchasing_entity_name": "",
                            # 采购支付方式 [原字段 'payment_method_text']
                            "payment_method": "",
                            # 预付比例，20.0 表示 20% [原字段 'prepay_percent']
                            "prepayment_pct": 0.0,
                            # 采购结算方式 [原字段 'settlement_method_text']
                            "settlement_method": "月结",
                            # 采购结算描述 [原字段 'settlement_description']
                            "settlement_desc": "",
                            # 结算账期代码 [原字段 'period_config_key']
                            "settlement_period_key": "0",
                            # 结算账期名称 [原字段 'period_config_text']
                            "settlement_period_desc": "",
                            # 仓库 ID [原字段 'wid']
                            "warehouse_id": 0,
                            # 仓库名称 [原字段 'w_name']
                            "warehouse_name": "",
                            # 采购收货仓库 ID [原字段 'receipt_wid']
                            "receipt_warehouse_id": 0,
                            # 采购收货仓库名称 [原字段 'receipt_wid_text']
                            "receipt_warehouse_name": "",
                            # 采购合同名称 [原字段 'pc_name']
                            "purchase_contract": "",
                            # 采购合同模板 ID [原字段 'template_id']
                            "purchase_contract_template_id": "0",
                            # 采购合同模板名称 [原字段 'template_name']
                            "purchase_contract_template_name": "",
                            # 供应商备注 [原字段 'remark']
                            "note": "",
                        },
                    ],
                }
        """
        url = route.SUPPLIERS
        # 解析并验证参数
        args = {"offset": offset, "length": length}
        try:
            p = PageOffsetAndLength.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.Suppliers.model_validate(data)

    async def EditSupplier(
        self,
        supplier_name: str,
        supplier_id: int | None = None,
        *,
        supplier_code: str | None = None,
        credit_code: str | None = None,
        supplier_level: int | None = None,
        employees_level: int | None = None,
        contact_person: str | None = None,
        phone: str | None = None,
        email: str | None = None,
        qq: str | None = None,
        fax: str | None = None,
        address: str | None = None,
        website_url: str | None = None,
        bank: str | None = None,
        bank_account_name: str | None = None,
        bank_account_number: str | None = None,
        payment_accounts: list[dict[str, object] | param.EditSupplierPaymentAccount] | None = None,
        purchase_staff_ids: int | list[int] | None = None,
        payment_method: int | None = None,
        prepayment_pct: str | None = None,
        settlement_method: int | None = None,
        settlement_desc: str | None = None,
        note: str | None = None,
    ) -> schema.EditSupplierResult:
        """新建供应商，或按领星供应商 ID 修改已有供应商。

        ## Docs
        领星接口文档: 采购.[添加/修改供应商](https://apidoc.lingxing.com/new/api-docs/Purchase/SupplierEdit/)

        Args:
            supplier_name (str): 供应商名称。
            supplier_id (int | None): 编辑时填写领星供应商 ID；新建时省略。
            supplier_code (str | None): 新建时可指定编码，最多 20 个字符；省略由领星生成。
            credit_code (str | None): 供应商统一社会信用代码。
            supplier_level (int | None): 供应商等级代码（1 至 5）；编辑时省略可能清空。
            employees_level (int | None): 员工规模档位（1 至 5）；编辑时省略可能清空。
            contact_person (str | None): 供应商联系人，可传空字符串。
            phone (str | None): 供应商联系电话，可传空字符串。
            email (str | None): 供应商联系邮箱。
            qq (str | None): 供应商联系 QQ。
            fax (str | None): 供应商传真。
            address (str | None): 供应商详细地址。
            website_url (str | None): 供应商网址。
            bank (str | None): 旧版开户行；维护收款账户请用 payment_accounts。
            bank_account_name (str | None): 供应商旧版收款户名。
            bank_account_number (str | None): 供应商旧版收款银行卡号。
            payment_accounts (list[dict[str, object] | EditSupplierPaymentAccount] | None): 收款账户列表；省略保留，传空列表清空。
                编辑已有账户时，回传从 Suppliers 读到的 feature_key 和 feature_version；不能依赖 is_open=0 停用账户。
            purchase_staff_ids (int | list[int] | None): 跟进人员 ID，可传一个或一组；编辑时省略保留原关联，传空列表解除关联。
            payment_method (int | None): 支付方式（1：网银转账，2：网上支付）；编辑时省略可能清空。
            prepayment_pct (str | None): 预付比例字符串，例如 "20.00" 表示 20%。
            settlement_method (int | None): 领星要求显式提供结算方式（7：现结，8：月结）。
            settlement_desc (str | None): 供应商结算说明。
            note (str | None): 供应商备注。

        Returns:
            purchase.schema.EditSupplierResult: 写入回执，包含领星供应商 ID；用 Suppliers 查回实际保存结果。

        Examples:
            从 Suppliers 取得供应商 ID，编辑现有供应商并提交一个收款账户。示例使用现结，账户号码以字符串传入以保留前导零。

            .. code-block:: python

                result = await client.purchase.EditSupplier(
                    "SDK-DEMO-SUPPLIER-A",
                    supplier_id=90001,
                    contact_person="",
                    phone="",
                    payment_accounts=[
                        {
                            "display_name": "SDK Test Account A",
                            "account_name": "SDK TEST HOLDER A",
                            "bank_name": "SDK TEST BANK",
                            "account_number": "0000000000000000011",
                            "is_default": 1,
                            "is_open": 1,
                            "note": "SDK test",
                        },
                    ],
                    settlement_method=7,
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
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 写入结果
                    "data": {
                        # 领星供应商 ID [原字段 'erp_supplier_id']
                        "supplier_id": 90001,
                    },
                }
        """
        url = route.EDIT_SUPPLIER
        # 解析并验证参数
        args = {
            "supplier_name": supplier_name,
            "supplier_id": supplier_id,
            "supplier_code": supplier_code,
            "credit_code": credit_code,
            "supplier_level": supplier_level,
            "employees_level": employees_level,
            "contact_person": contact_person,
            "phone": phone,
            "email": email,
            "qq": qq,
            "fax": fax,
            "address": address,
            "website_url": website_url,
            "bank": bank,
            "bank_account_name": bank_account_name,
            "bank_account_number": bank_account_number,
            "payment_accounts": payment_accounts,
            "purchase_staff_ids": purchase_staff_ids,
            "payment_method": payment_method,
            "prepayment_pct": prepayment_pct,
            "settlement_method": settlement_method,
            "settlement_desc": settlement_desc,
            "note": note,
        }
        try:
            p = param.EditSupplier.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.EditSupplierResult.model_validate(data)

    async def Purchasers(
        self,
        *,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.Purchasers:
        """分页查询采购方主体（公司主体）。

        ## Docs
        领星接口文档: 采购.[查询采购方列表](https://apidoc.lingxing.com/new/api-docs/Purchase/purchaserLists/)

        Args:
            offset (int | None): 从列表开头跳过的记录数，领星默认 0。
            length (int | None): 本页请求的记录数，领星默认 500。

        Returns:
            purchase.schema.Purchasers: 本页采购方主体（公司主体）及总数；翻到末尾时列表为空，总数不变。

        Examples:
            查询采购方主体的第一页，每页取一条。下方为返回结构示例。

            .. code-block:: python

                result = await client.purchase.Purchasers(offset=0, length=1)
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # 提示信息
                    "message": "success",
                    # 错误信息
                    "errors": [],
                    # 请求链路 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 本页实际记录数
                    "response_count": 4,
                    # 匹配总数
                    "total_count": 4,
                    # 采购方主体（公司主体）列表
                    "data": [
                        {
                            # 采购方主体（公司主体）ID
                            "purchasing_entity_id": 9004,
                            # 采购方主体（公司主体）名称
                            "purchasing_entity_name": "示例采购方04",
                            # 联系人
                            "contact_person": "示例联系人04",
                            # 联系电话
                            "phone": "2025550104",
                            # 联系邮箱
                            "email": "purchaser04@example.com",
                            # 地址
                            "address": "示例地址04",
                        },
                    ],
                }
        """
        url = route.PURCHASERS
        # 解析并验证参数
        args = {"offset": offset, "length": length}
        try:
            p = PageOffsetAndLength.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.Purchasers.model_validate(data)

    async def PurchasePlans(
        self,
        start_date: str | datetime.date | datetime.datetime,
        end_date: str | datetime.date | datetime.datetime,
        date_type: int,
        *,
        plan_numbers: str | list[str] | None = None,
        status: int | list[int] | None = None,
        is_bundled: int | None = None,
        has_process_plan: int | None = None,
        sids: int | list[int] | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.PurchasePlans:
        """分页查询采购计划和对应的商品明细。

        ## Docs
        领星接口文档: 采购.[查询采购计划列表](https://apidoc.lingxing.com/new/api-docs/Purchase/getPurchasePlans/)

        Args:
            start_date (str | date | datetime): 查询起点，包含边界。按更新时间查时保留时分秒。
            end_date (str | date | datetime): 查询终点，包含边界。按更新时间查整天时填到当天 23:59:59。
            date_type (int): 1 按创建时间，2 按预计到货日期，3 按更新时间。
            plan_numbers (str | list[str] | None): 采购计划单号，可传一个或多个。
            status (int | list[int] | None): 2 待采购，-2 已完成，121 待审批，122 已驳回，-3 或 124 已作废。
            is_bundled (int | None): 是否为捆绑商品，0 否，1 是。
            has_process_plan (int | None): 是否关联加工计划，0 否，1 是。
            sids (int | list[int] | None): 领星店铺 ID，可传一个或多个。
            offset (int | None): 跳过的记录数，领星默认 0。
            length (int | None): 每页请求的记录数，领星默认 500。

        Returns:
            purchase.schema.PurchasePlans: 本页采购计划明细和匹配总数。

        Examples:
            按创建日期、计划编号和待采购状态查询采购计划。下方为返回结构示例。

            .. code-block:: python

                result = await client.purchase.PurchasePlans(
                    start_date='2026-11-26',
                    end_date='2026-11-26',
                    date_type=1,
                    plan_numbers=['PP991126001'],
                    status=[2],
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # code
                    'code': 0,
                    # message
                    'message': 'success',
                    # errors
                    'errors': [],
                    # request_id
                    'request_id': '123B44C1-ECBC-251A-D3F9-E0D49B2DEC85',
                    # response_time
                    'response_time': '2001-05-07 05:14:42',
                    # 本页实际返回数量
                    'response_count': 2,
                    # 条件匹配总数
                    'total_count': 2,
                    # 本页采购计划
                    'data': [
                        {
                            # plan_id
                            'plan_id': 810002,
                            # 采购计划单号
                            'plan_number': 'PP991126002',
                            # 采购计划批次号
                            'plan_batch_number': 'PPG991126002',
                            # sid
                            'sid': 0,
                            # seller_name
                            'seller_name': '',
                            # country
                            'country': '',
                            # mskus
                            'mskus': [],
                            # lsku_id
                            'lsku_id': 800001,
                            # lsku
                            'lsku': 'SDK-DEMO-PLAN-SKU',
                            # fnsku
                            'fnsku': '',
                            # spu
                            'spu': '',
                            # spu_name
                            'spu_name': '',
                            # spu_attributes
                            'spu_attributes': [],
                            # product_name
                            'product_name': 'SDK-DEMO-PLAN-SKU',
                            # is_bundled
                            'is_bundled': 0,
                            # is_auxiliary_material
                            'is_auxiliary_material': 0,
                            # image_url
                            'image_url': '',
                            # 采购计划明细备注
                            'product_note': 'SDK-TEST-PURCHASE-PLAN-ITEM-B1',
                            # purchase_qty
                            'purchase_qty': 2,
                            # 每箱装入的商品数量 [原字段 'cg_box_pcs']
                            'box_unit_count': 0,
                            # supplier_id
                            'supplier_id': 0,
                            # supplier_name
                            'supplier_name': '',
                            # warehouse_id
                            'warehouse_id': 0,
                            # warehouse_name
                            'warehouse_name': '',
                            # purchasing_entity_id
                            'purchasing_entity_id': 830001,
                            # purchasing_entity_name
                            'purchasing_entity_name': '示例采购方01',
                            # expect_arrive_date
                            'expect_arrive_date': '2026-12-06',
                            # 采购计划批次备注
                            'purchase_note': 'SDK-TEST-PURCHASE-PLAN-B',
                            # purchase_files
                            'purchase_files': [],
                            # has_process_plan
                            'has_process_plan': 0,
                            # status
                            'status': 2,
                            # status_desc
                            'status_desc': '待采购',
                            # is_urgent
                            'is_urgent': 0,
                            # purchase_mode
                            'purchase_mode': 0,
                            # purchase_mode_desc
                            'purchase_mode_desc': '',
                            # creator_id
                            'creator_id': 820001,
                            # creator_name
                            'creator_name': '示例员工01',
                            # purchase_staff_id
                            'purchase_staff_id': 0,
                            # purchase_staff_name
                            'purchase_staff_name': '',
                            # responsible_staff_ids
                            'responsible_staff_ids': [],
                            # responsible_staff_names
                            'responsible_staff_names': {},
                            # audit_staff_ids
                            'audit_staff_ids': [],
                            # create_time
                            'create_time': '2026-11-26 20:40:48',
                            # update_time
                            'update_time': '2026-11-26 20:40:48',
                            # custom_fields
                            'custom_fields': [],
                        },
                    ],
                }
        """
        url = route.PURCHASE_PLANS
        # 解析并验证参数
        args = {
            "start_date": start_date,
            "end_date": end_date,
            "date_type": date_type,
            "plan_numbers": plan_numbers,
            "status": status,
            "is_bundled": is_bundled,
            "has_process_plan": has_process_plan,
            "sids": sids,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.PurchasePlans.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.PurchasePlans.model_validate(data)


    async def CreatePurchasePlan(
        self,
        items: list[dict[str, object] | param.CreatePurchasePlanItem],
        *,
        purchase_note: str | None = None,
        custom_fields: list[dict[str, object] | param.CreatePurchasePlanCustomField] | None = None,
    ) -> schema.CreatePurchasePlanResult:
        """创建待采购的采购计划，并返回计划批次号和单号。

        ## Docs
        领星接口文档: 采购.[创建待采购的采购计划](https://apidoc.lingxing.com/new/api-docs/Purchase/createPurchasePlan/)

        Args:
            items (list): 本批产品明细，每项填写领星本地 SKU 和计划采购数量。
            purchase_note (str | None): 采购计划备注，不是商品明细备注。
            custom_fields (list | None): 采购计划表头自定义字段。

        Returns:
            purchase.schema.CreatePurchasePlanResult: 新建计划的批次号和单号。

        Examples:
            演示如何为一条采购明细填写采购方、到货日期、备注及自动填充选项。
            输出摘自同类批量创建的回执，仅展示一个计划单号。

            .. code-block:: python

                result = await client.purchase.CreatePurchasePlan(
                    [
                        {
                            "lsku": "SDK-DEMO-PLAN-SKU",
                            "purchase_qty": 2,
                            "purchasing_entity_id": 830001,
                            "expect_arrive_date": "2026-12-06",
                            "product_note": "SDK-TEST-PURCHASE-PLAN-ITEM-B1",
                            "options": {
                                "auto_fill_fnsku": 0,
                                "auto_fill_store": 0,
                            },
                        },
                    ],
                    purchase_note="SDK-TEST-PURCHASE-PLAN-B",
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # 消息
                    "message": "success",
                    # 错误详情
                    "errors": [],
                    # 请求链路 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 计划编号
                    "data": {
                        # 采购计划批次号
                        "plan_batch_number": "PPG991126002",
                        # 采购计划单号（仅展示第一条）
                        "plan_numbers": ["PP991126002"],
                    },
                }
        """
        url = route.CREATE_PURCHASE_PLAN
        # 解析并验证参数
        args = {"items": items, "purchase_note": purchase_note, "custom_fields": custom_fields}
        try:
            p = param.CreatePurchasePlan.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.CreatePurchasePlanResult.model_validate(data)


    async def EditPurchasePlanNotes(
        self,
        purchase_note: str,
        *,
        plan_numbers: list[str] | None = None,
        plan_batch_numbers: list[str] | None = None,
    ) -> ResponseResult:
        """按计划单号修改明细备注，按批次号修改计划备注。

        ## Docs
        领星接口文档: 采购.[编辑采购计划备注（批量）](https://apidoc.lingxing.com/new/api-docs/Purchase/PlanModifyRemark/)

        Args:
            purchase_note (str): 新的备注内容，不能为空。
            plan_numbers (list | None): 采购计划单号列表，用于修改对应明细备注。
            plan_batch_numbers (list | None): 采购计划批次号列表，用于修改对应批次的计划备注。与计划单号列表至少提供一项；两者同传时分别修改。

        Returns:
            base.schema.ResponseResult: 操作回执，不返回更新后的计划。

        Examples:
            用 plan_batch_numbers 修改整个批次的计划备注。若只改某条商品明细的备注，改用 plan_numbers=["PP991126001"]，不要传批次号。

            .. code-block:: python

                result = await client.purchase.EditPurchasePlanNotes(
                    "SDK-TEST-PURCHASE-PLAN-R3",
                    plan_batch_numbers=["PPG991126002"],
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # 消息
                    "message": "操作成功",
                    # 错误详情
                    "errors": [],
                    # 请求链路 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 操作不返回计划明细
                    "data": None,
                }
        """
        url = route.EDIT_PURCHASE_PLAN_NOTES
        # 解析并验证参数
        args = {"purchase_note": purchase_note, "plan_numbers": plan_numbers, "plan_batch_numbers": plan_batch_numbers}
        try:
            p = param.EditPurchasePlanNotes.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return ResponseResult.model_validate(data)


    async def CancelPurchasePlans(
        self,
        plan_numbers: list[str],
        reason: str,
    ) -> ResponseResult:
        """作废待审批或待采购的采购计划。

        ## Docs
        领星接口文档: 采购.[作废采购计划](https://apidoc.lingxing.com/new/api-docs/Purchase/PurchasePlanCancel/)

        Args:
            plan_numbers (list): 要作废的采购计划单号列表。
            reason (str): 作废原因。

        Returns:
            base.schema.ResponseResult: 操作回执，不返回更新后的计划。

        Examples:
            使用测试计划单号发送请求。

            .. code-block:: python

                result = await client.purchase.CancelPurchasePlans(["PP991126001"], "SDK 测试完成，作废临时采购计划")
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # 消息
                    "message": "操作成功",
                    # 操作反馈
                    "errors": ["操作成功"],
                    # 请求链路 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 操作不返回计划明细
                    "data": None,
                }
        """
        url = route.CANCEL_PURCHASE_PLANS
        # 解析并验证参数
        args = {"plan_numbers": plan_numbers, "reason": reason}
        try:
            p = param.CancelPurchasePlans.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return ResponseResult.model_validate(data)
