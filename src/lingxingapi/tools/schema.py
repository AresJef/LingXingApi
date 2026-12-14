# -*- coding: utf-8 -*-
from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field, field_validator
from lingxingapi.base.schema import ResponseV1, ResponseV1TraceId, FlattenDataRecords
from lingxingapi.fields import IntOrNone2Zero, FloatOrNone2Zero, StrOrNone2Blank


# 工具数据 ----------------------------------------------------------------------------------------------------------------------
# . Monitor Keywords
class MonitorKeyword(BaseModel):
    """关键词监控记录。"""

    # 监控信息
    monitor_id: int = Field(
        description="关键词监控记录 ID。 [原字段 'id']",
        examples=[800004],
        # - - - - - - - - - -
        validation_alias="id",
    )
    monitor_country: str = Field(
        description="监控所在国家或地区。 [原字段 'country']",
        examples=["美国"],
        # - - - - - - - - - -
        validation_alias="country",
    )
    monitor_city: str = Field(
        description="监控邮编对应的城市。 [原字段 'postcode_name']",
        examples=["New york"],
        # - - - - - - - - - -
        validation_alias="postcode_name",
    )
    monitor_postcode: str = Field(
        description="监控使用的邮编或地区标识。 [原字段 'postcode']",
        examples=["10008"],
        # - - - - - - - - - -
        validation_alias="postcode",
    )
    monitor_type: int = Field(
        description="监控终端：1 电脑端，2 移动端。 [原字段 'type']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="type",
    )
    monitor_creator_name: str = Field(
        description="创建这条关键词监控记录的用户姓名。 [原字段 'creator']",
        examples=["示例员工03"],
        # - - - - - - - - - -
        validation_alias="creator",
    )
    monitor_user_names: list[str] = Field(
        description="负责这条关键词监控的用户姓名列表。 [原字段 'monitors']",
        examples=[["示例员工03"]],
        # - - - - - - - - - -
        validation_alias="monitors",
    )
    monitor_asin_create_time: str = Field(
        description="ASIN 监控的创建时间。 [原字段 'asin_create_time']",
        examples=["2025-10-21 15:35"],
        # - - - - - - - - - -
        validation_alias="asin_create_time",
    )
    monitor_keyword_create_time: str = Field(
        description="关键词开始监控的时间；按日期筛选时使用此时间。 [原字段 'create_time']",
        examples=["2025-10-30 14:14"],
        # - - - - - - - - - -
        validation_alias="create_time",
    )
    monitor_update_time: str = Field(
        description="监控更新时间。 [原字段 'monitor_time']",
        examples=["2026-11-30 12:00"],
        # - - - - - - - - - -
        validation_alias="monitor_time",
    )

    # 监控对象
    keyword: str = Field(
        description="被监控的关键词。 [原字段 'key_word']",
        examples=["示例关键词02"],
        # - - - - - - - - - -
        validation_alias="key_word",
    )
    keyword_count: int = Field(
        description="该 ASIN 的关键词监控记录总数，不是去重后的关键词数或本页条数。 [原字段 'keyword_num']",
        examples=[128],
        # - - - - - - - - - -
        validation_alias="keyword_num",
    )
    keyword_note: str = Field(
        description="关键词备注。 [原字段 'keyword_remark']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="keyword_remark",
    )
    asin: str = Field(
        description="被监控的 ASIN。",
        examples=["TESTASIN02"],
    )
    asin_note: str = Field(
        description="被监控 ASIN 的备注。 [原字段 'asin_remark']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="asin_remark",
    )
    parent_asin: str = Field(
        description="被监控 ASIN 对应的父 ASIN。",
        examples=[""],
    )
    title: str = Field(
        description="被监控 ASIN 的商品标题。",
        examples=[""],
    )

    # 关键词排名
    rank_type: int = Field(
        description="关键词排名类型：0 自然排名，1 广告排名。 [原字段 'is_sponsored']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="is_sponsored",
    )
    keyword_rank: int = Field(
        description="关键词总排名；1000 表示未进前 6 页。 [原字段 'rank']",
        examples=[1000],
        # - - - - - - - - - -
        validation_alias="rank",
    )
    keyword_rank_desc: str = Field(
        description="关键词排名说明。 [原字段 'rank_text']",
        examples=["-(未进前6页)"],
        # - - - - - - - - - -
        validation_alias="rank_text",
    )
    keyword_page: int = Field(
        description="关键词排名所在的搜索结果页，不是接口分页；1000 表示未进前 6 页。 [原字段 'page']",
        examples=[1000],
        # - - - - - - - - - -
        validation_alias="page",
    )
    keyword_page_rank: int = Field(
        description="关键词在该页内的排名；0 表示获取中，1000 表示未进前 6 页。 [原字段 'current_page_rank']",
        examples=[1000],
        # - - - - - - - - - -
        validation_alias="current_page_rank",
    )

    # SBV 排名
    sbv_page: int = Field(
        description="SBV 广告排名页；0 表示获取中，1000 表示未进前 6 页，-1 表示没有 SBV 排名。",
        examples=[1000],
        # - - - - - - - - - -
        validation_alias="sbv_page",
    )
    sbv_rank_desc: str = Field(
        description="SBV 广告排名说明。 [原字段 'sbv_text']",
        examples=["未进前6页"],
        # - - - - - - - - - -
        validation_alias="sbv_text",
    )


