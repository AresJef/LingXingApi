# -*- coding: utf-8 -*-c
from __future__ import annotations

import datetime
from typing import Literal
from lingxingapi import errors
from lingxingapi.base.api import BaseAPI
from lingxingapi.base import param as base_param
from lingxingapi.base import schema as base_schema
from lingxingapi.product import param, route, schema

# Type Aliases ---------------------------------------------------------------------------------------------------------
PRODUCT_CODE_TYPE = Literal["UPC", "EAN", "ISBN"]


# API ------------------------------------------------------------------------------------------------------------------
class ProductAPI(BaseAPI):
    """领星API `产品数据` 接口

    ## Notice
    请勿直接实例化此类
    """

    async def Products(
        self,
        *,
        lskus: str | list[str] | None = None,
        sku_identifiers: str | list[str] | None = None,
        update_start_time: str | int | datetime.date | datetime.datetime | None = None,
        update_end_time: str | int | datetime.date | datetime.datetime | None = None,
        create_start_time: str | int | datetime.date | datetime.datetime | None = None,
        create_end_time: str | int | datetime.date | datetime.datetime | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.Products:
        """查询领星本地产品列表。

        ## Docs
        领星接口文档: 产品.[查询本地产品列表](https://apidoc.lingxing.com/new/api-docs/Product/ProductLists/)

        Args:
            lskus (str | list[str] | None): 领星本地 SKU 或 SKU 列表；逐项去除首尾空白，保留顺序和重复，逗号字符串不拆分。省略或传空列表时不筛选。
            sku_identifiers (str | list[str] | None): 领星本地 SKU 识别码或识别码列表；保留字符串空白、顺序和重复，逗号字符串不拆分，空列表不接受。
            update_start_time (str | int | datetime.date | datetime.datetime | None): 产品更新开始时间，包含边界；整数输入为秒，日期时间沿当前解析转换；数字字符串不是等价的 Unix 秒输入，当前转换不按输入时区偏移换算。
            update_end_time (str | int | datetime.date | datetime.datetime | None): 产品更新结束时间，不包含边界；输入转换与 update_start_time 相同。
            create_start_time (str | int | datetime.date | datetime.datetime | None): 产品创建开始时间，包含边界；输入转换与 update_start_time 相同。
            create_end_time (str | int | datetime.date | datetime.datetime | None): 产品创建结束时间，不包含边界；输入转换与 update_start_time 相同。
            offset (int | None): 跳过的记录行数，不是页码；领星默认从第0行开始。
            length (int | None): 每页记录数；领星默认1000，上限1000，建议传1–1000。传0可能返回全部匹配记录，不是仅查询总数。

        Returns:
            product.schema.Products: 查询到的领星本地产品列表。

        Examples:
            按本地 SKU 和更新时间范围查询商品。下方为返回结构示例。

            .. code-block:: python

                result = await client.product.Products(
                    lskus=['LOCAL0001'],
                    update_start_time=1779439379,
                    update_end_time=1779439380,
                    length=5,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # code
                    "code": 0,
                    # message
                    "message": 'success',
                    # errors
                    "errors": [],
                    # request_id
                    "request_id": '123B44C1-ECBC-251A-D3F9-E0D49B2DEC85',
                    # response_time
                    "response_time": '2001-05-07 05:14:42',
                    # response_count
                    "response_count": 1000,
                    # total_count
                    "total_count": 5849,
                    # 本页返回的领星本地产品列表。
                    "data": [
                        {
                            # 领星本地产品 ID [原字段 'id']
                            "lsku_id": 10001,
                            # 领星本地产品 SKU [原字段 'sku']
                            "lsku": 'LOCAL0001',
                            # 本地产品另设的 SKU 识别码，与本地 SKU 分开。
                            "sku_identifier": '',
                            # 所属 SPU 的领星 ID [原字段 'ps_id']
                            "spu_id": 0,
                            # 所属 SPU 编码
                            "spu": '',
                            # SPU 属性列表 [原字段 'attribute']
                            "spu_attributes": [],
                            # 是否为组合产品。
                            "is_combo": 0,
                            # 本地产品所属分类的 ID [原字段 'cid']
                            "category_id": 0,
                            # 本地产品所属分类的名称。
                            "category_name": '',
                            # 本地产品所属品牌的 ID [原字段 'bid']
                            "brand_id": 10001,
                            # 本地产品所属品牌的名称。
                            "brand_name": '品牌名称',
                            # 本地产品图片链接 [原字段 'pic_url']
                            "image_url": 'https://example.test/image.jpg',
                            # 领星本地产品名称。
                            "product_name": '示例商品',
                            # 本地产品备注 [原字段 'product_remark']
                            "product_note": '',
                            # 产品是否启用，独立于在售、停售等业务状态 [原字段 'open_status']
                            "is_enabled": 1,
                            # 产品业务状态：0 停售，1 在售，2 开发中，3 清仓。
                            "status": 1,
                            # 接口返回的产品业务状态文字 [原字段 'status_text']
                            "status_desc": '在售',
                            # 产品开发人员的领星用户 ID [原字段 'product_developer_uid']
                            "developer_id": 0,
                            # 产品开发人员的名称 [原字段 'product_developer']
                            "developer_name": '',
                            # 产品采购人员的领星用户 ID [原字段 'cg_opt_uid']
                            "purchase_staff_id": 0,
                            # 产品采购人员的名称 [原字段 'cg_opt_username']
                            "purchase_staff_name": '',
                            # 产品资料中登记的采购成本，币种为人民币 [原字段 'cg_price']
                            "purchase_price": 103.156,
                            # 产品资料中登记的采购运输成本 [原字段 'cg_transport_costs']
                            "purchase_transport_costs": 0.0,
                            # 采购交期，单位：天 [原字段 'cg_delivery']
                            "purchase_lead_time": 0,
                            # 产品资料中登记的普通采购备注 [原字段 'purchase_remark']
                            "purchase_note": '',
                            # 产品在 1688 采购下单时给卖家的留言 [原字段 'purchase_1688_remark']
                            "purchase_1688_note": '',
                            # 该产品的供应商报价列表 [原字段 'supplier_quote']
                            "supplier_quotes": [],
                            # 本地产品的关联辅料列表 [原字段 'aux_relation_list']
                            "auxiliary_materials": [
                                {
                                    # 关联辅料的本地 SKU。
                                    "aux_sku": 'AUX-001',
                                    # 关联辅料的名称。
                                    "aux_name": '示例辅料',
                                    # 配比中的辅料数量 [原字段 'aux_qty']
                                    "aux_ratio_qty": 1,
                                    # 配比中的产品数量 [原字段 'sku_qty']
                                    "sku_ratio_qty": 1,
                                },
                            ],
                            # 本地产品的质检标准 [原字段 'new_qc_standard']
                            "qc_standard": {
                                # 质检方式代码：1 抽检，2 全检，3 免检。
                                "qc_method": 1,
                                # 质检方式说明 [原字段 'qc_method_text']
                                "qc_method_desc": '抽检',
                                # 系统质检模板 ID [原字段 'pqt_id']
                                "system_template_id": 0,
                                # 该商品引用的可复用质检模板 [原字段 'system_qc_template']
                                "system_template": {
                                    # 质检模板 ID [原字段 'pqt_id']
                                    "template_id": 0,
                                    # 质检模板名称 [原字段 'name']
                                    "template_name": '',
                                    # 质检图片列表 [原字段 'qc_image']
                                    "images": [],
                                    # 质检附件列表 [原字段 'qc_attachment']
                                    "attachments": [],
                                    # 模板中的质检项列表；空占位项不代表已配置质检内容 [原字段 'template_item']
                                    "items": [
                                        {
                                            # 质检项 ID [原字段 'pqti_id']
                                            "item_id": 0,
                                            # 质检项名称 [原字段 'qc_item']
                                            "item_name": '',
                                            # 质检项的排序值；0 也可能表示领星未提供有效排序。
                                            "sort": 0,
                                            # 该质检项的检查要求列表 [原字段 'qc_content']
                                            "content": [],
                                            # 质检项创建时间；时区未说明。
                                            "create_time": '',
                                        },
                                    ],
                                },
                                # 为该商品单独维护的补充质检要求 [原字段 'custom_qc_template']
                                "custom_template": {
                                    # 质检模板 ID [原字段 'pqt_id']
                                    "template_id": 0,
                                    # 质检模板名称 [原字段 'name']
                                    "template_name": '',
                                    # 质检图片列表 [原字段 'qc_image']
                                    "images": [],
                                    # 质检附件列表 [原字段 'qc_attachment']
                                    "attachments": [],
                                    # 模板中的质检项列表；空占位项不代表已配置质检内容 [原字段 'template_item']
                                    "items": [
                                        {
                                            # 质检项 ID [原字段 'pqti_id']
                                            "item_id": 0,
                                            # 质检项名称 [原字段 'qc_item']
                                            "item_name": '',
                                            # 质检项的排序值；0 也可能表示领星未提供有效排序。
                                            "sort": 0,
                                            # 该质检项的检查要求列表 [原字段 'qc_content']
                                            "content": [],
                                            # 质检项创建时间；时区未说明。
                                            "create_time": '',
                                        },
                                    ],
                                },
                            },
                            # 关联的产品标签列表 [原字段 'global_tags']
                            "tags": [
                                {
                                    # 产品标签 ID
                                    "tag_id": 10001,
                                    # 产品标签名称
                                    "tag_name": '示例',
                                    # 产品标签颜色
                                    "tag_color": '#00B51E',
                                },
                            ],
                            # 产品资料中的自定义字段及值。
                            "custom_fields": [],
                            # 产品创建时间的 Unix 时间戳，单位秒 [原字段 'create_time']
                            "create_time_ts": 1721317409,
                            # 产品最后更新时间的 Unix 时间戳，单位秒 [原字段 'update_time']
                            "update_time_ts": 1787798859,
                        },
                    ],
                }
        """
        url = route.PRODUCTS
        # 解析并验证参数
        args = {
            "lskus": lskus,
            "sku_identifiers": sku_identifiers,
            "update_start_time": update_start_time,
            "update_end_time": update_end_time,
            "create_start_time": create_start_time,
            "create_end_time": create_end_time,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.Products.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.Products.model_validate(data)

    async def ProductDetails(
        self,
        *,
        lsku_ids: int | list[int] | None = None,
        lskus: str | list[str] | None = None,
        sku_identifiers: str | list[str] | None = None,
    ) -> schema.ProductDetails:
        """批量查询领星本地产品详情。

        ## Docs
        领星接口文档: 产品.[批量查询本地产品详情](https://apidoc.lingxing.com/new/api-docs/Product/batchGetProductInfo/)

        请至少提供一种有效查询条件。可同时使用多种条件，接口返回匹配任一条件的产品；同一产品被多种条件命中时只返回一条。

        Args:
            lsku_ids (int | list[int] | None): 领星本地产品 ID 或整数 ID 列表；最多 100 项。
            lskus (str | list[str] | None): 领星本地 SKU 或 SKU 列表；最多 100 项。单独传空列表不构成有效查询条件。
            sku_identifiers (str | list[str] | None): 领星本地 SKU 识别码或识别码列表；最多 100 项。空字符串可匹配识别码为空的产品，不等于省略。

        Returns:
            product.schema.ProductDetails: 查询到的领星本地产品详情列表。

        Examples:
            按本地 SKU 查询并打印响应。

            .. code-block:: python

                result = await client.product.ProductDetails(lskus='LOCAL0070')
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
                    # response_count
                    'response_count': 1,
                    # total_count
                    'total_count': 1,
                    # 本次查询返回的本地产品详情列表。
                    'data': [
                        {
                            # 领星本地产品 ID [原字段 'id']
                            'lsku_id': 10117,
                            # 领星本地产品 SKU [原字段 'sku']
                            'lsku': 'LOCAL0070',
                            # 本地产品另设的 SKU 识别码，与本地 SKU 分开。
                            'sku_identifier': 'IDENT0001',
                            # 是否为组合产品：0 否，1 是。
                            'is_combo': 0,
                            # 组成该组合产品的单品列表 [原字段 'combo_product_list']
                            'combo_items': [],
                            # 本地产品所属分类的 ID [原字段 'cid']
                            'category_id': 0,
                            # 本地产品所属分类的名称。
                            'category_name': '',
                            # 本地产品所属品牌的 ID [原字段 'bid']
                            'brand_id': 10001,
                            # 本地产品所属品牌的名称。
                            'brand_name': '品牌名称0003',
                            # 本地产品图片链接 [原字段 'pic_url']
                            'image_url': '',
                            # 本地产品的图片列表 [原字段 'picture_list']
                            'product_images': [],
                            # 领星本地产品名称。
                            'product_name': '示例商品0048',
                            # 商品资料中维护的产品备注 [原字段 'product_remark']
                            'product_note': '',
                            # 产品业务状态。领星接口文档列出：0 停售、1 在售、2 开发中、3 清仓。
                            'status': 1,
                            # 本地产品的型号 [原字段 'model']
                            'product_model': '示例型号0031',
                            # 本地产品的计量单位，如个、套或台 [原字段 'unit']
                            'product_unit': '',
                            # 本地产品的描述 [原字段 'description']
                            'product_description': '',
                            # 产品特殊属性代码列表；1 含电，2 纯电，3 液体，4 粉末，5 膏体，6 带磁 [原字段 'special_attr']
                            'product_special_attrs': [],
                            # 采购资料中登记的产品材质 [原字段 'cg_product_material']
                            'product_material': '',
                            # 商品毛重，单位：g [原字段 'cg_product_gross_weight']
                            'product_gross_weight': 120.0,
                            # 商品净重，单位：g [原字段 'cg_product_net_weight']
                            'product_net_weight': 0.0,
                            # 商品本体长度，单位：cm [原字段 'cg_product_length']
                            'product_length': 0.0,
                            # 商品本体宽度，单位：cm [原字段 'cg_product_width']
                            'product_width': 0.0,
                            # 商品本体高度，单位：cm [原字段 'cg_product_height']
                            'product_height': 0.0,
                            # 包装长度，单位：cm [原字段 'cg_package_length']
                            'package_length': 7.0,
                            # 包装宽度，单位：cm [原字段 'cg_package_width']
                            'package_width': 6.0,
                            # 包装高度，单位：cm [原字段 'cg_package_height']
                            'package_height': 5.0,
                            # 外箱实重，单位：kg [原字段 'cg_box_weight']
                            'box_weight': 0.0,
                            # 外箱长度，单位：cm [原字段 'cg_box_length']
                            'box_length': 0.0,
                            # 外箱宽度，单位：cm [原字段 'cg_box_width']
                            'box_width': 0.0,
                            # 外箱高度，单位：cm [原字段 'cg_box_height']
                            'box_height': 0.0,
                            # 每箱装入的商品数量 [原字段 'cg_box_pcs']
                            'box_unit_count': 0,
                            # 产品开发人员的领星用户 ID [原字段 'product_developer_uid']
                            'developer_id': 0,
                            # 产品开发人员的名称 [原字段 'product_developer']
                            'developer_name': '',
                            # 产品负责人列表 [原字段 'permission_user_info']
                            'operators': [
                                {
                                    # 产品负责人的领星用户 ID [原字段 'permission_uid']
                                    'user_id': 10005,
                                    # 产品负责人的名称 [原字段 'permission_user_name']
                                    'user_name': '示例负责人0004',
                                },
                            ],
                            # 产品采购人员的名称 [原字段 'cg_opt_username']
                            'purchase_staff_name': '',
                            # 商品资料中登记的采购成本，币种为人民币 [原字段 'cg_price']
                            'purchase_price': 0.0,
                            # 采购交期，单位：天 [原字段 'cg_delivery']
                            'purchase_lead_time': 0,
                            # 商品资料中维护的采购备注 [原字段 'purchase_remark']
                            'purchase_note': '',
                            # 商品资料中维护的 1688 下单留言 [原字段 'purchase_1688_remark']
                            'purchase_1688_note': '',
                            # 该产品的供应商报价列表 [原字段 'supplier_quote']
                            'supplier_quotes': [],
                            # 本地产品的关联辅料列表 [原字段 'aux_relation_list']
                            'auxiliary_materials': [
                                {
                                    # 关联辅料的本地 SKU。
                                    'aux_sku': 'AUX-0017',
                                    # 关联辅料的名称。
                                    'aux_name': '示例辅料0017',
                                    # 配比中的辅料数量 [原字段 'aux_qty']
                                    'aux_ratio_qty': 1,
                                    # 配比中的产品数量 [原字段 'sku_qty']
                                    'sku_ratio_qty': 1,
                                },
                            ],
                            # 中文报关申报品名 [原字段 'bg_customs_export_name']
                            'declaration_name_cn': '',
                            # 英文报关申报品名 [原字段 'bg_customs_import_name']
                            'declaration_name_en': '',
                            # 产品资料中的出口报关 HS 编码 [原字段 'bg_export_hs_code']
                            'customs_export_hs_code': '',
                            # 产品资料中的进口报关 HS 编码 [原字段 'bg_import_hs_code']
                            'customs_import_hs_code': '',
                            # 进口报关申报单价 [原字段 'bg_customs_import_price']
                            'customs_import_price': 0.0,
                            # 进口报关申报单价的币种代码 [原字段 'currency']
                            'customs_import_currency_code': 'USD',
                            # 该产品的报关申报资料 [原字段 'declaration']
                            'customs_declaration': {
                                # 中文报关申报品名 [原字段 'customs_export_name']
                                'name_cn': '',
                                # 英文报关申报品名 [原字段 'customs_import_name']
                                'name_en': '',
                                # 报关申报使用的 HS 编码 [原字段 'customs_declaration_hs_code']
                                'hs_code': '',
                                # 报关申报使用的计量单位 [原字段 'customs_declaration_unit']
                                'declared_unit': '',
                                # 报关申报单价 [原字段 'customs_import_price']
                                'declared_unit_price': 0.0,
                                # 报关申报单价的币种代码 [原字段 'customs_import_price_currency']
                                'currency_code': 'USD',
                                # 报关申报单价的币种符号 [原字段 'customs_import_price_currency_icon']
                                'currency_symbol': '',
                                # 法定第一计量单位 [原字段 'customs_declaration_first_unit']
                                'first_legal_unit': '',
                                # 法定第一计量单位的转换率 [原字段 'customs_declaration_first_unit_rate']
                                'first_legal_unit_rate': 0.0,
                                # 法定第二计量单位 [原字段 'customs_declaration_second_unit']
                                'second_legal_unit': '',
                                # 法定第二计量单位的转换率 [原字段 'customs_declaration_second_unit_rate']
                                'second_legal_unit_rate': 0.0,
                                # 报关申报使用的商品规格型号 [原字段 'customs_declaration_spec']
                                'specification': '',
                                # 报关申报使用的原产国或地区 [原字段 'customs_declaration_origin_produce']
                                'country_of_origin': '',
                                # 报关申报使用的境内货源地 [原字段 'customs_declaration_inlands_source']
                                'source_from_inland': '',
                                # 报关申报的征免方式 [原字段 'customs_declaration_exempt']
                                'exemption': '',
                                # 其他报关申报要素 [原字段 'other_declare_element']
                                'other_declared_elements': '',
                                # 报关附加检疫码 [原字段 'customs_declaration_extra_quarantine_code']
                                'extra_quarantine_code': '',
                                # 报关单上的境内生产或销售单位名称 [原字段 'production_and_sales_enterprise_name']
                                'production_or_sales_entity_name': '',
                                # 报关单上的境内生产或销售单位代码 [原字段 'production_and_sales_enterprise_code']
                                'production_or_sales_entity_code': '',
                                # CPSC 证书申报的认证方标识 [原字段 'cps_certifier_id']
                                'cpsc_certifier_id': '',
                                # CPSC 证书申报的商品标识 [原字段 'cps_product_id']
                                'cpsc_product_id': '',
                                # CPSC 合规证书的版本标识 [原字段 'cps_version_id']
                                'cpsc_version_id': '',
                                # CPSC 证书申报方式 [原字段 'cps_declare_method']
                                'cpsc_filing_method': '',
                            },
                            # 该产品的默认清关申报资料 [原字段 'clearance']
                            'customs_clearance': {
                                # 清关申报使用的中文产品材质 [原字段 'customs_clearance_material']
                                'material_cn': '',
                                # 清关申报使用的英文产品材质 [原字段 'customs_clearance_en_material']
                                'material_en': '',
                                # 清关申报使用的中文产品用途 [原字段 'customs_clearance_usage']
                                'usage_cn': '',
                                # 清关申报使用的英文产品用途 [原字段 'customs_clearance_en_usage']
                                'usage_en': '',
                                # 清关资料中的内部编码 [原字段 'customs_clearance_internal_code']
                                'internal_code': '',
                                # 出口享惠状态：0 表示未设置或接口返回空值，1 不享惠，2 享惠，3 不确定 [原字段 'customs_clearance_preferential']
                                'export_preference_status': 0,
                                # 领星返回的出口享惠状态说明 [原字段 'customs_clearance_preferential_text']
                                'export_preference_status_desc': '',
                                # 清关申报的品牌类型：0 表示未设置或接口返回空值，1 无品牌，2 境内自主品牌，3 境内收购品牌，4 境外贴牌品牌，5 其他境外品牌 [原字段 'customs_clearance_brand_type']
                                'brand_type': 0,
                                # 领星返回的清关品牌类型说明 [原字段 'customs_clearance_brand_type_text']
                                'brand_type_desc': '',
                                # 清关申报使用的产品型号 [原字段 'customs_clearance_product_pattern']
                                'model': '',
                                # 清关申报使用的产品图片链接 [原字段 'customs_clearance_pic_url']
                                'image_url': '',
                                # 清关资料中的配货备注 [原字段 'allocation_remark']
                                'allocation_note': '',
                                # 织造方式：0 表示未设置或接口返回空值，1 针织，2 梭织 [原字段 'weaving_mode']
                                'weaving_method': 0,
                                # 领星返回的织造方式说明 [原字段 'weaving_mode_text']
                                'weaving_method_desc': '',
                                # 默认清关单价 [原字段 'customs_clearance_price']
                                'unit_price': 0.0,
                                # 默认清关单价的币种代码 [原字段 'customs_clearance_price_currency']
                                'currency_code': 'CNY',
                                # 默认清关单价的币种符号 [原字段 'customs_clearance_price_currency_icon']
                                'currency_symbol': '',
                                # 默认清关税率 [原字段 'customs_clearance_tax_rate']
                                'tax_rate': 0.0,
                                # 默认清关使用的 HS 编码 [原字段 'customs_clearance_hs_code']
                                'hs_code': '',
                                # 默认清关备注 [原字段 'customs_clearance_remark']
                                'note': '',
                            },
                            # 按国家或地区代码索引的物流配置；已知响应含 43 个地区，本例仅展示 US。
                            'logistics_by_country': {
                                # 美国物流与清关配置
                                'US': {
                                    # 该国家或地区配置的默认头程成本（含税） [原字段 'XX_cg_transport_costs']
                                    'purchase_transport_costs': 0.0,
                                    # 默认头程成本的币种代码 [原字段 'XX_currency']
                                    'purchase_transport_currency_code': 'CNY',
                                    # 该国家或地区的清关价格 [原字段 'XX_clearance_price']
                                    'clearance_price': 0.0,
                                    # 清关价格的币种代码 [原字段 'XX_clearance_price_currency']
                                    'clearance_currency_code': 'CNY',
                                    # 进口国或地区使用的 HS 编码 [原字段 'XX_bg_import_hs_code']
                                    'customs_import_hs_code': '',
                                    # 该国家或地区的进口报关税率，保留领星返回的数值口径 [原字段 'XX_bg_tax_rate']
                                    'customs_import_tax_rate': 0.0,
                                },
                                # ...,
                            },
                            # 本地产品的质检标准 [原字段 'new_qc_standard']
                            'qc_standard': {
                                # 质检方式代码：1 抽检，2 全检，3 免检。
                                'qc_method': 1,
                                # 质检方式说明 [原字段 'qc_method_text']
                                'qc_method_desc': '抽检',
                                # 该商品引用的系统质检模板 ID [原字段 'pqt_id']
                                'system_template_id': 0,
                                # 该商品引用的可复用质检模板 [原字段 'system_qc_template']
                                'system_template': {
                                    # 质检模板 ID [原字段 'pqt_id']
                                    'template_id': 0,
                                    # 质检模板名称 [原字段 'name']
                                    'template_name': '',
                                    # 质检图片列表 [原字段 'qc_image']
                                    'images': [],
                                    # 质检附件列表 [原字段 'qc_attachment']
                                    'attachments': [],
                                    # 模板中的质检项列表；空占位项不代表已配置质检内容 [原字段 'template_item']
                                    'items': [
                                        {
                                            # 质检项 ID [原字段 'pqti_id']
                                            'item_id': 0,
                                            # 质检项名称 [原字段 'qc_item']
                                            'item_name': '',
                                            # 质检项的排序值；0 也可能表示领星未提供有效排序。
                                            'sort': 0,
                                            # 该质检项的检查要求列表 [原字段 'qc_content']
                                            'content': [],
                                            # 质检项创建时间；时区未说明。
                                            'create_time': '',
                                        },
                                    ],
                                },
                                # 为该商品单独维护的补充质检要求 [原字段 'custom_qc_template']
                                'custom_template': {
                                    # 质检模板 ID [原字段 'pqt_id']
                                    'template_id': 0,
                                    # 质检模板名称 [原字段 'name']
                                    'template_name': '',
                                    # 质检图片列表 [原字段 'qc_image']
                                    'images': [],
                                    # 质检附件列表 [原字段 'qc_attachment']
                                    'attachments': [],
                                    # 模板中的质检项列表；空占位项不代表已配置质检内容 [原字段 'template_item']
                                    'items': [
                                        {
                                            # 质检项 ID [原字段 'pqti_id']
                                            'item_id': 0,
                                            # 质检项名称 [原字段 'qc_item']
                                            'item_name': '',
                                            # 质检项的排序值；0 也可能表示领星未提供有效排序。
                                            'sort': 0,
                                            # 该质检项的检查要求列表 [原字段 'qc_content']
                                            'content': [],
                                            # 质检项创建时间；时区未说明。
                                            'create_time': '',
                                        },
                                    ],
                                },
                            },
                            # 商品附件 ID 列表 [原字段 'attachment_id']
                            'attachment_ids': [],
                            # 关联的产品标签列表 [原字段 'global_tags']
                            'tags': [],
                            # 产品资料中的自定义字段及值。
                            'custom_fields': [],
                        },
                    ],
                }
        """
        url = route.PRODUCT_DETAILS
        # 解析并验证参数
        args = {
            "lsku_ids": lsku_ids,
            "lskus": lskus,
            "sku_identifiers": sku_identifiers,
        }
        try:
            p = param.ProductDetails.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.ProductDetails.model_validate(data)

    async def EnableProducts(self, *lsku_ids: int) -> base_schema.ResponseResult:
        """启用一个或多个领星本地产品；这里操作的是启用状态，不是销售状态。

        ## Docs
        领星接口文档: 产品.[产品启用、禁用](https://apidoc.lingxing.com/new/api-docs/Product/productOperateBatch/)

        Args:
            *lsku_ids (int): 一个或多个领星本地产品 ID，来自 Product.lsku_id，不是 SKU 字符串。

        Returns:
            base.schema.ResponseResult: 批量操作结果，不逐项返回产品状态。请通过 Products.is_enabled 核对；
            领星成功响应可以返回 total=0，不能用它作本次实际变更数。

        Examples:
            启用一个本地产品并打印结果。

            .. code-block:: python

                result = await client.product.EnableProducts(870001)
                print(result.model_dump())

            .. code-block:: python

                {
                    # 业务码
                    "code": 0,
                    # 提示消息
                    "message": "success",
                    # 错误信息
                    "errors": [],
                    # 请求链路 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 无逐项响应数据
                    "data": None,
                }
        """
        url = route.ENABLE_DISABLE_PRODUCTS
        # 解析并验证参数
        args = {
            "status": "Enable",
            "lsku_ids": list(lsku_ids),
        }
        try:
            p = param.EnableDisableProducts.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return base_schema.ResponseResult.model_validate(data)

    async def DisableProducts(self, *lsku_ids: int) -> base_schema.ResponseResult:
        """禁用一个或多个领星本地产品；这里操作的是启用状态，不是销售状态。

        ## Docs
        领星接口文档: 产品.[产品启用、禁用](https://apidoc.lingxing.com/new/api-docs/Product/productOperateBatch/)

        Args:
            *lsku_ids (int): 一个或多个领星本地产品 ID，来自 Product.lsku_id，不是 SKU 字符串。

        Returns:
            base.schema.ResponseResult: 批量操作结果，不逐项返回产品状态。请通过 Products.is_enabled 核对；
            领星成功响应可以返回 total=0，不能用它作本次实际变更数。

        Examples:
            禁用一个本地产品并打印结果。

            .. code-block:: python

                result = await client.product.DisableProducts(870001)
                print(result.model_dump())

            .. code-block:: python

                {
                    # 业务码
                    "code": 0,
                    # 提示消息
                    "message": "success",
                    # 错误信息
                    "errors": [],
                    # 请求链路 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 无逐项响应数据
                    "data": None,
                }
        """
        url = route.ENABLE_DISABLE_PRODUCTS
        # 解析并验证参数
        args = {
            "status": "Disable",
            "lsku_ids": list(lsku_ids),
        }
        try:
            p = param.EnableDisableProducts.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err
        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return base_schema.ResponseResult.model_validate(data)

    async def EditProduct(
        self,
        lsku: str,
        product_name: str,
        *,
        sku_identifier: str | None = None,
        spu: str | None = None,
        spu_attributes: list[dict[str, object]] | None = None,
        combo_items: dict | list[dict] | None = None,
        calculate_combo_purchase_price: int | None = None,
        unit_processing_fee: int | None = None,
        category_id: int | None = None,
        category_name: str | None = None,
        brand_id: int | None = None,
        brand_name: str | None = None,
        product_images: dict | list[dict] | None = None,
        is_enabled: int | None = None,
        status: int | None = None,
        product_model: str | None = None,
        product_unit: str | None = None,
        product_description: str | None = None,
        product_special_attrs: int | list[int] | None = None,
        product_material: str | None = None,
        product_gross_weight: int | float | None = None,
        product_net_weight: int | float | None = None,
        product_length: int | float | None = None,
        product_width: int | float | None = None,
        product_height: int | float | None = None,
        package_length: int | float | None = None,
        package_width: int | float | None = None,
        package_height: int | float | None = None,
        box_weight: int | float | None = None,
        box_length: int | float | None = None,
        box_width: int | float | None = None,
        box_height: int | float | None = None,
        box_unit_count: int | None = None,
        additional_box_specs: list[dict] | None = None,
        creator_id: int | None = None,
        developer_id: int | None = None,
        developer_name: str | None = None,
        operator_ids: int | list[int] | None = None,
        operator_edit_mode: int | None = None,
        purchase_staff_id: int | None = None,
        purchase_staff_name: str | None = None,
        purchase_price: int | float | None = None,
        purchase_lead_time: int | None = None,
        purchase_note: str | None = None,
        supplier_quotes: dict | list[dict] | None = None,
        auxiliary_materials: list[dict] | None = None,
        declaration_name_cn: str | None = None,
        declaration_name_en: str | None = None,
        customs_export_hs_code: str | None = None,
        customs_import_price: int | float | None = None,
        customs_import_currency_code: str | None = None,
        customs_declaration: dict | None = None,
        customs_clearance: dict | None = None,
        logistics_by_country: dict[str, dict] | None = None,
        qc_standard: dict | None = None,
        custom_fields: list[dict] | None = None,
    ) -> schema.EditProductResult:
        """添加或编辑领星本地产品。

        ## Docs
        领星接口文档: 产品.[添加/编辑本地产品](https://apidoc.lingxing.com/new/api-docs/Product/SetProduct/)

        Args:
            SDK 不发送为 None 的字段；省略不等同于发送空字符串、空列表、空对象或零。

            lsku (str): 领星本地产品 SKU；已有 SKU 用于定位编辑对象。
            product_name (str): 领星本地产品名称。
            sku_identifier (str | None): 领星本地 SKU 识别码；编辑时省略则保留，传空字符串可清空。
            spu (str | None): 关联的 SPU 编码。绑定时提供非空编码及属性列表；解除关联时同时提供 spu="" 和 spu_attributes=[]。
                不接受仅含空白的编码。
            spu_attributes (list[dict[str, object]] | None): SPU 属性值列表，每项提供 attr_id 和 attr_value_id，属性值须存在于指定的 SPU 下。
                两个关联参数可分别提交，是否生效由领星判定。
            combo_items (dict | list[dict] | None): 组合商品的子项对象或对象列表；每项提供 lsku（子商品本地 SKU）和 product_qty（数量）。编辑时传 [] 解除现有子项关系。
            calculate_combo_purchase_price (int | None): 0 不按子商品计算，1 按各子商品采购价 × 数量加总计算本次组合产品采购价。
            unit_processing_fee (int | None): 普通组合产品的单位加工费（人民币），可显式提交 0。写入响应和 ProductDetails 不返回该字段。
            category_id (int | None): 本地产品分类 ID；与分类名称同时提供时优先用有效 ID。
            category_name (str | None): 本地产品分类名称。
            brand_id (int | None): 本地品牌 ID；与品牌名称同时提供时优先用有效 ID。
            brand_name (str | None): 本地品牌名称。
            product_images (dict | list[dict] | None): 图片对象或对象列表。每项提供 image_url（图片链接）和 is_primary（0 非主图、1 主图）。编辑时省略则保留，传 [] 清空图片。
            is_enabled (int | None): 启用状态（0 停用、1 启用）。
            status (int | None): 销售状态（0 停售、1 在售、2 开发中、3 清仓）；与 is_enabled 独立。
            product_model (str | None): 产品型号；编辑时传空字符串可清除。
            product_unit (str | None): 产品单位，例如套、个、台；编辑时传空字符串可清除。
            product_description (str | None): 产品描述；编辑时传空字符串可清除。
            product_special_attrs (int | list[int] | None): 产品特殊属性 ID 或 ID 列表。领星列出含电、纯电、液体、粉末、膏体和带磁六种属性；编辑时传 [] 清除特殊属性。
            product_material (str | None): 产品材质。
            product_gross_weight (int | float | None): 产品毛重（g）。
            product_net_weight (int | float | None): 产品净重（g）。
            product_length (int | float | None): 产品长度（cm）。
            product_width (int | float | None): 产品宽度（cm）。
            product_height (int | float | None): 产品高度（cm）。
            package_length (int | float | None): 包装长度（cm）。
            package_width (int | float | None): 包装宽度（cm）。
            package_height (int | float | None): 包装高度（cm）。
            box_weight (int | float | None): 外箱重量（kg）。
            box_length (int | float | None): 外箱长度（cm）。
            box_width (int | float | None): 外箱宽度（cm）。
            box_height (int | float | None): 外箱高度（cm）。
            box_unit_count (int | None): 每个外箱内的产品件数。
            additional_box_specs (list[dict] | None): 默认箱规以外的箱规列表。每项提供 spec_name，可提供 product_gross_weight、package_length、package_width、
                package_height、box_weight、box_length、box_width、box_height 和 box_unit_count。
                空列表不保证移除已有箱规。
            creator_id (int | None): 领星 ERP 创建人账号 ID，可用于编辑已有产品的创建人。
            developer_id (int | None): 领星 ERP 开发者账号 ID；与开发者姓名同时提供时优先用有效 ID。
            developer_name (str | None): 领星 ERP 开发者姓名。
            operator_ids (int | list[int] | None): 领星 ERP 负责人账号 ID 或 ID 列表。
            operator_edit_mode (int | None): 编辑时，0 按本次提交的负责人列表设置，1 在该列表中追加创建人；领星文档默认 1。
            purchase_staff_id (int | None): 领星 ERP 采购员账号 ID；与采购员姓名同时提供时优先用有效 ID。
            purchase_staff_name (str | None): 领星 ERP 采购员姓名。
            purchase_price (int | float | None): 采购价格。
            purchase_lead_time (int | None): 采购交期，单位为天。
            purchase_note (str | None): 采购备注。
            supplier_quotes (dict | list[dict] | None): 供应商报价对象或对象列表。编辑时省略则保留，传 [] 清空原报价。领星文档要求每项至少提供 supplier_id（领星 ERP 供应商 ID）
                或 external_supplier_id（已建立映射的客户系统供应商 ID）之一；两项均省略时由领星判定。
                可提供 product_urls、quote_lead_time（该供应商报价的交期）和 quote_note，并填写 is_primary（0 否、1 是），
                并提供 quotes（币种报价列表）。
                每条币种报价提供 currency_code、is_tax_inclusive（0 否、1 是）和 price_tiers，
                可提供百分数 tax_rate（5% 传 5）。每个阶梯提供 moq 和 price_with_tax。
            auxiliary_materials (list[dict] | None): 关联辅料列表；每项提供 aux_sku，可提供 aux_ratio_qty（辅料数量）和 sku_ratio_qty（产品数量）。
                编辑时可用空列表解除原辅料关联。
            declaration_name_cn (str | None): 出口报关申报品名。
            declaration_name_en (str | None): 进口报关申报品名。
            customs_export_hs_code (str | None): 出口报关 HS 编码。
            customs_import_price (int | float | None): 进口报关申报单价。
            customs_import_currency_code (str | None): 进口报关申报单价的币种代码。
            customs_declaration (dict | None): 报关信息，按字段提交；编辑时空对象不清空现有报关信息。
                可提供 name_cn、name_en、hs_code、declared_unit、declared_unit_price、currency_code、
                first_legal_unit、first_legal_unit_rate、second_legal_unit、second_legal_unit_rate、specification、
                country_of_origin、source_from_inland、exemption、other_declared_elements、extra_quarantine_code、
                production_or_sales_entity_name、production_or_sales_entity_code。
                对已配置的法定单位转换率，省略会保留原值；不能用 0 清空第一法定单位转换率。
            customs_clearance (dict | None): 清关信息，按字段提交；编辑时空对象不清空现有清关信息。
                可提供 material_cn、material_en、usage_cn、usage_en、internal_code、export_preference_status、brand_type、model、
                image_url、allocation_note、weaving_method、unit_price、currency_code、tax_rate、hs_code、note。
            logistics_by_country (dict[str, dict] | None): 以国家或地区代码为键的物流及清关信息。每个地区可提供 purchase_transport_costs、
                purchase_transport_currency_code、clearance_price、clearance_currency_code、customs_import_hs_code、
                customs_import_tax_rate 和 clearance_note。
            qc_standard (dict | None): 新版质检标准，不发送旧版质检标准。qc_method 为质检方式（1 抽检、2 全检、3 免检）；
                system_template_id 为已有系统模板 ID。custom_template.items 为自定义质检项完整列表；
                每项提供 item_name 和 content（检查要求列表），可提供 sort。更新已有项传 item_id，新增项可省略；
                编辑时不在提交列表中的旧质检项会被删除；移除实际质检项后，读取结果仍可能含服务端空白占位项。
            custom_fields (list[dict] | None): 自定义字段列表；每项提供 field_value，用 field_id 指定字段，可提供 character。

        Returns:
            product.schema.EditProductResult: 本次添加或编辑得到的产品标识。

        Examples:
            按 SKU 编辑商品并设置主图。product_images 是要提交的完整图片列表，先确认要保留的图片；将示例链接替换为领星可访问的图片地址。 下方为返回结构示例。

            .. code-block:: python

                result = await client.product.EditProduct(
                    lsku="DEMO-EDIT-02",
                    product_name="示例本地产品",
                    sku_identifier="SN-DEMO-001",
                    product_images=[
                        {
                            "image_url": "https://example.invalid/sdk-product.jpg",
                            "is_primary": 1,
                        },
                    ],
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
                    # 添加或编辑所得的产品标识
                    "data": {
                        # 领星本地产品 ID [原字段 'product_id']
                        "lsku_id": 870002,
                        # 领星本地产品 SKU [原字段 'sku']
                        "lsku": "DEMO-EDIT-02",
                        # 领星本地 SKU 识别码
                        "sku_identifier": "SN-DEMO-001",
                    },
                }
        """
        url = route.EDIT_PRODUCT
        # 解析并验证参数
        args = {
            "lsku": lsku,
            "product_name": product_name,
            "sku_identifier": sku_identifier,
            "spu": spu,
            "spu_attributes": spu_attributes,
            "combo_items": combo_items,
            "calculate_combo_purchase_price": calculate_combo_purchase_price,
            "unit_processing_fee": unit_processing_fee,
            "category_id": category_id,
            "category_name": category_name,
            "brand_id": brand_id,
            "brand_name": brand_name,
            "product_images": product_images,
            "is_enabled": is_enabled,
            "status": status,
            "product_model": product_model,
            "product_unit": product_unit,
            "product_description": product_description,
            "product_special_attrs": product_special_attrs,
            "product_material": product_material,
            "product_gross_weight": product_gross_weight,
            "product_net_weight": product_net_weight,
            "product_length": product_length,
            "product_width": product_width,
            "product_height": product_height,
            "package_length": package_length,
            "package_width": package_width,
            "package_height": package_height,
            "box_weight": box_weight,
            "box_length": box_length,
            "box_width": box_width,
            "box_height": box_height,
            "box_unit_count": box_unit_count,
            "additional_box_specs": additional_box_specs,
            "creator_id": creator_id,
            "developer_id": developer_id,
            "developer_name": developer_name,
            "operator_ids": operator_ids,
            "operator_edit_mode": operator_edit_mode,
            "purchase_staff_id": purchase_staff_id,
            "purchase_staff_name": purchase_staff_name,
            "purchase_price": purchase_price,
            "purchase_lead_time": purchase_lead_time,
            "purchase_note": purchase_note,
            "supplier_quotes": supplier_quotes,
            "auxiliary_materials": auxiliary_materials,
            "declaration_name_cn": declaration_name_cn,
            "declaration_name_en": declaration_name_en,
            "customs_export_hs_code": customs_export_hs_code,
            "customs_import_price": customs_import_price,
            "customs_import_currency_code": customs_import_currency_code,
            "customs_declaration": customs_declaration,
            "customs_clearance": customs_clearance,
            "logistics_by_country": logistics_by_country,
            "qc_standard": qc_standard,
            "custom_fields": custom_fields,
        }
        try:
            p = param.EditProduct.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.EditProductResult.model_validate(data)

    async def SpuProducts(
        self,
        *,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.SpuProducts:
        """查询领星 SPU 多属性产品列表。

        ## Docs
        领星接口文档: 产品.[查询多属性产品列表](https://apidoc.lingxing.com/new/api-docs/Product/spuList/)

        Args:
            offset (int | None): 分页偏移量。查询第一页可显式传 0。
            length (int | None): 分页长度。显式指定时建议传 1～200，领星上限为 200。

        Returns:
            product.schema.SpuProducts: 查询到的 SPU 商品列表。

        Examples:
            查询第一页并打印结果。

            .. code-block:: python

                result = await client.product.SpuProducts(offset=0, length=20)
                print(result.model_dump())

            .. code-block:: python

                {
                    # 领星业务状态码
                    'code': 0,
                    # 响应提示
                    'message': 'success',
                    # 错误详情
                    'errors': [],
                    # 请求链路 ID
                    'request_id': '123B44C1-ECBC-251A-D3F9-E0D49B2DEC85',
                    # 响应时间
                    'response_time': '2001-05-07 05:14:42',
                    # 本页实际记录数
                    'response_count': 1,
                    # 总记录数
                    'total_count': 1,
                    # SPU 商品列表
                    'data': [
                        {
                            # 领星 SPU 的唯一 ID [原字段 'ps_id']
                            'spu_id': 10001,
                            # 领星 SPU 编码
                            'spu': 'SPU0001',
                            # SPU 名称
                            'spu_name': '示例SPU',
                            # 领星本地产品分类 ID [原字段 'cid']
                            'category_id': 0,
                            # 领星本地产品品牌 ID [原字段 'bid']
                            'brand_id': 0,
                            # SPU 商品状态：0 停售，1 在售，2 开发中，3 清仓
                            'status': 1,
                            # 产品型号 [原字段 'model']
                            'product_model': '',
                            # 产品开发人员的领星用户 ID [原字段 'developer_uid']
                            'developer_id': 0,
                            # 采购人员的领星用户 ID [原字段 'cg_uid']
                            'purchase_staff_id': 0,
                            # SPU 的采购成本 [原字段 'cg_price']
                            'purchase_price': 0.0,
                            # 采购交期（天） [原字段 'cg_delivery']
                            'purchase_lead_time': 0,
                            # 采购备注 [原字段 'purchase_remark']
                            'purchase_note': '',
                            # 创建该 SPU 的领星用户 ID，可关联 Basic 账号的 user_id [原字段 'create_uid']
                            'creator_id': 40000001,
                            # 领星返回的 SPU 创建时间
                            'create_time': '2025-08-04 14:21:13',
                        },
                    ],
                }
        """
        url = route.SPU_PRODUCTS
        # 解析并验证参数
        args = {"offset": offset, "length": length}
        try:
            p = base_param.PageOffsetAndLength.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.SpuProducts.model_validate(data)

    async def SpuProductDetail(
        self,
        spu_id: int | None = None,
        spu: str | None = None,
    ) -> schema.SpuProductDetailData:
        """查询领星 SPU 多属性产品详情。

        ## Docs
        领星接口文档: 产品.[查询多属性产品详情](https://apidoc.lingxing.com/new/api-docs/Product/spuInfo/)

        Args:
            spu_id (int | None): 领星 SPU ID，来自 `SpuProduct.spu_id`。请传有效 ID，不要传 0。
            spu (str | None): 领星 SPU 编码，来自 `SpuProduct.spu`。忽略首尾空白，不接受空串或纯空白。两项至少传一个有效值；建议只传一种，避免领星按编码而非 ID 查询。

        Returns:
            product.schema.SpuProductDetailData: 查询到的 SPU 商品详情。response_count 统计 SPU 对象而非子 SKU，total_count 不低于 response_count。

        Examples:
            按 SPU ID 查询并打印结果。

            .. code-block:: python

                result = await client.product.SpuProductDetail(spu_id=10001)
                print(result.model_dump())

            .. code-block:: python

                {
                    # 领星业务状态码
                    "code": 0,
                    # 响应提示
                    "message": "success",
                    # 错误详情 [原字段 'error_details']
                    "errors": [],
                    # 请求链路 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 返回的 SPU 对象数量
                    "response_count": 1,
                    # 总返回数量 [原字段 'total']
                    "total_count": 1,
                    # 查询到的 SPU 商品详情。
                    "data": {
                        # 领星 SPU 的唯一 ID [原字段 'ps_id']
                        "spu_id": 10001,
                        # 领星 SPU 编码。
                        "spu": "SPU0001",
                        # SPU 名称。
                        "spu_name": "示例SPU",
                        # 领星本地产品分类 ID [原字段 'cid']
                        "category_id": 0,
                        # 领星本地产品分类名称。
                        "category_name": "",
                        # 领星本地产品品牌 ID [原字段 'bid']
                        "brand_id": 0,
                        # 领星本地产品品牌名称。
                        "brand_name": "",
                        # SPU 产品图片链接 [原字段 'pic_url']
                        "image_url": "",
                        # SPU 商品状态：0 停售，1 在售，2 开发中，3 清仓。
                        "status": 1,
                        # 领星返回的 SPU 商品状态说明 [原字段 'status_text']
                        "status_desc": "在售",
                        # 产品型号 [原字段 'model']
                        "product_model": "",
                        # 产品资料中维护的计量单位 [原字段 'unit']
                        "product_unit": "",
                        # 产品资料中维护的产品描述 [原字段 'description']
                        "product_description": "",
                        # 创建该 SPU 的领星用户 ID，可关联 Basic 账号的 user_id [原字段 'create_uid']
                        "creator_id": 40000001,
                        # 创建该 SPU 的用户姓名 [原字段 'create_user']
                        "creator_name": "白小白",
                        # 产品开发人员的领星用户 ID [原字段 'developer_uid']
                        "developer_id": 0,
                        # 产品开发人员的名称 [原字段 'developer']
                        "developer_name": "",
                        # 产品负责人的领星用户 ID 列表 [原字段 'product_duty_uids']
                        "operator_ids": [],
                        # 产品负责人明细列表 [原字段 'product_duty_users']
                        "operators": [],
                        # SPU 的采购及商品、包装和外箱规格信息。
                        "purchase_info": {
                            # 采购人员的领星用户 ID [原字段 'cg_uid']
                            "purchase_staff_id": 0,
                            # 采购人员的姓名 [原字段 'cg_user']
                            "purchase_staff_name": "",
                            # SPU 的采购成本 [原字段 'cg_price']
                            "purchase_price": 0.0,
                            # 采购交期（天） [原字段 'cg_delivery']
                            "purchase_lead_time": 0,
                            # 采购备注 [原字段 'purchase_remark']
                            "purchase_note": "",
                            # 产品资料中维护的产品材质 [原字段 'cg_product_material']
                            "product_material": "",
                            # 商品毛重（公制），计量单位见对应的单位字段 [原字段 'cg_product_gross_weight']
                            "product_gross_weight_metric": 0.0,
                            # 商品毛重的公制计量单位 [原字段 'cg_product_gross_weight_unit']
                            "product_gross_weight_metric_unit": "g",
                            # 商品毛重（英制），计量单位见对应的单位字段 [原字段 'cg_product_gross_weight_in']
                            "product_gross_weight_imperial": 0.0,
                            # 商品毛重的英制计量单位 [原字段 'cg_product_gross_weight_in_unit']
                            "product_gross_weight_imperial_unit": "lb",
                            # 商品净重（公制），计量单位见对应的单位字段 [原字段 'cg_product_net_weight']
                            "product_net_weight_metric": 0.0,
                            # 商品净重的公制计量单位 [原字段 'cg_product_net_weight_unit']
                            "product_net_weight_metric_unit": "g",
                            # 商品净重（英制），计量单位见对应的单位字段 [原字段 'cg_product_net_weight_in']
                            "product_net_weight_imperial": 0.0,
                            # 商品净重的英制计量单位 [原字段 'cg_product_net_weight_in_unit']
                            "product_net_weight_imperial_unit": "lb",
                            # 单品的公制长度 [原字段 'cg_product_length']
                            "product_length_metric": 0.0,
                            # 单品的英制长度 [原字段 'cg_product_length_in']
                            "product_length_imperial": 0.0,
                            # 单品的公制宽度 [原字段 'cg_product_width']
                            "product_width_metric": 0.0,
                            # 单品的英制宽度 [原字段 'cg_product_width_in']
                            "product_width_imperial": 0.0,
                            # 单品的公制高度 [原字段 'cg_product_height']
                            "product_height_metric": 0.0,
                            # 单品的英制高度 [原字段 'cg_product_height_in']
                            "product_height_imperial": 0.0,
                            # 商品包装的公制长度 [原字段 'cg_package_length']
                            "package_length_metric": 0.0,
                            # 商品包装的英制长度 [原字段 'cg_package_length_in']
                            "package_length_imperial": 0.0,
                            # 商品包装的公制宽度 [原字段 'cg_package_width']
                            "package_width_metric": 0.0,
                            # 商品包装的英制宽度 [原字段 'cg_package_width_in']
                            "package_width_imperial": 0.0,
                            # 商品包装的公制高度 [原字段 'cg_package_height']
                            "package_height_metric": 0.0,
                            # 商品包装的英制高度 [原字段 'cg_package_height_in']
                            "package_height_imperial": 0.0,
                            # 外箱重量（公制），计量单位见对应的单位字段 [原字段 'cg_box_weight']
                            "box_weight_metric": 0.0,
                            # 外箱重量的公制计量单位 [原字段 'cg_box_weight_unit']
                            "box_weight_metric_unit": "kg",
                            # 外箱重量（英制），计量单位见对应的单位字段 [原字段 'cg_box_weight_in']
                            "box_weight_imperial": 0.0,
                            # 外箱重量的英制计量单位 [原字段 'cg_box_weight_in_unit']
                            "box_weight_imperial_unit": "lb",
                            # 外箱的公制长度 [原字段 'cg_box_length']
                            "box_length_metric": 0.0,
                            # 外箱的英制长度 [原字段 'cg_box_length_in']
                            "box_length_imperial": 0.0,
                            # 外箱的公制宽度 [原字段 'cg_box_width']
                            "box_width_metric": 0.0,
                            # 外箱的英制宽度 [原字段 'cg_box_width_in']
                            "box_width_imperial": 0.0,
                            # 外箱的公制高度 [原字段 'cg_box_height']
                            "box_height_metric": 0.0,
                            # 外箱的英制高度 [原字段 'cg_box_height_in']
                            "box_height_imperial": 0.0,
                            # 每个外箱内装的商品数量 [原字段 'cg_box_pcs']
                            "box_unit_count": 0,
                        },
                        # 与该 SPU 关联的辅料列表 [原字段 'aux_relation_list']
                        "auxiliary_materials": [],
                        # SPU 的物流、报关及清关信息 [原字段 'logistics']
                        "customs_info": {
                            # 物流与报关的基础信息 [原字段 'base']
                            "base_info": {
                                # 产品特殊属性列表 [原字段 'special_attr']
                                "special_attrs": [],
                                # 中国出口报关使用的 HS 编码 [原字段 'bg_export_hs_code']
                                "customs_export_hs_code": "",
                            },
                            # SPU 的报关申报信息。
                            "declaration": {
                                # 中文报关申报品名 [原字段 'customs_export_name']
                                "name_cn": "",
                                # 英文报关申报品名 [原字段 'customs_import_name']
                                "name_en": "",
                                # 报关申报使用的 HS 编码 [原字段 'customs_declaration_hs_code']
                                "hs_code": "",
                                # 报关申报使用的计量单位 [原字段 'customs_declaration_unit']
                                "declared_unit": "",
                                # 报关申报单价 [原字段 'customs_import_price']
                                "declared_unit_price": 0.0,
                                # 报关申报单价的币种代码 [原字段 'customs_import_price_currency']
                                "currency_code": "USD",
                                # 报关申报单价的币种符号 [原字段 'customs_import_price_currency_icon']
                                "currency_symbol": "$",
                                # 报关申报使用的商品规格型号 [原字段 'customs_declaration_spec']
                                "specification": "",
                                # 报关申报使用的原产国或地区 [原字段 'customs_declaration_origin_produce']
                                "country_of_origin": "",
                                # 报关申报使用的境内货源地 [原字段 'customs_declaration_inlands_source']
                                "source_from_inland": "",
                                # 报关申报的征免方式 [原字段 'customs_declaration_exempt']
                                "exemption": "",
                            },
                            # 产品的默认清关信息。
                            "clearance": {
                                # 清关申报使用的中文产品材质 [原字段 'customs_clearance_material']
                                "material_cn": "",
                                # 清关申报使用的英文产品材质 [原字段 'customs_clearance_en_material']
                                "material_en": "",
                                # 清关申报使用的中文产品用途 [原字段 'customs_clearance_usage']
                                "usage_cn": "",
                                # 清关申报使用的英文产品用途 [原字段 'customs_clearance_en_usage']
                                "usage_en": "",
                                # 清关资料中的内部编码 [原字段 'customs_clearance_internal_code']
                                "internal_code": "",
                                # 出口享惠状态：0 表示未设置或接口返回空值，1 不享惠，2 享惠，3 不确定 [原字段 'customs_clearance_preferential']
                                "export_preference_status": 0,
                                # 领星返回的出口享惠状态说明 [原字段 'customs_clearance_preferential_text']
                                "export_preference_status_desc": "",
                                # 清关申报的品牌类型：0 表示未设置或接口返回空值，1 无品牌，2 境内自主品牌，3 境内收购品牌，4 境外贴牌品牌，5 其他境外品牌 [原字段 'customs_clearance_brand_type']
                                "brand_type": 0,
                                # 领星返回的清关品牌类型说明 [原字段 'customs_clearance_brand_type_text']
                                "brand_type_desc": "",
                                # 清关申报使用的产品型号 [原字段 'customs_clearance_product_pattern']
                                "model": "",
                                # 清关申报使用的产品图片链接 [原字段 'customs_clearance_pic_url']
                                "image_url": "",
                                # 清关资料中的配货备注 [原字段 'allocation_remark']
                                "allocation_note": "",
                                # 织造方式：0 表示未设置或接口返回空值，1 针织，2 梭织 [原字段 'weaving_mode']
                                "weaving_method": 0,
                                # 领星返回的织造方式说明 [原字段 'weaving_mode_text']
                                "weaving_method_desc": "",
                                # 默认清关单价 [原字段 'customs_clearance_price']
                                "unit_price": 0.0,
                                # 默认清关单价的币种代码 [原字段 'customs_clearance_price_currency']
                                "currency_code": "CNY",
                                # 默认清关单价的币种符号 [原字段 'customs_clearance_price_currency_icon']
                                "currency_symbol": "￥",
                                # 默认清关税率 [原字段 'customs_clearance_tax_rate']
                                "tax_rate": 0.0,
                                # 默认清关使用的 HS 编码 [原字段 'customs_clearance_hs_code']
                                "hs_code": "",
                                # 默认清关备注 [原字段 'customs_clearance_remark']
                                "note": "",
                            },
                            # 按领星原始国家或地区代码索引的物流及清关配置 [原字段 'fee']
                            "logistics_by_country": {
                                # 国家或地区代码对应的物流及清关配置
                                "US": {
                                    # 该国家或地区配置的默认头程成本（含税） [原字段 'XX_cg_transport_costs']
                                    "purchase_transport_costs": 0.0,
                                    # 默认头程成本的币种代码 [原字段 'XX_currency']
                                    "purchase_transport_currency_code": "CNY",
                                    # 该国家或地区的清关价格 [原字段 'XX_clearance_price']
                                    "clearance_price": 0.0,
                                    # 清关价格的币种代码 [原字段 'XX_clearance_price_currency']
                                    "clearance_currency_code": "CNY",
                                    # 进口国或地区使用的 HS 编码 [原字段 'XX_bg_import_hs_code']
                                    "customs_import_hs_code": "",
                                    # 该国家或地区的进口报关税率，保留领星返回的数值口径 [原字段 'XX_bg_tax_rate']
                                    "customs_import_tax_rate": 0.0,
                                    # 清关备注 [原字段 'XX_clearance_remark']
                                    "clearance_note": "",
                                },
                            },
                        },
                        # 该 SPU 所含的本地 SKU 列表 [原字段 'sku_list']
                        "items": [
                            {
                                # 领星本地产品 ID [原字段 'product_id']
                                "lsku_id": 10002,
                                # 领星本地 SKU [原字段 'sku']
                                "lsku": "LOCAL0001",
                                # 本地产品名称。
                                "product_name": "示例商品1",
                                # 该子 SKU 的 SPU 属性列表 [原字段 'attribute']
                                "spu_attributes": [
                                    {
                                        # 商品属性 ID [原字段 'pa_id']
                                        "attr_id": 20001,
                                        # 商品属性值 ID [原字段 'pai_id']
                                        "attr_value_id": "30001",
                                        # 商品属性值名称 [原字段 'pai_name']
                                        "attr_value_name": "示例属性值1",
                                    },
                                ],
                                # 该 SKU 的产品图片链接 [原字段 'pic_url']
                                "image_url": "",
                                # 该 SKU 的产品图片列表 [原字段 'pic_list']
                                "images": [],
                            },
                        ],
                        # SPU 的属性 SKC 配置列表 [原字段 'attribute_skc_list']
                        "attr_skcs": [
                            {
                                # 属性 ID [原字段 'pa_id']
                                "attr_id": 20001,
                                # 领星返回的属性 SKC 编码，可能为空。
                                "skc": "",
                                # 该属性 SKC 是否允许编辑 [原字段 'can_edit']
                                "is_editable": True,
                            },
                        ],
                        # SPU 的附件信息列表 [原字段 'attachmentFiles']
                        "attachments": [],
                    },
                }
        """
        url = route.SPU_PRODUCT_DETAIL
        # 解析并验证参数
        args = {"spu_id": spu_id, "spu": spu}
        try:
            p = param.SpuProductDetail.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.SpuProductDetailData.model_validate(data)

    async def EditSpuProduct(
        self,
        spu: str,
        spu_name: str,
        items: dict | list[dict],
        *,
        apply_to_new_skus: int | None = None,
        category_id: int | None = None,
        brand_id: int | None = None,
        status: int | None = None,
        product_model: str | None = None,
        product_unit: str | None = None,
        product_description: str | None = None,
        creator_id: int | None = None,
        developer_id: int | None = None,
        operator_ids: int | list[int] | None = None,
        purchase_info: dict | None = None,
        auxiliary_materials: list[dict[str, object]] | None = None,
        customs_info: dict | None = None,
        attr_skcs: list[dict[str, object]] | None = None,
    ) -> schema.EditSpuProductResult:
        """添加或编辑领星多属性产品及其子 SKU。

        ## Docs
        领星接口文档: 产品.[添加/编辑多属性产品](https://apidoc.lingxing.com/new/api-docs/Product/spuSet/)

        Args:
            spu (str): 领星本地 SPU 编码；使用原编码定位已存在的多属性产品。
            spu_name (str): SPU 名称。
            items (dict | list[dict]): 子产品对象或列表。各项给出 lsku 和 spu_attributes；创建尚不存在的子 SKU 时还须给出 product_name。
                spu_attributes 的每项使用 attr_id、attr_value_id；images 的每项使用 image_url、is_primary（0 非主图，1 主图）。
                新建子 SKU 时可随请求设置图片。编辑已有子 SKU 的图片时，即使返回成功，也请通过详情确认保存结果。
                编辑时请提交要保留的子 SKU 及其属性组合。
            apply_to_new_skus (int | None): 是否将本次 SPU 信息应用至新生成的 SKU（0 否，1 是）。
            category_id (int | None): 领星商品分类 ID；对已有分类传 0 会被拒绝。
            brand_id (int | None): 领星商品品牌 ID；对已有品牌传 0 会被拒绝。
            status (int | None): 销售状态（0 停售、1 在售、2 开发中、3 清仓）；领星文档默认 1。
            product_model (str | None): 产品型号；编辑时省略可能清空原值，需要保留时请提交原型号。
            product_unit (str | None): 产品单位；编辑时省略可能清空原值，需要保留时请提交原单位。
            product_description (str | None): 产品描述；编辑时省略可能清空原值，需要保留时请提交原描述。
            creator_id (int | None): 领星创建人账号 ID。新增时可指定；不保证能更改已有创建人。
            developer_id (int | None): 领星开发人账号 ID。
            operator_ids (int | list[int] | None): 负责人账号 ID 或 ID 列表。编辑时省略不保证保留原负责人；
                如要保留，请传当前完整负责人列表；传 [] 可清空。创建时领星可能将创建人加为负责人。
            purchase_info (dict | None): 采购信息；可传 purchase_staff_id、purchase_lead_time（天）、purchase_note、product_material，
                单品及包装的长宽高（厘米）、单品净重和毛重（克），以及 box_length、box_width、box_height（厘米）、box_weight（千克）和 box_unit_count。
            auxiliary_materials (list[dict] | None): 与 SPU 关联的现有辅料。每项提供 aux_sku、aux_ratio_qty 和 sku_ratio_qty；
                请使用整数份数，例如 2 和 3；不要传带小数点的字符串（如 "2.0"）。传 [] 可解除现有辅料关联。
            customs_info (dict | None): 物流、报关及清关信息。base_info 可含 special_attr_ids（产品特殊属性 ID 列表）及 customs_export_hs_code；
                declaration 提供 name_cn、name_en、declared_unit、declared_unit_price 等报关字段；
                clearance 提供 material_cn、usage_cn、export_preference_status、weaving_method 等清关字段。
                logistics_by_country 以地区代码（如 US）为键，
                可填写 purchase_transport_costs、purchase_transport_currency_code、clearance_price、clearance_currency_code、
                customs_import_hs_code 和 customs_import_tax_rate。
            attr_skcs (list[dict] | None): 属性 SKC 列表。每项提供 attr_id 和 skc；新增时领星可按商家规则生成 SKC。

        Returns:
            product.schema.EditSpuProductResult: 本次添加或编辑得到的 SPU 标识和子 SKU 列表。

        Examples:
            提交子 SKU 的属性及 SPU 的采购信息。属性和属性值 ID 从 ProductGlobalAttributes 查询。 下方为返回结构示例。

            .. code-block:: python

                result = await client.product.EditSpuProduct(
                    "DEMO-SPU-01",
                    "示例款式",
                    {
                        "lsku": "DEMO-SPU-SKU-01",
                        "product_name": "示例子款",
                        "spu_attributes": [
                            {
                                "attr_id": 20001,
                                "attr_value_id": 30001,
                            },
                        ],
                    },
                    purchase_info={
                        "purchase_lead_time": 7,
                        "purchase_note": "分批交货",
                        "product_material": "棉",
                    },
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 业务码
                    "code": 0,
                    # 提示消息
                    "message": "success",
                    # 错误详情
                    "errors": [],
                    # 请求链路 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 本次添加或编辑的标识
                    "data": {
                        # 领星 SPU ID
                        "spu_id": 870001,
                        # 子产品结果
                        "items": [
                            {
                                # 领星本地产品 ID
                                "lsku_id": 870101,
                                # 领星本地产品 SKU
                                "lsku": "DEMO-SPU-SKU-01",
                            },
                        ],
                    },
                }
        """
        url = route.EDIT_SPU_PRODUCT
        # 解析并验证参数
        args = {
            "spu": spu,
            "spu_name": spu_name,
            "items": items,
            "category_id": category_id,
            "brand_id": brand_id,
            "product_model": product_model,
            "product_unit": product_unit,
            "product_description": product_description,
            "status": status,
            "creator_id": creator_id,
            "developer_id": developer_id,
            "operator_ids": operator_ids,
            "apply_to_new_skus": apply_to_new_skus,
            "purchase_info": purchase_info,
            "customs_info": customs_info,
            "auxiliary_materials": auxiliary_materials,
            "attr_skcs": attr_skcs,
        }
        try:
            p = param.EditSpuProduct.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.EditSpuProductResult.model_validate(data)

    async def BundleProducts(
        self,
        *,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.BundleProducts:
        """查询领星本地捆绑产品及其子商品关系。

        ## Docs
        领星接口文档: 产品.[查询捆绑产品关系列表](https://apidoc.lingxing.com/new/api-docs/Product/bundledProductList/)

        Args:
            offset (int | None): 分页偏移量。领星文档默认 0。
            length (int | None): 分页长度。领星文档默认 1000。建议传 1～1000；超过 1000 会被领星拒绝，不能用 0 保证取回全部数据。

        Returns:
            product.schema.BundleProducts: 返回捆绑产品及其子商品明细。

        Examples:
            查询第一页并打印结果。

            .. code-block:: python

                result = await client.product.BundleProducts(offset=0, length=2)
                print(result.model_dump())

            .. code-block:: python

                {
                    # 领星业务状态码
                    "code": 0,
                    # 响应提示
                    "message": "success",
                    # 错误详情
                    "errors": [],
                    # 请求链路 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 本页实际记录数
                    "response_count": 1,
                    # 总记录数
                    "total_count": 1,
                    # 本页返回的捆绑产品列表
                    "data": [
                        {
                            # 捆绑产品 ID [原字段 'id']
                            "bundle_id": 10001,
                            # 捆绑产品 SKU [原字段 'sku']
                            "bundle_sku": "BUNDLE-SKU001",
                            # 捆绑产品名称 [原字段 'product_name']
                            "bundle_name": "示例捆绑产品",
                            # 捆绑产品状态文本 [原字段 'status_text']
                            "status_desc": "在售",
                            # 捆绑产品采购成本 [原字段 'cg_price']
                            "purchase_price": 0.0,
                            # 捆绑产品的子商品明细 [原字段 'bundled_products']
                            "items": [
                                {
                                    # 子商品的领星本地产品 ID [原字段 'productId']
                                    "lsku_id": 10002,
                                    # 子商品的本地 SKU [原字段 'sku']
                                    "lsku": "LOCAL0001",
                                    # 每份捆绑产品包含的该子商品数量 [原字段 'bundledQty']
                                    "bundle_qty": 1,
                                    # 该子商品的成本分摊比例
                                    "cost_ratio": 0.4,
                                },
                            ],
                        },
                    ],
                }
        """
        url = route.BUNDLE_PRODUCTS
        # 解析并验证参数
        args = {"offset": offset, "length": length}
        try:
            p = base_param.PageOffsetAndLength.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.BundleProducts.model_validate(data)

    async def EditBundleProduct(
        self,
        bundle_sku: str,
        bundle_name: str,
        *,
        category_id: int | None = None,
        category_name: str | None = None,
        brand_id: int | None = None,
        brand_name: str | None = None,
        product_model: str | None = None,
        product_unit: str | None = None,
        status: int | None = None,
        product_description: str | None = None,
        product_images: dict | list[dict] | None = None,
        creator_id: int | None = None,
        developer_id: int | None = None,
        developer_name: str | None = None,
        operator_ids: int | list[int] | None = None,
        operator_edit_mode: int | None = None,
        items: dict | list[dict] | None = None,
    ) -> schema.EditBundleProductResult:
        """按 SKU 新增或编辑领星本地捆绑产品。

        ## Docs
        领星接口文档: 产品.[添加/编辑捆绑产品](https://apidoc.lingxing.com/new/api-docs/Product/SetBundled/)

        Args:
            bundle_sku (str): 捆绑产品的领星本地 SKU。传已有 SKU 时编辑。
            bundle_name (str): 捆绑产品名称。
            category_id (int | None): 本地分类 ID；同时提供非空名称时优先按有效 ID 选择。
                清除分类时同时传 0 和空的 category_name。
            category_name (str | None): 本地分类名称；清除时与 category_id=0 同时传空字符串。
            brand_id (int | None): 本地品牌 ID；同时提供非空名称时优先按有效 ID 选择。
                清除品牌时同时传 0 和空的 brand_name。
            brand_name (str | None): 本地品牌名称；清除时与 brand_id=0 同时传空字符串。
            product_model (str | None): 产品型号；传空字符串清除。
            product_unit (str | None): 产品单位；传空字符串清除。
            status (int | None): 捆绑产品状态：0 停售，1 在售，2 开发中，3 清仓。新增时领星默认在售。
                可通过 ProductDetails 的 status 或 BundleProducts 的 status_desc 回查。
            product_description (str | None): 产品描述；传空字符串清除。
            product_images (dict | list[dict] | None): 产品图片；每项填写 image_url 和 is_primary（0 否，1 是）。
                编辑时省略则保留，传空列表清除。
            creator_id (int | None): 产品创建人账号 ID。编辑可传新创建人 ID；
                若同时设置负责人模式，应分别回查创建人与负责人。
            developer_id (int | None): 开发者账号 ID；同时提供非空姓名时优先按有效 ID 选择。
                清除开发者时同时传 0 和空的 developer_name。
            developer_name (str | None): 开发者姓名；清除时与 developer_id=0 同时传空字符串。
            operator_ids (int | list[int] | None): 负责人账号 ID 或 ID 列表。
                编辑时传空列表且更新模式为 0 可清空负责人。
            operator_edit_mode (int | None): 编辑时是否在本次提交的负责人列表中追加创建人：0 不追加，1 追加；
                领星默认 1。模式 1 不表示保留所有原负责人。
            items (dict | list[dict] | None): 捆绑子项；新增需提交子项，编辑时传入则整组替换，省略时保留原子项。
                每项填写 lsku（子产品本地 SKU）和 bundle_qty（捆绑数量）。cost_ratio（成本比例）可以全部省略；
                如指定比例，每项均须填写且总和为 1，不可混合有比例和无比例的子项。

        Returns:
            product.schema.EditBundleProductResult: 返回新增或编辑后的捆绑产品标识。

        Examples:
            提交含一个子项的捆绑产品。bundle_qty 是子项数量，唯一子项承担全部成本，所以 cost_ratio 为 1。

            .. code-block:: python

                result = await client.product.EditBundleProduct(
                    bundle_sku="BUNDLE-SKU001",
                    bundle_name="示例捆绑产品02",
                    items=[
                        {
                            "lsku": "LOCAL0001",
                            "bundle_qty": 3,
                            "cost_ratio": 1.0,
                        },
                    ],
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 领星业务状态码
                    "code": 0,
                    # 响应提示
                    "message": "success",
                    # 错误详情
                    "errors": [],
                    # 请求链路 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 捆绑产品标识
                    "data": {
                        # 捆绑产品 ID [原字段 'product_id']
                        "bundle_id": 870001,
                        # 捆绑产品 SKU [原字段 'sku']
                        "bundle_sku": "BUNDLE-SKU001",
                        # 捆绑产品 SKU 识别码
                        "sku_identifier": "",
                    },
                }
        """
        url = route.EDIT_BUNDLE_PRODUCT
        # 解析并验证参数
        args = {
            "bundle_sku": bundle_sku,
            "bundle_name": bundle_name,
            "items": items,
            "category_id": category_id,
            "category_name": category_name,
            "brand_id": brand_id,
            "brand_name": brand_name,
            "product_model": product_model,
            "product_unit": product_unit,
            "status": status,
            "product_description": product_description,
            "product_images": product_images,
            "creator_id": creator_id,
            "developer_id": developer_id,
            "developer_name": developer_name,
            "operator_ids": operator_ids,
            "operator_edit_mode": operator_edit_mode,
        }
        try:
            p = param.EditBundleProduct.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.EditBundleProductResult.model_validate(data)

    async def AuxiliaryMaterials(
        self,
        *,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.AuxiliaryMaterials:
        """查询领星本地辅料及其关联产品、采购报价。

        ## Docs
        领星接口文档: 产品.[查询产品辅料列表](https://apidoc.lingxing.com/new/api-docs/Product/productAuxList/)

        Args:
            offset (int | None): 分页偏移量，按行跳过指定数量。领星文档默认 0。
            length (int | None): 分页长度。领星文档默认 1000，上限为 1000。

        Returns:
            product.schema.AuxiliaryMaterials: 返回辅料列表，不公开领星原始辅料标识 is_aux。

        Examples:
            查询第一页。下方展示一条辅料记录。

            .. code-block:: python

                result = await client.product.AuxiliaryMaterials(offset=0, length=2)
                print(result.model_dump())

            .. code-block:: python

                {
                    # 领星业务状态码
                    "code": 0,
                    # 响应提示
                    "message": "success",
                    # 错误详情
                    "errors": [],
                    # 请求链路 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 本页实际记录数
                    "response_count": 2,
                    # 总记录数
                    "total_count": 269,
                    # 本页返回的辅料列表
                    "data": [
                        {
                            # 辅料分类 ID [原字段 'cid']
                            "category_id": 0,
                            # 领星本地辅料 ID [原字段 'id']
                            "aux_id": 92000001,
                            # 领星本地辅料 SKU [原字段 'sku']
                            "aux_sku": "AUX-DEMO000139",
                            # 辅料名称 [原字段 'product_name']
                            "aux_name": "示例辅料000139",
                            # 辅料资料中的备注 [原字段 'remark']
                            "aux_note": "示例辅料备注000099",
                            # 单个辅料的长度（cm） [原字段 'cg_product_length']
                            "aux_length": 0.0,
                            # 单个辅料的宽度（cm） [原字段 'cg_product_width']
                            "aux_width": 0.0,
                            # 单个辅料的高度（cm） [原字段 'cg_product_height']
                            "aux_height": 0.0,
                            # 单个辅料的净重（g） [原字段 'cg_product_net_weight']
                            "aux_net_weight": 0.0,
                            # 创建该辅料的领星用户 ID [原字段 'product_creator_uid']
                            "creator_id": 94000001,
                            # 创建该辅料的用户姓名 [原字段 'product_creator_realname']
                            "creator_name": "示例人员000003",
                            # 辅料负责人的领星用户 ID 列表 [原字段 'product_duty_uids']
                            "operator_ids": [],
                            # 辅料负责人的姓名列表 [原字段 'permission_user_info']
                            "operator_names": [],
                            # 辅料资料中登记的采购成本（人民币） [原字段 'cg_price']
                            "purchase_price": 0.0,
                            # 该辅料的供应商报价记录列表 [原字段 'supplier_quote']
                            "supplier_quotes": [],
                            # 该辅料的采购报价信息，包含采购成本、成本查看权限及各供应商报价 [原字段 'purchase_supplier_quote']
                            "aux_quote": None,
                            # 与该辅料关联的本地产品列表 [原字段 'aux_relation_product']
                            "associated_products": [
                                {
                                    # 关联产品的领星本地产品 ID [原字段 'pid']
                                    "lsku_id": 93001578,
                                    # 关联产品的本地 SKU [原字段 'sku']
                                    "lsku": "SKU-DEMO000798",
                                    # 关联产品的名称
                                    "product_name": "示例商品001196",
                                    # 配比中的主料份数 [原字段 'sku_qty']
                                    "sku_ratio_qty": 1,
                                    # 配比中的辅料份数 [原字段 'aux_qty']
                                    "aux_ratio_qty": 1,
                                    # 该关联产品关联本辅料的数量 [原字段 'quantity']
                                    "aux_qty": 0,
                                },
                            ],
                        },
                    ],
                }
        """
        url = route.AUXILIARY_MATERIALS
        # 解析并验证参数
        args = {"offset": offset, "length": length}
        try:
            p = base_param.PageOffsetAndLength.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.AuxiliaryMaterials.model_validate(data)

    async def EditAuxiliaryMaterial(
        self,
        aux_sku: str,
        aux_name: str,
        *,
        aux_note: str | None = None,
        aux_length: int | float | None = None,
        aux_width: int | float | None = None,
        aux_height: int | float | None = None,
        aux_net_weight: int | float | None = None,
        operator_ids: int | list[int] | None = None,
        purchase_price: int | float | None = None,
        supplier_quotes: dict | list[dict] | None = None,
    ) -> schema.EditAuxiliaryMaterialResult:
        """按 SKU 新增或编辑领星本地辅料。

        ## Docs
        领星接口文档: 产品.[添加 / 编辑辅料](https://apidoc.lingxing.com/new/api-docs/Product/setAux/)

        Args:

            aux_sku (str): 辅料 SKU；用已有 SKU 编辑，同名不同 SKU 可新增。
            aux_name (str): 辅料名称。
            aux_note (str | None): 辅料备注；编辑时省略或传空字符串均清空原备注。
            aux_length (int | float | None): 单品长度（cm）；新增时省略为零，编辑时省略或传 0 保留原值。
            aux_width (int | float | None): 单品宽度（cm）；新增时省略为零，编辑时省略或传 0 保留原值。
            aux_height (int | float | None): 单品高度（cm）；新增时省略为零，编辑时省略或传 0 保留原值。
            aux_net_weight (int | float | None): 净重（g）；新增时省略为零，编辑时省略或传 0 保留原值。
            operator_ids (int | list[int] | None): 辅料负责人账号 ID 或 ID 列表；编辑时省略保留原值，
                传账号 ID 或 ID 列表更新负责人，传 [] 清空。领星文档上限为 50 人。
            purchase_price (int | float | None): 采购成本（人民币）；编辑时省略或传 0 均归零。
            supplier_quotes (dict | list[dict] | None): 供应商报价；编辑时省略或传 [] 均清空原报价。
                每个供应商填写 supplier_id（领星 ERP 供应商 ID），也可传 external_supplier_id
                （客户系统供应商 ID，领星在未填写或未匹配时使用 ERP ID）。另须填写 is_primary 和 quotes，
                可传 product_urls（采购链接，领星文档上限为 20 条；没有链接时在 SDK 中省略，不传空列表）
                和 quote_note（报价备注）。
                每项 quotes 填写 currency_code（CNY 或 USD）、is_tax_inclusive 和 price_tiers；tax_rate 是百分数，
                省略时 SDK 发送 0；请最多传两位小数，例如 5.12（领星拒绝 5.125）。
                阶梯项填写 moq（最小为 1）和 price_with_tax（含税单价）。
                is_primary 与 is_tax_inclusive 使用 0（否）或 1（是）。

        Returns:
            product.schema.EditAuxiliaryMaterialResult: 返回辅料 ID、SKU 及 SKU 识别码。

        Examples:
            为辅料提交一条人民币供应商报价。supplier_id 从 Suppliers 查询；示例展示一个币种、一个起订量档位。 下方为返回结构示例。

            .. code-block:: python

                result = await client.product.EditAuxiliaryMaterial(
                    aux_sku="AUX-EDIT-B",
                    aux_name="示例辅料02",
                    supplier_quotes=[
                        {
                            "supplier_id": 8701,
                            "is_primary": 1,
                            "quote_note": "示例报价备注01",
                            "quotes": [
                                {
                                    "currency_code": "CNY",
                                    "is_tax_inclusive": 1,
                                    "tax_rate": 5.12,
                                    "price_tiers": [
                                        {
                                            "moq": 1,
                                            "price_with_tax": 1.23,
                                        },
                                    ],
                                },
                            ],
                        },
                    ],
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 领星业务状态码
                    "code": 0,
                    # 响应提示
                    "message": "success",
                    # 错误详情
                    "errors": [],
                    # 请求链路 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 新增或编辑后的辅料
                    "data": {
                        # 领星本地辅料 ID [原字段 'product_id']
                        "aux_id": 870002,
                        # 辅料 SKU [原字段 'sku']
                        "aux_sku": "AUX-EDIT-B",
                        # 辅料 SKU 识别码
                        "sku_identifier": "",
                    },
                }
        """
        url = route.EDIT_AUXILIARY_MATERIAL
        # 解析并验证参数
        args = {
            "aux_sku": aux_sku,
            "aux_name": aux_name,
            "aux_net_weight": aux_net_weight,
            "aux_length": aux_length,
            "aux_width": aux_width,
            "aux_height": aux_height,
            "aux_note": aux_note,
            "purchase_price": purchase_price,
            "supplier_quotes": supplier_quotes,
            "operator_ids": operator_ids,
        }
        try:
            p = param.EditAuxiliaryMaterial.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.EditAuxiliaryMaterialResult.model_validate(data)

    async def ProductCodes(
        self,
        *,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.ProductCodes:
        """查询产品编码（UPC/EAN/ISBN）。

        ## Docs
        领星接口文档: 产品.[获取UPC编码列表](https://apidoc.lingxing.com/new/api-docs/Product/UpcList/)

        Args:
            offset (int | None): 分页偏移量。领星文档默认 0。
            length (int | None): 分页长度。领星文档默认 20；领星要求显式值为 20～200。

        Returns:
            product.schema.ProductCodes: 本页产品编码记录及记录总数。

        Examples:
            查询第一页并打印结果。

            .. code-block:: python

                result = await client.product.ProductCodes(offset=0, length=20)
                print(result.model_dump())

            .. code-block:: python

                {
                    # 领星业务状态码
                    "code": 0,
                    # 响应提示
                    "message": "成功",
                    # 错误详情
                    "errors": [],
                    # 请求链路 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 本页实际记录数
                    "response_count": 1,
                    # 产品编码记录总数
                    "total_count": 1,
                    # 本页产品编码记录
                    "data": [
                        {
                            # 领星产品编码记录 ID [原字段 'id']
                            "code_id": 10001,
                            # 产品编码值，以字符串返回 [原字段 'commodity_code']
                            "code": "0000000000001",
                            # 产品编码类型，如 UPC、EAN、ISBN
                            "code_type": "UPC",
                            # 产品编码备注 [原字段 'remark']
                            "code_note": "",
                            # 产品编码使用状态：0 未使用，1 已使用 [原字段 'is_used']
                            "status": 0,
                            # 产品编码使用状态说明 [原字段 'is_used_desc']
                            "status_desc": "未使用",
                            # 创建该编码记录的领星用户 ID [原字段 'created_user_id']
                            "creator_id": 94000001,
                            # 编码记录创建时间 [原字段 'gmt_create']
                            "create_time": "2025-08-14 11:53:13",
                            # 使用该编码的领星用户 ID
                            "use_user_id": 0,
                            # 编码使用时间
                            "use_time": "",
                        },
                    ],
                }
        """
        url = route.PRODUCT_CODES
        # 解析并验证参数
        args = {"offset": offset, "length": length}
        try:
            p = base_param.PageOffsetAndLength.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.ProductCodes.model_validate(data)

    async def CreateProductCode(
        self,
        code_type: PRODUCT_CODE_TYPE,
        *codes: str,
    ) -> schema.CreateProductCodeResult:
        """单条或批量新增产品编码（UPC、EAN、ISBN）。

        ## Docs
        领星接口文档: 产品.[创建UPC编码](https://apidoc.lingxing.com/new/api-docs/Product/AddCommodityCode/)

        Args:
            code_type (str): 编码类型，领星文档列明 UPC、EAN、ISBN。
            *codes (str): 一个或多个编码，逐个传入字符串；SDK 去除首尾空白，保留前导零、原顺序和重复项。请使用对应类型的编码格式。

        Returns:
            product.schema.CreateProductCodeResult: 新增结果，data 包含新增编码。重复提交同一 UPC 时，领星返回业务码 11004，SDK 抛出 UnknownRequestError；可通过 ProductCodes 查询实际入库结果。

        Examples:
            新增一个 UPC 编码并打印结果。

            .. code-block:: python

                result = await client.product.CreateProductCode("UPC", "400000000008")
                print(result.model_dump())

            .. code-block:: python

                {
                    # 领星业务状态码
                    "code": 0,
                    # 响应提示
                    "message": "成功",
                    # 错误详情
                    "errors": [],
                    # 请求链路 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 本次新建的编码
                    "data": ["400000000008"],
                }
        """
        url = route.CREATE_PRODUCT_CODE
        # 解析并验证参数
        args = {"code_type": code_type, "codes": codes}
        try:
            p = param.CreateProductCode.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.CreateProductCodeResult.model_validate(data)

    async def ProductGlobalTags(self) -> schema.ProductGlobalTags:
        """查询领星本地产品全局标签。

        ## Docs
        领星接口文档: 产品.[查询产品标签](https://apidoc.lingxing.com/new/api-docs/Product/GetProductTag/)

        Returns:
            product.schema.ProductGlobalTags: 产品全局标签与标签总数。

        Examples:
            查询全局标签。下方展示一个标签。

            .. code-block:: python

                result = await client.product.ProductGlobalTags()
                print(result.model_dump())

            .. code-block:: python

                {
                    # 领星业务状态码
                    "code": 0,
                    # 响应提示
                    "message": "success",
                    # 错误详情
                    "errors": [],
                    # 请求链路 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 本次返回标签数
                    "response_count": 4,
                    # 产品全局标签总数
                    "total_count": 4,
                    # 产品全局标签列表
                    "data": [
                        {
                            # 产品全局标签 ID [原字段 'label_id']
                            "tag_id": 780000000000000001,
                            # 产品全局标签名称 [原字段 'label_name']
                            "tag_name": "示例标签01",
                            # 标签创建时间（Unix 毫秒时间戳） [原字段 'gmt_created']
                            "create_time_ts": 1777821523000,
                        },
                    ],
                }
        """
        url = route.PRODUCT_GLOBAL_TAGS
        # 发送请求
        data = await self._request_with_sign("GET", url)
        return schema.ProductGlobalTags.model_validate(data)

    async def CreateProductGlobalTag(
        self,
        tag_name: str,
    ) -> schema.CreateProductGlobalTagResult:
        """创建产品全局标签，不为商品设置标签。

        ## Docs
        领星接口文档: 产品.[创建产品标签](https://apidoc.lingxing.com/new/api-docs/Product/CreateProductTag/)

        Args:
            tag_name (str): 新建标签的名称。SDK 去除首尾空白后要求非空；领星要求最长 15 个字符且中间不能有空格。

        Returns:
            product.schema.CreateProductGlobalTagResult: 新标签的 ID 和名称。同名创建时领星返回业务码 1，SDK 抛出 UnknownRequestError。

        Examples:
            创建一个标签并打印结果。

            .. code-block:: python

                result = await client.product.CreateProductGlobalTag("示例创建标签")
                print(result.model_dump())

            .. code-block:: python

                {
                    # 领星业务状态码
                    "code": 0,
                    # 响应提示
                    "message": "success",
                    # 错误详情
                    "errors": [],
                    # 请求链路 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 本次新建的产品全局标签
                    "data": {
                        # 新建产品全局标签 ID [原字段 'label_id']
                        "tag_id": 780000000000000101,
                        # 新建产品全局标签名称 [原字段 'label_name']
                        "tag_name": "示例创建标签",
                    },
                }
        """
        url = route.CREATE_PRODUCT_GLOBAL_TAG
        # 解析并验证参数
        args = {"tag_name": tag_name}
        try:
            p = param.CreateProductGlobalTag.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.CreateProductGlobalTagResult.model_validate(data)

    async def SetProductTag(
        self,
        mode: int,
        *product_tags: dict,
    ) -> base_schema.ResponseResult:
        """为指定本地商品追加或覆盖产品标签。

        ## Docs
        领星接口文档: 产品.[标记产品标签](https://apidoc.lingxing.com/new/api-docs/Product/SetProductTag/)

        Args:
            mode (int): 1 追加标签；2 将目标商品的标签覆盖为所传列表。
            *product_tags (dict): 每个字典填写本地 SKU（lsku）和全局标签名称列表（tag_names）。
                使用领星本地 SKU，不传商品 ID。按领星文档，每次最多 200 个商品，每个商品最多 10 个标签。
                模式 1 中，商品和标签都须已存在；该接口不会自动创建全局标签。

        Returns:
            base.schema.ResponseResult: 标签变更结果；成功时 data 为 None，不返回逐商品明细。
                请按本地 SKU 用 Products 回查标签，不能仅按更新时间判断标签是否变更。
                模式 1 中，含不存在的商品或标签时，领星可返回业务码 1，SDK 抛出 UnknownRequestError。
                模式 2 覆盖时使用已有标签；含不存在的标签可返回业务码 1；需新增标签时先调用 CreateProductGlobalTag。
                不要依赖失败的批次具有原子性。

        Examples:
            用模式 2 把指定商品的标签覆盖为列表中的标签。若只是追加，使用模式 1；两种模式都应使用已存在的标签。 下方为返回结构示例。

            .. code-block:: python

                result = await client.product.SetProductTag(
                    2,
                    {
                        "lsku": "SDK-DEMO-SKU-1",
                        "tag_names": ["示例标签B"],
                    },
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 领星业务状态码
                    "code": 0,
                    # 响应提示
                    "message": "success",
                    # 错误详情
                    "errors": [],
                    # 请求链路 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 响应数据
                    "data": None,
                }
        """
        url = route.SET_PRODUCT_TAG
        # 解析并验证参数
        args = {"mode": mode, "product_tags": product_tags}
        try:
            p = param.SetProductTag.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return base_schema.ResponseResult.model_validate(data)

    async def UnsetProductTag(
        self,
        mode: int,
        *product_tags: dict,
    ) -> base_schema.ResponseResult:
        """解除指定本地商品与标签的关联，不删除全局标签定义。

        ## Docs
        领星接口文档: 产品.[删除产品标签](https://apidoc.lingxing.com/new/api-docs/Product/DelProductTag/)

        Args:
            mode (int): 1 解除指定标签；2 清空目标商品所有标签。清空时只传存在的本地 SKU，每个目标显式传 tag_names=[]。
                不要传 None 或 False：SDK 也会将它们转换为空列表，可能清空该商品的所有标签。
            *product_tags (dict): 每个字典填写本地 SKU（lsku）和全局标签名称列表（tag_names）。
                使用领星本地 SKU，不传商品 ID。按领星文档，每次最多 200 个商品，每个商品最多 10 个标签。
                模式 1 中，商品和标签都须已存在；标签存在但未与该商品关联时，返回成功且关联不变。

        Returns:
            base.schema.ResponseResult: 标签解除结果；成功时 data 为 None，不返回逐商品明细。
                请按本地 SKU 用 Products 回查标签，不能仅按更新时间判断标签是否变更。
                模式 1 中，含不存在的商品或标签时，领星可返回业务码 1，SDK 抛出 UnknownRequestError。
                模式 2 批量清空时混入不存在的 SKU，也可返回业务码 1。
                不要依赖失败的批次具有原子性。

        Examples:
            用模式 2 清空指定商品的全部标签。空列表在这里表示清空；若只移除指定标签，用模式 1 并填要移除的名称。

            .. code-block:: python

                result = await client.product.UnsetProductTag(
                    2,
                    {
                        "lsku": "SDK-DEMO-SKU-1",
                        "tag_names": [],
                    },
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 领星业务状态码
                    "code": 0,
                    # 响应提示
                    "message": "success",
                    # 错误详情
                    "errors": [],
                    # 请求链路 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 响应数据
                    "data": None,
                }
        """
        url = route.UNSET_PRODUCT_TAG
        # 解析并验证参数
        args = {"mode": mode, "product_tags": product_tags}
        try:
            p = param.UnsetProductTag.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return base_schema.ResponseResult.model_validate(data)

    async def ProductGlobalAttributes(
        self,
        *,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.ProductGlobalAttributes:
        """查询领星本地产品全局属性及其属性值。

        ## Docs
        领星接口文档: 产品.[查询产品属性列表](https://apidoc.lingxing.com/new/api-docs/Product/attributeList/)

        Args:
            offset (int | None): 分页偏移量，按行跳过指定数量。
            length (int | None): 分页长度，显式传值时领星上限 200。

        Returns:
            product.schema.ProductGlobalAttributes: 本页产品全局属性及查询结果总数。

        Examples:
            查询第一页并打印结果。

            .. code-block:: python

                result = await client.product.ProductGlobalAttributes(offset=0, length=20)
                print(result.model_dump())

            .. code-block:: python

                {
                    # 领星业务状态码
                    "code": 0,
                    # 响应提示
                    "message": "success",
                    # 错误详情
                    "errors": [],
                    # 请求链路 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 本页实际属性数
                    "response_count": 2,
                    # 属性总数
                    "total_count": 2,
                    # 本页产品全局属性
                    "data": [
                        {
                            # 产品全局属性 ID [原字段 'pa_id']
                            "attr_id": 8102,
                            # 产品全局属性名称
                            "attr_name": "示例属性02",
                            # 领星返回的产品全局属性编码
                            "attr_code": "",
                            # 产品全局属性的值列表 [原字段 'item_list']
                            "attr_values": [
                                {
                                    # 所属产品全局属性的 ID [原字段 'pa_id']
                                    "attr_id": 8102,
                                    # 该属性值的 ID [原字段 'pai_id']
                                    "attr_value_id": 8206,
                                    # 领星返回的产品全局属性值编码 [原字段 'attr_val_code']
                                    "attr_value_code": "",
                                    # 产品全局属性值
                                    "attr_value": "示例属性值06",
                                    # 属性值创建时间
                                    "create_time": "2025-08-04 13:43:42",
                                },
                            ],
                            # 属性创建时间
                            "create_time": "2025-08-04 13:43:42",
                        },
                    ],
                }
        """
        url = route.PRODUCT_GLOBAL_ATTRIBUTES
        # 解析并验证参数
        args = {"offset": offset, "length": length}
        try:
            p = base_param.PageOffsetAndLength.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.ProductGlobalAttributes.model_validate(data)

    async def EditProductGlobalAttribute(
        self,
        attr_name: str,
        attr_values: str | dict | list[str | dict],
        *,
        attr_id: int | None = None,
    ) -> schema.EditProductGlobalAttributeResult:
        """添加或编辑产品的全局属性及其属性值。

        ## Docs
        领星接口文档: 产品.[添加/编辑产品属性](https://apidoc.lingxing.com/new/api-docs/Product/attributeSet/)

        Args:
            attr_name (str): 全局属性名称。
            attr_values (str | dict | list[str | dict]): 单个属性值或属性值列表。新增值可直接传字符串，
                或传含 attr_value 的字典，不传 attr_value_id。保留或编辑已有值时，在字典中传
                attr_value_id 和 attr_value。编辑属性时，attr_values 必须包含所有要保留的旧值及其 ID。
                如果列表里漏掉了已被商品引用的旧值，领星会拒绝整个请求（业务码 301016），
                原属性值和商品关联都保持不变。省略未被引用的旧值会删除该值。
                不要传空列表：领星返回业务码 300000（属性值数据不能为空），原属性值不变。
            attr_id (int | None): 全局属性 ID，新增属性时省略，
                编辑已有属性时传该属性 ID，不用属性值 ID 代替。

        Returns:
            product.schema.EditProductGlobalAttributeResult: 新建属性或追加属性值时，data 返回新增属性值的 ID
                及所属属性 ID；没有新增属性值时，data 为空列表。不返回总数。领星错误码 301000
                仍按 UnknownRequestError 抛出。

        Examples:
            编辑已有属性值。此例假定原属性只有一个值；若有多个，要把所有要保留的旧值连同各自 ID 一起传回。属性及值 ID 从 ProductGlobalAttributes 查询。 下方为返回结构示例。

            .. code-block:: python

                result = await client.product.EditProductGlobalAttribute(
                    attr_name="示例属性02",
                    attr_values=[
                        {
                            "attr_value": "示例值02",
                            "attr_value_id": 8711,
                        },
                    ],
                    attr_id=8701,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 领星业务状态码
                    "code": 0,
                    # 响应提示
                    "message": "success",
                    # 错误详情
                    "errors": [],
                    # 请求链路 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 本次新增的属性值 ID 及所属属性 ID
                    "data": [],
                }
        """
        url = route.EDIT_PRODUCT_GLOBAL_ATTRIBUTE
        # 解析并验证参数
        args = {"attr_name": attr_name, "attr_values": attr_values, "attr_id": attr_id}
        try:
            p = param.EditProductGlobalAttribute.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.EditProductGlobalAttributeResult.model_validate(data)

    async def ProductBrands(
        self,
        *,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.ProductBrands:
        """查询领星本地产品品牌列表。

        ## Docs
        领星接口文档: 产品.[查询产品品牌列表](https://apidoc.lingxing.com/new/api-docs/Product/Brand/)

        Args:
            offset (int | None): 分页偏移量，从 0 开始，按行跳过指定数量。领星文档默认 0。
            length (int | None): 分页长度。领星文档默认 1000；显式传值时建议不超过 1000。

        Returns:
            product.schema.ProductBrands: 本页品牌列表及品牌总数。

        Examples:
            查询第一页并打印结果。

            .. code-block:: python

                result = await client.product.ProductBrands(offset=0, length=20)
                print(result.model_dump())

            .. code-block:: python

                {
                    # 领星业务状态码
                    "code": 0,
                    # 响应提示
                    "message": "success",
                    # 错误详情
                    "errors": [],
                    # 请求链路 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 本页实际品牌数
                    "response_count": 16,
                    # 品牌总数
                    "total_count": 16,
                    # 本页领星本地产品品牌列表
                    "data": [
                        {
                            # 领星本地品牌 ID [原字段 'bid']
                            "brand_id": 8301,
                            # 品牌名称 [原字段 'title']
                            "brand_name": "示例品牌09",
                            # 品牌简码
                            "brand_code": "",
                        },
                    ],
                }
        """
        url = route.PRODUCT_BRANDS
        # 解析并验证参数
        args = {"offset": offset, "length": length}
        try:
            p = base_param.PageOffsetAndLength.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.ProductBrands.model_validate(data)

    async def EditProductBrands(
        self,
        *brand: str | dict,
    ) -> schema.ProductBrands:
        """添加或编辑领星本地的产品品牌，支持批量操作。

        ## Docs
        领星接口文档: 产品.[添加/编辑产品品牌](https://apidoc.lingxing.com/new/api-docs/Product/SetBrand/)

        Args:
            *brand (str | dict): 每项为新增品牌的名称字符串，或含必填品牌名称 brand_name 的字典。
                字典可传有效 brand_id 编辑现有品牌；省略 ID 或传 None 都会新增。
                brand_code 可选；名称和编码都不接受空字符串。
                建议将 ASCII 品牌名称控制在 32 个字符以内，超长可能由领星拒绝。
                编辑时未传编码，已有编码可保留，但写入响应中的编码可能为空；
                如需确认最终保存的编码，请显式传入编码或通过 ProductBrands 查询。

        Returns:
            product.schema.ProductBrands: 本次创建或编辑的品牌结果列表。
                response_count 是本次返回的条目数，total_count 是本次写入结果条数，
                不是账号下的品牌总数。

        Examples:
            从 ProductBrands 取得品牌 ID 后，编辑该品牌的编码。省略 brand_id 才是新增。

            .. code-block:: python

                result = await client.product.EditProductBrands(
                    {
                        "brand_id": 8613,
                        "brand_name": "FXAMPLEEXAMPLEEXAMPLEEXAMPLEE",
                        "brand_code": "FOD000000O",
                    },
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 领星业务状态码
                    "code": 0,
                    # 响应提示
                    "message": "success",
                    # 错误详情
                    "errors": [],
                    # 请求链路 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 本次实际返回的品牌条目数
                    "response_count": 1,
                    # 本次写入结果条数，不是账号下的品牌总数
                    "total_count": 1,
                    # 本次创建或编辑的品牌结果列表
                    "data": [
                        {
                            # 品牌 ID [原字段 'id']
                            "brand_id": 8613,
                            # 品牌名称 [原字段 'title']
                            "brand_name": "FXAMPLEEXAMPLEEXAMPLEEXAMPLEE",
                            # 品牌编码
                            "brand_code": "FOD000000O",
                        },
                    ],
                }
        """
        url = route.EDIT_PRODUCT_BRANDS
        # 解析并验证参数
        args = {"brands": brand}
        try:
            p = param.EditProductBrands.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.ProductBrands.model_validate(data)

    async def ProductCategories(
        self,
        *category_id: int,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.ProductCategories:
        """查询领星本地产品分类列表。

        ## Docs
        领星接口文档: 产品.[查询产品分类列表](https://apidoc.lingxing.com/new/api-docs/Product/Category/)

        Args:
            *category_id (int): 精确筛选传入的分类 ID，不自动包含子分类；不存在的 ID 不匹配任何分类。
                省略时不筛选。先筛选，再分页；不保证结果按传入 ID 顺序排列。
            offset (int | None): 分页偏移量，从 0 开始，按行跳过指定数量。领星文档默认 0。
            length (int | None): 分页长度，显式传值时领星上限 1000。领星文档默认 1000。

        Returns:
            product.schema.ProductCategories: 本页分类列表及分类总数。

        Examples:
            按领星分类 ID 查询指定分类。下方为返回结构示例。

            .. code-block:: python

                result = await client.product.ProductCategories(85001, offset=0, length=20)
                print(result.model_dump())

            .. code-block:: python

                {
                    # 领星业务状态码
                    "code": 0,
                    # 响应提示
                    "message": "success",
                    # 错误详情
                    "errors": [],
                    # 请求链路 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 本页实际分类数
                    "response_count": 5,
                    # 分类总数
                    "total_count": 5,
                    # 本页领星本地产品分类列表
                    "data": [
                        {
                            # 领星本地产品分类 ID [原字段 'cid']
                            "category_id": 85001,
                            # 产品分类名称 [原字段 'title']
                            "category_name": "示例分类04",
                            # 产品分类简码，不作为唯一标识或分类路径
                            "category_code": "ZZZX",
                            # 直接父分类的领星 ID，0 表示顶层分类 [原字段 'parent_cid']
                            "parent_category_id": 0,
                        },
                    ],
                }
        """
        url = route.PRODUCT_CATEGORIES
        # 解析并验证参数
        args = {"category_ids": category_id, "offset": offset, "length": length}
        try:
            p = param.ProductCategories.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.ProductCategories.model_validate(data)

    async def EditProductCategories(
        self,
        *category: str | dict,
    ) -> schema.ProductCategories:
        """添加或编辑领星本地产品分类。

        ## Docs
        领星接口文档: 产品.[添加/编辑产品分类](https://apidoc.lingxing.com/new/api-docs/Product/SetCategory/)

        Args:
            *category (str | dict): 可传一项或多项分类。字符串表示新增分类；字典必须提供 category_name，
                仅修改简码或父分类时也要传原分类名称。省略 category_id 时新增，提供已有分类 ID 时编辑。
                category_code 为分类简码，非空时最多 10 个英文字母或数字；编辑时省略或传空字符串会清空原简码。
                parent_category_id 为父分类 ID；编辑时省略或传 0 会将分类移到顶层。
                若仅修改名称，请显式传入原简码和父分类 ID。

        Returns:
            product.schema.ProductCategories: 创建或编辑的分类列表。
                response_count 为本次返回条数；领星返回 total 为 0 时，total_count 使用本次返回条数，
                不代表账号内分类总数。

        Examples:
            按分类 ID 改名。先从 ProductCategories 查询分类，再传回原父级 ID 和简码，避免移到顶层或清空简码。

            .. code-block:: python

                result = await client.product.EditProductCategories(
                    {
                        "category_id": 86001,
                        "category_name": "示例写入分类04",
                        "category_code": "FJU389648D",
                        "parent_category_id": 0,
                    },
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 领星业务状态码
                    "code": 0,
                    # 响应提示
                    "message": "success",
                    # 错误详情
                    "errors": [],
                    # 请求链路 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 本次返回的分类条数
                    "response_count": 1,
                    # 本次分类写入结果的总条数
                    "total_count": 1,
                    # 新增或编辑的分类
                    "data": [
                        {
                            # 领星本地产品分类 ID [原字段 'id']
                            "category_id": 86001,
                            # 产品分类名称 [原字段 'title']
                            "category_name": "示例写入分类04",
                            # 产品分类简码
                            "category_code": "FJU389648D",
                            # 父分类 ID [原字段 'parent_cid']
                            "parent_category_id": 0,
                        },
                    ],
                }
        """
        url = route.EDIT_PRODUCT_CATEGORIES
        # 解析并验证参数
        args = {"categories": category}
        try:
            p = param.EditProductCategories.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.ProductCategories.model_validate(data)
