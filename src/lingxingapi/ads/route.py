from __future__ import annotations

from lingxingapi.base.route import Route

# fmt: off
# 基础数据 ----------------------------------------------------------------------------------------------------------------------
# https://apidoc.lingxing.com/new/api-docs/newAd/baseData/dspAccountList/
AD_PROFILES: Route = Route("/basicOpen/baseData/account/list", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/baseData/portfolios/
PORTFOLIOS: Route = Route("/pb/openapi/newad/portfolios", readonly=True)

# . 基础数据 - Sponsored Products
# https://apidoc.lingxing.com/new/api-docs/newAd/baseData/spCampaigns/
SP_CAMPAIGNS: Route = Route("/pb/openapi/newad/spCampaigns", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/baseData/spAdGroups/
SP_AD_GROUPS: Route = Route("/pb/openapi/newad/spAdGroups", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/baseData/spProductAds/
SP_PRODUCTS: Route = Route("/pb/openapi/newad/spProductAds", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/baseData/spKeywords/
SP_KEYWORDS: Route = Route("/pb/openapi/newad/spKeywords", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/baseData/spTargets/
SP_TARGETS: Route = Route("/pb/openapi/newad/spTargets", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/baseData/spNegativeTargetsOrKeywords/
SP_NEGATIVE_TARGETING: Route = Route("/pb/openapi/newad/spNegativeTargetsOrKeywords", readonly=True)

# . 基础数据 - Sponsored Brands
# https://apidoc.lingxing.com/new/api-docs/newAd/baseData/hsaCampaigns/
SB_CAMPAIGNS: Route = Route("/pb/openapi/newad/hsaCampaigns", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/baseData/hsaAdGroups/
SB_AD_GROUPS: Route = Route("/pb/openapi/newad/hsaAdGroups", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/baseData/sbAdHasProductAds/
SB_CREATIVES: Route = Route("/pb/openapi/newad/hsaProductAds", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/baseData/sbTargeting/
SB_TARGETING: Route = Route("/pb/openapi/newad/sbTargeting", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/baseData/hsaNegativeKeywords/
SB_NEGATIVE_KEYWORDS: Route = Route("/pb/openapi/newad/hsaNegativeKeywords", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/baseData/hsaNegativeTargets/
SB_NEGATIVE_TARGETS: Route = Route("/pb/openapi/newad/hsaNegativeTargets", readonly=True)

# . 基础数据 - Sponsored Display
# https://apidoc.lingxing.com/new/api-docs/newAd/baseData/sdCampaigns/
SD_CAMPAIGNS: Route = Route("/pb/openapi/newad/sdCampaigns", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/baseData/sdAdGroups/
SD_AD_GROUPS: Route = Route("/pb/openapi/newad/sdAdGroups", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/baseData/sdProductAds/
SD_PRODUCTS: Route = Route("/pb/openapi/newad/sdProductAds", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/baseData/sdTargets/
SD_TARGETS: Route = Route("/pb/openapi/newad/sdTargets", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/baseData/sdNegativeTargets/
SD_NEGATIVE_TARGETS: Route = Route("/pb/openapi/newad/sdNegativeTargets", readonly=True)

# 报告 -------------------------------------------------------------------------------------------------------------------------
# . 报告 - Sponsored Products
# https://apidoc.lingxing.com/new/api-docs/newAd/report/spCampaignReports/
SP_CAMPAIGN_REPORTS: Route = Route("/pb/openapi/newad/spCampaignReports", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/spCampaignHourData/
SP_CAMPAIGN_HOUR_DATA: Route = Route("/pb/openapi/newad/spCampaignHourData", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/campaignPlacementReports/
SP_PLACEMENT_REPORTS: Route = Route("/pb/openapi/newad/campaignPlacementReports", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/spAdPlacementHourData/
SP_PLACEMENT_HOUR_DATA: Route = Route("/pb/openapi/newad/spAdPlacementHourData", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/spAdGroupReports/
SP_AD_GROUP_REPORTS: Route = Route("/pb/openapi/newad/spAdGroupReports", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/spAdGroupHourData/
SP_AD_GROUP_HOUR_DATA: Route = Route("/pb/openapi/newad/spAdGroupHourData", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/spProductAdReports/
SP_PRODUCT_REPORTS: Route = Route("/pb/openapi/newad/spProductAdReports", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/spAdvertiseHourData/
SP_PRODUCT_KEYWORD_HOUR_DATA: Route = Route("/pb/openapi/newad/spAdvertiseHourData", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/spKeywordReports/
SP_KEYWORD_REPORTS: Route = Route("/pb/openapi/newad/spKeywordReports", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/spTargetReports/
SP_TARGET_REPORTS: Route = Route("/pb/openapi/newad/spTargetReports", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/spTargetHourData/
SP_TARGET_HOUR_DATA: Route = Route("/pb/openapi/newad/spTargetHourData", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/queryWordReports/
SP_QUERY_REPORTS: Route = Route("/pb/openapi/newad/queryWordReports", readonly=True)

# . 报告 - Sponsored Brands
# https://apidoc.lingxing.com/new/api-docs/newAd/report/hsaCampaignReports/
SB_CAMPAIGN_REPORTS: Route = Route("/pb/openapi/newad/hsaCampaignReports", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/sbCampaignHourData/
SB_CAMPAIGN_HOUR_DATA: Route = Route("/pb/openapi/newad/sbCampaignHourData", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/hsaCampaignPlacementReports/
SB_PLACEMENT_REPORTS: Route = Route("/pb/openapi/newad/hsaCampaignPlacementReports", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/sbAdPlacementHourData/
SB_PLACEMENT_HOUR_DATA: Route = Route("/pb/openapi/newad/sbAdPlacementHourData", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/hsaAdGroupReports/
SB_AD_GROUP_REPORTS: Route = Route("/pb/openapi/newad/hsaAdGroupReports", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/sbAdGroupHourData/
SB_AD_GROUP_HOUR_DATA: Route = Route("/pb/openapi/newad/sbAdGroupHourData", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/listHsaProductAdReport/
SB_CREATIVE_REPORTS: Route = Route("/pb/openapi/newad/listHsaProductAdReport", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/listHsaTargetingReport/
SB_TARGETING_REPORTS: Route = Route("/pb/openapi/newad/listHsaTargetingReport", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/hsaQueryWordReports/
SB_QUERY_REPORTS: Route = Route("/pb/openapi/newad/hsaQueryWordReports", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/sbTargetHourData/
SB_TARGETING_HOUR_DATA: Route = Route("/pb/openapi/newad/sbTargetHourData", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/listHsaKeywordPlacementReport/
SB_KEYWORD_PLACEMENT_REPORTS: Route = Route("/pb/openapi/newad/listHsaKeywordPlacementReport", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/hsaPurchasedAsinReports/
SB_ASIN_ATTRIBUTION_REPORTS: Route = Route("/pb/openapi/newad/hsaPurchasedAsinReports", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/baseData/newadsbDivideAsinReports/
SB_COST_ALLOCATION_REPORTS: Route = Route("/pb/openapi/newad/sbDivideAsinReports", readonly=True)

# . 报告 - Sponsored Display
# https://apidoc.lingxing.com/new/api-docs/newAd/report/sdCampaignReports/
SD_CAMPAIGN_REPORTS: Route = Route("/pb/openapi/newad/sdCampaignReports", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/sdCampaignHourData/
SD_CAMPAIGN_HOUR_DATA: Route = Route("/pb/openapi/newad/sdCampaignHourData", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/sdAdGroupReports/
SD_AD_GROUP_REPORTS: Route = Route("/pb/openapi/newad/sdAdGroupReports", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/sdAdGroupHourData/
SD_AD_GROUP_HOUR_DATA: Route = Route("/pb/openapi/newad/sdAdGroupHourData", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/sdProductAdReports/
SD_PRODUCT_REPORTS: Route = Route("/pb/openapi/newad/sdProductAdReports", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/sdAdvertiseHourData/
SD_PRODUCT_HOUR_DATA: Route = Route("/pb/openapi/newad/sdAdvertiseHourData", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/sdTargetReports/
SD_TARGET_REPORTS: Route = Route("/pb/openapi/newad/sdTargetReports", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/sdTargetHourData/
SD_TARGET_HOUR_DATA: Route = Route("/pb/openapi/newad/sdTargetHourData", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/sdMatchTargetReports/
SD_MATCHED_TARGET_REPORTS: Route = Route("/pb/openapi/newad/sdMatchTargetReports", readonly=True)

# . 报告 - Demand-Side Platform (DSP)
# https://apidoc.lingxing.com/new/api-docs/newAd/report/dspReportOrderList/
DSP_REPORTS: Route = Route("/basicOpen/dspReport/order/list", readonly=True)


# 报表下载 ----------------------------------------------------------------------------------------------------------------------
# https://apidoc.lingxing.com/new/api-docs/newAd/reportDownload/abaReport/
DOWNLOAD_ABA_REPORT: Route = Route("/pb/openapi/newad/abaReport", readonly=True)

# 操作日志 ----------------------------------------------------------------------------------------------------------------------
# https://apidoc.lingxing.com/new/api-docs/newAd/apiLogStandard/
ADS_OPERATION_LOGS: Route = Route("/pb/openapi/newad/apiLogStandard", readonly=True)