class MonitorKeywords(ResponseV1):
    """关键词监控列表。"""

    data: list[MonitorKeyword] = Field(
        description="本页的关键词监控记录。",
        examples=[[{
            "monitor_id": 800004,
            "monitor_country": "美国",
            "monitor_city": "New york",
            "monitor_postcode": "10008",
            "monitor_type": 1,
            "monitor_creator_name": "示例员工03",
            "monitor_user_names": ["示例员工03"],
            "monitor_asin_create_time": "2025-10-21 15:35",
            "monitor_keyword_create_time": "2025-10-30 14:14",
            "monitor_update_time": "2026-11-30 12:00",
            "keyword": "示例关键词02",
            "keyword_count": 128,
            "keyword_note": "",
            "asin": "TESTASIN02",
            "asin_note": "",
            "parent_asin": "",
            "title": "",
            "rank_type": 1,
            "keyword_rank": 1000,
            "keyword_rank_desc": "-(未进前6页)",
            "keyword_page": 1000,
            "keyword_page_rank": 1000,
            "sbv_page": 1000,
            "sbv_rank_desc": "未进前6页",
        }]],
    )


# . Monitor Asins
class SubcategoryRank(BaseModel):
    """竞品小类目排名。"""

    subcategory: str = Field(
        description="亚马逊小类目名称。 [原字段 'small_category_text']",
        examples=['Tintenpatronen für Tintenstrahldrucker'],
        # - - - - - - - - - -
        validation_alias="small_category_text",
    )
    subcategory_rank: int = Field(
        description="当前的亚马逊小类目排名。 [原字段 'small_rank']",
        examples=[35],
        # - - - - - - - - - -
        validation_alias="small_rank",
    )
    subcategory_initial_rank: int = Field(
        description="添加监控后首次采集的亚马逊小类目排名。 [原字段 'init_small_rank']",
        examples=[44],
        # - - - - - - - - - -
        validation_alias="init_small_rank",
    )


class MonitorAsinCategory(BaseModel):
    """在领星中为竞品设置的分类。"""

    category_name: str = Field(
        description="竞品分类名称。",
        examples=["分类1"],
    )


class MonitorAsin(BaseModel):
    """竞品监控记录。"""

    # 监控信息
    monitor_status: int = Field(
        description="竞品监控状态：0 暂停监控，1 监控中。",
        examples=[1],
    )
    monitor_level: str = Field(
        description="竞品等级，取值为 A、B、C 或 D；未分级时为空字符串。 [原字段 'level_name']",
        examples=['A'],
        # - - - - - - - - - -
        validation_alias="level_name",
    )
    monitor_creator_id: str = Field(
        description="创建这条竞品监控记录的用户 ID。 [原字段 'creator_uid']",
        examples=['80000001'],
        # - - - - - - - - - -
        validation_alias="creator_uid",
    )
    monitor_creator_name: str = Field(
        description="创建这条竞品监控记录的用户姓名。 [原字段 'creator']",
        examples=['示例员工01'],
        # - - - - - - - - - -
        validation_alias="creator",
    )
    monitor_user_ids: list[str] = Field(
        description="负责这条竞品监控的用户 ID 列表。 [原字段 'monitor_uids']",
        examples=[['80000001']],
        # - - - - - - - - - -
        validation_alias="monitor_uids",
    )
    latest_update_events: list[str] = Field(
        description="最近一次变动涉及的事项，例如 Buy Box 价格、标题或图片。 [原字段 'last_update_event']",
        examples=[['Buybox价格']],
        # - - - - - - - - - -
        validation_alias="last_update_event",
    )

    # 监控对象
    mid: int = Field(
        description="领星站点 ID。",
        examples=[5],
    )
    asin: str = Field(
        description="被监控竞品的 ASIN。",
        examples=['TESTASIN01'],
    )
    parent_asin: StrOrNone2Blank = Field(
        description="竞品对应的父 ASIN。 [原字段 'parent']",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="parent",
    )
    child_asins: list[str] = Field(
        description="竞品关联的子 ASIN 列表。 [原字段 'children']",
        examples=[[]],
        # - - - - - - - - - -
        validation_alias="children",
    )
    title: str = Field(
        description="竞品的商品标题。",
        examples=['示例竞品01'],
    )
    asin_url: StrOrNone2Blank = Field(
        description="竞品的亚马逊商品页链接。",
        examples=['https://www.amazon.de/dp/TESTASIN01'],
    )
    search_term: str = Field(
        description="竞品的搜索词。",
        examples=[''],
    )

    # 商品价格
    price: FloatOrNone2Zero = Field(
        description="竞品的商品价格。",
        examples=[29.96],
    )
    list_price: FloatOrNone2Zero = Field(
        description="亚马逊商品页显示的划线标价。",
        examples=[35.99],
    )
    price_currency_symbol: StrOrNone2Blank = Field(
        description="商品价格的货币符号。 [原字段 'currency']",
        examples=['€'],
        # - - - - - - - - - -
        validation_alias="currency",
    )

    # Buy Box 与平均价格
    buybox_price: FloatOrNone2Zero = Field(
        description="当前 Buy Box 价格。",
        examples=[29.96],
    )
    buybox_initial_price: FloatOrNone2Zero = Field(
        description="添加监控后首次采集的 Buy Box 价格。 [原字段 'init_buybox_price']",
        examples=[32.99],
        # - - - - - - - - - -
        validation_alias="init_buybox_price",
    )
    buybox_currency_symbol: StrOrNone2Blank = Field(
        description="当前 Buy Box 价格的货币符号。 [原字段 'buybox_currency']",
        examples=['€'],
        # - - - - - - - - - -
        validation_alias="buybox_currency",
    )
    buybox_price_usd: FloatOrNone2Zero = Field(
        description="以美元表示的当前 Buy Box 价格。 [原字段 'buybox_usd_price']",
        examples=[33.38],
        # - - - - - - - - - -
        validation_alias="buybox_usd_price",
    )
    avg_price_30d: FloatOrNone2Zero = Field(
        description="领星返回的竞品平均价格。 [原字段 'avg_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="avg_price",
    )
    avg_price_currency_symbol: StrOrNone2Blank = Field(
        description="竞品平均价格的货币符号。 [原字段 'avg_currency']",
        examples=['$'],
        # - - - - - - - - - -
        validation_alias="avg_currency",
    )

    # 销量与评价
    sales_qty_30d: IntOrNone2Zero = Field(
        description="领星根据亚马逊商品页的购买人数提示估算的竞品近 30 天销量，不是实际成交件数。 [原字段 'bought_num']",
        examples=[2000],
        # - - - - - - - - - -
        validation_alias="bought_num",
    )
    review_stars: StrOrNone2Blank = Field(
        description="竞品的评价星级。 [原字段 'star']",
        examples=['4.2'],
        # - - - - - - - - - -
        validation_alias="star",
    )
    review_count: StrOrNone2Blank = Field(
        description="竞品的评价数量。 [原字段 'review_num']",
        examples=['1451'],
        # - - - - - - - - - -
        validation_alias="review_num",
    )

    # 类目排名
    category: StrOrNone2Blank = Field(
        description="竞品的亚马逊大类目名称。 [原字段 'big_category']",
        examples=['Computer & Zubehör'],
        # - - - - - - - - - -
        validation_alias="big_category",
    )
    category_rank: StrOrNone2Blank = Field(
        description="竞品当前的亚马逊大类目排名。 [原字段 'big_category_rank']",
        examples=['368'],
        # - - - - - - - - - -
        validation_alias="big_category_rank",
    )
    category_initial_rank: IntOrNone2Zero = Field(
        description="添加监控后首次采集的亚马逊大类目排名。 [原字段 'init_big_category_rank']",
        examples=[355],
        # - - - - - - - - - -
        validation_alias="init_big_category_rank",
    )
    subcategories: list[SubcategoryRank] = Field(
        description="竞品的亚马逊小类目及对应排名。 [原字段 'small_ranks']",
        examples=[[{'subcategory': 'Tintenpatronen für Tintenstrahldrucker', 'subcategory_rank': 35, 'subcategory_initial_rank': 44}]],
        # - - - - - - - - - -
        validation_alias="small_ranks",
    )

    # 卖家数量
    fba_seller_count: IntOrNone2Zero = Field(
        description="当前 FBA 卖家数量。 [原字段 'fba_seller_num']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="fba_seller_num",
    )
    fba_seller_initial_count: IntOrNone2Zero = Field(
        description="添加监控后首次采集的 FBA 卖家数量。 [原字段 'init_fba_seller_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="init_fba_seller_num",
    )
    fbm_seller_count: IntOrNone2Zero = Field(
        description="当前 FBM 卖家数量。 [原字段 'fbm_seller_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="fbm_seller_num",
    )
    fbm_seller_initial_count: IntOrNone2Zero = Field(
        description="添加监控后首次采集的 FBM 卖家数量。 [原字段 'init_fbm_seller_num']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="init_fbm_seller_num",
    )

    # 商品资料
    image_url: StrOrNone2Blank = Field(
        description="竞品主图链接。 [原字段 'main_image']",
        examples=['https://example.com/images/monitor-asin-00.jpg'],
        # - - - - - - - - - -
        validation_alias="main_image",
    )
    images: list[str] = Field(
        description="竞品轮播图链接列表。 [原字段 'thumbnail']",
        examples=[['https://example.com/images/monitor-asin-01.jpg']],
        # - - - - - - - - - -
        validation_alias="thumbnail",
    )
    bullet_points: list[str] = Field(
        description="竞品的商品要点列表。 [原字段 'featurebullets']",
        examples=[['示例商品要点01']],
        # - - - - - - - - - -
        validation_alias="featurebullets",
    )
    item_weight: StrOrNone2Blank = Field(
        description="竞品商品的重量。",
        examples=[''],
    )
    product_dimensions: str = Field(
        description="竞品商品的尺寸。",
        examples=[''],
    )
    asin_categories: list[MonitorAsinCategory] = Field(
        description="在领星中为竞品设置的分类。 [原字段 'category_list']",
        examples=[[{"category_name": "分类1"}]],
        # - - - - - - - - - -
        validation_alias="category_list",
    )


class MonitorAsins(ResponseV1):
    """竞品监控列表。"""

    data: list[MonitorAsin] = Field(
        description="本页返回的竞品监控记录。",
        examples=[[{'monitor_status': 1,
           'monitor_level': 'A',
           'monitor_creator_id': '80000001',
           'monitor_creator_name': '示例员工01',
           'monitor_user_ids': ['80000001'],
           'latest_update_events': ['Buybox价格'],
           'mid': 5,
           'asin': 'TESTASIN01',
           'parent_asin': '',
           'child_asins': [],
           'title': '示例竞品01',
           'asin_url': 'https://www.amazon.de/dp/TESTASIN01',
           'search_term': '',
           'price': 29.96,
           'list_price': 35.99,
           'price_currency_symbol': '€',
           'buybox_price': 29.96,
           'buybox_initial_price': 32.99,
           'buybox_currency_symbol': '€',
           'buybox_price_usd': 33.38,
           'avg_price_30d': 0.0,
           'avg_price_currency_symbol': '$',
           'sales_qty_30d': 2000,
           'review_stars': '4.2',
           'review_count': '1451',
           'category': 'Computer & Zubehör',
           'category_rank': '368',
           'category_initial_rank': 355,
           'subcategories': [{'subcategory': 'Tintenpatronen für Tintenstrahldrucker',
                              'subcategory_rank': 35,
                              'subcategory_initial_rank': 44}],
           'fba_seller_count': 1,
           'fba_seller_initial_count': 0,
           'fbm_seller_count': 0,
           'fbm_seller_initial_count': 0,
           'image_url': 'https://example.com/images/monitor-asin-00.jpg',
           'images': ['https://example.com/images/monitor-asin-01.jpg'],
           'bullet_points': ['示例商品要点01'],
           'item_weight': '',
           'product_dimensions': '',
           'asin_categories': [{'category_name': '分类1'}]}]],
    )


# . Product Alerts
class ProductAlertSku(BaseModel):
    """商品预警消息关联的本地商品。"""

    lsku: str = Field(
        description="本地商品 SKU。 [原字段 'local_sku']",
        examples=["HO"],
        # - - - - - - - - - -
        validation_alias="local_sku",
    )
    product_name: str = Field(
        description="本地商品名称。 [原字段 'local_name']",
        examples=["示例本地商品"],
        # - - - - - - - - - -
        validation_alias="local_name",
    )


class ProductAlert(BaseModel):
    """单条商品预警消息。"""

    # 预警信息
    alert_id: int = Field(
        description="领星预警消息 ID。 [原字段 'message_id']",
        examples=[906327600703779312],
        # - - - - - - - - - -
        validation_alias="message_id",
    )
    alert_model_id: int = Field(
        description="领星预警模型 ID。 [原字段 'model_id']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="model_id",
    )
    alert_model_name: str = Field(
        description="领星预警模型名称。 [原字段 'model_name']",
        examples=["Listing 调价"],
        # - - - - - - - - - -
        validation_alias="model_name",
    )
    alert_rule_id: int = Field(
        description="触发该消息的预警规则 ID。 [原字段 'rule_id']",
        examples=[906204786149642240],
        # - - - - - - - - - -
        validation_alias="rule_id",
    )
    alert_rule_name: str = Field(
        description="触发该消息的预警规则名称。 [原字段 'rule_name']",
        examples=["示例调价规则"],
        # - - - - - - - - - -
        validation_alias="rule_name",
    )
    alert_metric: str = Field(
        description="预警规则监控的指标。 [原字段 'metric']",
        examples=["monitor_listing_price"],
        # - - - - - - - - - -
        validation_alias="metric",
    )
    alert_time: StrOrNone2Blank = Field(
        description="预警时间。 [原字段 'monitor_time']",
        examples=["2023-08-11"],
        # - - - - - - - - - -
        validation_alias="monitor_time",
    )

    # 商品信息
    asin: str = Field(
        description="商品 ASIN；父 ASIN 变更预警中为父 ASIN。",
        examples=["B09MT9BKGH"],
    )
    title: str = Field(
        description="商品标题。",
        examples=["示例商品"],
    )
    country: str = Field(
        description="商品所在国家或地区的名称。",
        examples=["美国"],
    )
    asin_url: str = Field(
        description="商品 ASIN 页面地址。",
        examples=["https://example.com/dp/B09MT9BKGH"],
    )
    image_url: str = Field(
        description="商品图片地址。",
        examples=["https://example.com/images/product.jpg"],
    )
    skus: list[ProductAlertSku] = Field(
        description="对应的本地商品列表。 [原字段 'sku_list']",
        examples=[[{"lsku": "HO", "product_name": "示例本地商品"}]],
        # - - - - - - - - - -
        validation_alias="sku_list",
    )

    # 通知信息
    notification_time: str = Field(
        description="领星发送提醒的时间。 [原字段 'notify_time']",
        examples=["2023-06-25 16:50:41"],
        # - - - - - - - - - -
        validation_alias="notify_time",
    )
    notification_methods: str = Field(
        description="提醒方式说明；多种方式可在同一个字符串中返回。 [原字段 'notify_way_str']",
        examples=["站内消息,强提醒"],
        # - - - - - - - - - -
        validation_alias="notify_way_str",
    )
    recipient_id: int = Field(
        description="消息接收人 ID。 [原字段 'receive_uid']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="receive_uid",
    )
    recipient_name: str = Field(
        description="消息接收人名称。 [原字段 'receiver']",
        examples=["示例接收人"],
        # - - - - - - - - - -
        validation_alias="receiver",
    )

    # 消息状态
    handling_status: int = Field(
        description="消息处理状态：0 待处理，1 已处理。 [原字段 'handle_status']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="handle_status",
    )
    handling_status_desc: str = Field(
        description="消息处理状态说明。 [原字段 'handle_status_str']",
        examples=["待处理"],
        # - - - - - - - - - -
        validation_alias="handle_status_str",
    )
    read_status: int = Field(
        description="消息阅读状态：0 未读，1 已读。",
        examples=[0],
    )
    read_status_desc: str = Field(
        description="消息阅读状态说明。 [原字段 'read_status_str']",
        examples=["未读"],
        # - - - - - - - - - -
        validation_alias="read_status_str",
    )


class ProductAlerts(ResponseV1):
    """商品预警消息列表。"""

    data: list[ProductAlert] = Field(
        description="本页商品预警消息。",
        examples=[[{'alert_id': 906327600703779312,
                    'alert_model_id': 1,
                    'alert_model_name': 'Listing 调价',
                    'alert_rule_id': 906204786149642240,
                    'alert_rule_name': '示例调价规则',
                    'alert_metric': 'monitor_listing_price',
                    'alert_time': '2023-08-11',
                    'asin': 'B09MT9BKGH',
                    'title': '示例商品',
                    'country': '美国',
                    'asin_url': 'https://example.com/dp/B09MT9BKGH',
                    'image_url': 'https://example.com/images/product.jpg',
                    'skus': [{'lsku': 'HO', 'product_name': '示例本地商品'}],
                    'notification_time': '2023-06-25 16:50:41',
                    'notification_methods': '站内消息,强提醒',
                    'recipient_id': 1,
                    'recipient_name': '示例接收人',
                    'handling_status': 0,
                    'handling_status_desc': '待处理',
                    'read_status': 0,
                    'read_status_desc': '未读'}]],
    )


# . Inventory Alerts
class InventoryAlert(BaseModel):
    """单条库存预警消息。"""

    # 预警信息
    alert_id: int = Field(
        description="领星预警消息 ID。 [原字段 'message_id']",
        examples=[906377395097195176],
        # - - - - - - - - - -
        validation_alias="message_id",
    )
    alert_model_id: int = Field(
        description="领星预警模型 ID。 [原字段 'model_id']",
        examples=[4],
        # - - - - - - - - - -
        validation_alias="model_id",
    )
    alert_model_name: str = Field(
        description="领星预警模型名称。 [原字段 'model_name']",
        examples=["本地库存预警"],
        # - - - - - - - - - -
        validation_alias="model_name",
    )
    alert_metric_desc: str = Field(
        description="预警规则监控指标的说明。 [原字段 'monitor_type_str']",
        examples=["可用库存+待检量"],
        # - - - - - - - - - -
        validation_alias="monitor_type_str",
    )
    alert_time: str = Field(
        description="预警时间。 [原字段 'monitor_time']",
        examples=["2023-11-13"],
        # - - - - - - - - - -
        validation_alias="monitor_time",
    )

    # 监控对象类型
    product_type: int = Field(
        description="监控对象类型：2 按 MSKU，3 按 SKU、仓库、店铺和 FNSKU 的组合。",
        examples=[3],
    )
    product_type_desc: str = Field(
        description="监控对象类型说明。 [原字段 'product_type_str']",
        examples=["SKU+仓库+店铺+FNSKU"],
        # - - - - - - - - - -
        validation_alias="product_type_str",
    )

    # 通知信息
    notification_time: str = Field(
        description="领星发送提醒的时间。 [原字段 'notify_time']",
        examples=["2023-11-13 09:45:29"],
        # - - - - - - - - - -
        validation_alias="notify_time",
    )
    notification_methods: str = Field(
        description="发送这条提醒的方式。 [原字段 'notify_way_str']",
        examples=["站内消息"],
        # - - - - - - - - - -
        validation_alias="notify_way_str",
    )
    recipient_id: int = Field(
        description="消息接收人 ID。 [原字段 'receive_uid']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="receive_uid",
    )
    recipient_name: str = Field(
        description="消息接收人名称。 [原字段 'receiver']",
        examples=["示例接收人"],
        # - - - - - - - - - -
        validation_alias="receiver",
    )

    # 消息状态
    handling_status: int = Field(
        description="消息处理状态：0 待处理，1 已处理。 [原字段 'handle_status']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="handle_status",
    )
    handling_status_desc: str = Field(
        description="消息处理状态说明。 [原字段 'handle_status_str']",
        examples=["待处理"],
        # - - - - - - - - - -
        validation_alias="handle_status_str",
    )
    read_status: int = Field(
        description="消息阅读状态：0 未读，1 已读。",
        examples=[0],
    )
    read_status_desc: str = Field(
        description="消息阅读状态说明。 [原字段 'read_status_str']",
        examples=["未读"],
        # - - - - - - - - - -
        validation_alias="read_status_str",
    )


class InventoryAlerts(ResponseV1):
    """库存预警消息列表。"""

    data: list[InventoryAlert] = Field(
        description="本页库存预警消息。",
        examples=[[{'alert_id': 906377395097195176,
                    'alert_model_id': 4,
                    'alert_model_name': '本地库存预警',
                    'alert_metric_desc': '可用库存+待检量',
                    'alert_time': '2023-11-13',
                    'product_type': 3,
                    'product_type_desc': 'SKU+仓库+店铺+FNSKU',
                    'notification_time': '2023-11-13 09:45:29',
                    'notification_methods': '站内消息',
                    'recipient_id': 1,
                    'recipient_name': '示例接收人',
                    'handling_status': 0,
                    'handling_status_desc': '待处理',
                    'read_status': 0,
                    'read_status_desc': '未读'}]],
    )
