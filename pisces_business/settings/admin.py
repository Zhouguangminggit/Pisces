from django.templatetags.static import static
from django.urls import reverse_lazy


def admin_logo(_request):
    return static("accounts/brand/logo.png")


def admin_styles(_request):
    return static("admin/css/theme.css")


def can_manage_users(request):
    return request.user.has_perm("accounts.view_user")


def can_add_users(request):
    return request.user.has_perm("accounts.add_user")


def can_view_notifications(request):
    return request.user.has_perm("notifications_center.view_notificationpublication")


def can_publish_notifications(request):
    return request.user.has_perm("notifications_center.add_notificationpublication")


def can_view_blog_posts(request):
    return request.user.has_perm("blog.view_post")


def can_manage_blog_posts(request):
    return request.user.has_perm("blog.add_post")


def can_manage_ai_configs(request):
    return request.user.has_perm("ai_integration.add_aimodelconfig")


def can_view_ai_tasks(request):
    return request.user.has_perm("ai_integration.view_aigenerationtask")


def can_manage_catalog(request):
    return request.user.has_perm("catalog.view_category")


def can_manage_platform(request):
    return request.user.has_perm("platform_settings.view_platformsetting")


def can_manage_products(request):
    return request.user.has_perm("products.view_product")


def can_manage_orders(request):
    return request.user.has_perm("commerce.view_order")


def can_manage_after_sales(request):
    return request.user.has_perm("after_sales.view_refundrequest")


def can_manage_messaging(request):
    return request.user.has_perm("messaging.view_conversation")


UNFOLD = {
    "SITE_TITLE": "叠鱼 后台",
    "SITE_HEADER": "叠鱼",
    "SITE_SUBHEADER": "是兄弟就来叠一下",
    "SITE_URL": "/",
    "SITE_ICON": admin_logo,
    "SITE_SYMBOL": "deployed_code",
    "STYLES": [admin_styles],
    "DASHBOARD_CALLBACK": "apps.accounts.admin_dashboard.dashboard_callback",
    "BORDER_RADIUS": "8px",
    "COLORS": {
        "primary": {
            "50": "oklch(97.3% .014 252)",
            "100": "oklch(94.3% .030 252)",
            "200": "oklch(88.5% .060 252)",
            "300": "oklch(79.5% .110 252)",
            "400": "oklch(68.5% .170 252)",
            "500": "oklch(58.5% .215 252)",
            "600": "oklch(49.5% .215 252)",
            "700": "oklch(42.5% .185 252)",
            "800": "oklch(36.5% .145 252)",
            "900": "oklch(31.5% .110 252)",
            "950": "oklch(22.5% .075 252)",
        }
    },
    "SIDEBAR": {
        "show_search": True,
        "show_all_applications": False,
        "navigation": [
            {
                "title": "工作台",
                "separator": True,
                "collapsible": False,
                "items": [
                    {
                        "title": "数据概览",
                        "icon": "dashboard",
                        "link": reverse_lazy("admin:index"),
                    }
                ],
            },
            {
                "title": "用户管理",
                "separator": True,
                "collapsible": True,
                "items": [
                    {
                        "title": "用户列表",
                        "icon": "group",
                        "link": reverse_lazy("admin:accounts_user_changelist"),
                        "permission": can_manage_users,
                    },
                    {
                        "title": "新增用户",
                        "icon": "person_add",
                        "link": reverse_lazy("admin:accounts_user_add"),
                        "permission": can_add_users,
                    },
                    {
                        "title": "批量新增",
                        "icon": "group_add",
                        "link": reverse_lazy("admin:accounts_user_bulk_add"),
                        "permission": can_add_users,
                    },
                    {
                        "title": "实名认证审核",
                        "icon": "badge",
                        "link": reverse_lazy(
                            "admin:accounts_identityverification_changelist"
                        ),
                        "permission": can_manage_users,
                    },
                    {
                        "title": "信用账户",
                        "icon": "verified_user",
                        "link": reverse_lazy("admin:accounts_creditaccount_changelist"),
                        "permission": can_manage_users,
                    },
                    {
                        "title": "信用流水",
                        "icon": "history",
                        "link": reverse_lazy("admin:accounts_creditentry_changelist"),
                        "permission": can_manage_users,
                    },
                ],
            },
            {
                "title": "消息通知",
                "separator": True,
                "collapsible": True,
                "items": [
                    {
                        "title": "发布通知",
                        "icon": "send",
                        "link": reverse_lazy(
                            "admin:notifications_center_notificationpublication_add"
                        ),
                        "permission": can_publish_notifications,
                    },
                    {
                        "title": "发布记录",
                        "icon": "notifications",
                        "link": reverse_lazy(
                            "admin:notifications_center_notificationpublication_changelist"
                        ),
                        "permission": can_view_notifications,
                    },
                ],
            },
            {
                "title": "交易订单",
                "separator": True,
                "collapsible": True,
                "items": [
                    {
                        "title": "订单列表",
                        "icon": "receipt_long",
                        "link": reverse_lazy("admin:commerce_order_changelist"),
                        "permission": can_manage_orders,
                    },
                    {
                        "title": "结算批次",
                        "icon": "shopping_cart_checkout",
                        "link": reverse_lazy("admin:commerce_checkoutbatch_changelist"),
                        "permission": can_manage_orders,
                    },
                    {
                        "title": "支付流水",
                        "icon": "payments",
                        "link": reverse_lazy("admin:commerce_payment_changelist"),
                        "permission": can_manage_orders,
                    },
                    {
                        "title": "状态流水",
                        "icon": "timeline",
                        "link": reverse_lazy(
                            "admin:commerce_orderstatuslog_changelist"
                        ),
                        "permission": can_manage_orders,
                    },
                    {
                        "title": "物流管理",
                        "icon": "local_shipping",
                        "link": reverse_lazy("admin:commerce_shipment_changelist"),
                        "permission": can_manage_orders,
                    },
                    {
                        "title": "物流轨迹",
                        "icon": "route",
                        "link": reverse_lazy(
                            "admin:commerce_logisticsevent_changelist"
                        ),
                        "permission": can_manage_orders,
                    },
                    {
                        "title": "交易评价",
                        "icon": "reviews",
                        "link": reverse_lazy("admin:commerce_tradereview_changelist"),
                        "permission": can_manage_orders,
                    },
                ],
            },
            {
                "title": "私信与举报",
                "separator": True,
                "collapsible": True,
                "items": [
                    {
                        "title": "商品会话",
                        "icon": "forum",
                        "link": reverse_lazy("admin:messaging_conversation_changelist"),
                        "permission": can_manage_messaging,
                    },
                    {
                        "title": "举报待办",
                        "icon": "report",
                        "link": reverse_lazy("admin:messaging_report_changelist"),
                        "permission": can_manage_messaging,
                    },
                    {
                        "title": "消息证据",
                        "icon": "chat",
                        "link": reverse_lazy("admin:messaging_message_changelist"),
                        "permission": can_manage_messaging,
                    },
                    {
                        "title": "拉黑记录",
                        "icon": "person_off",
                        "link": reverse_lazy("admin:messaging_userblock_changelist"),
                        "permission": can_manage_messaging,
                    },
                ],
            },
            {
                "title": "退款售后",
                "separator": True,
                "collapsible": True,
                "items": [
                    {
                        "title": "仅退款申请",
                        "icon": "currency_exchange",
                        "link": reverse_lazy(
                            "admin:after_sales_refundrequest_changelist"
                        ),
                        "permission": can_manage_after_sales,
                    },
                    {
                        "title": "平台介入",
                        "icon": "gavel",
                        "link": reverse_lazy("admin:after_sales_appeal_changelist"),
                        "permission": can_manage_after_sales,
                    },
                    {
                        "title": "退款流水",
                        "icon": "receipt_long",
                        "link": reverse_lazy(
                            "admin:after_sales_refundtransaction_changelist"
                        ),
                        "permission": can_manage_after_sales,
                    },
                    {
                        "title": "处理记录",
                        "icon": "history",
                        "link": reverse_lazy(
                            "admin:after_sales_aftersalelog_changelist"
                        ),
                        "permission": can_manage_after_sales,
                    },
                ],
            },
            {
                "title": "商品管理",
                "separator": True,
                "collapsible": True,
                "items": [
                    {
                        "title": "商品列表与审核",
                        "icon": "inventory_2",
                        "link": reverse_lazy("admin:products_product_changelist"),
                        "permission": can_manage_products,
                    },
                    {
                        "title": "审核记录",
                        "icon": "fact_check",
                        "link": reverse_lazy("admin:products_productreview_changelist"),
                        "permission": can_manage_products,
                    },
                    {
                        "title": "收藏记录",
                        "icon": "favorite",
                        "link": reverse_lazy("admin:products_favorite_changelist"),
                        "permission": can_manage_products,
                    },
                    {
                        "title": "浏览记录",
                        "icon": "visibility",
                        "link": reverse_lazy("admin:products_productview_changelist"),
                        "permission": can_manage_products,
                    },
                ],
            },
            {
                "title": "运营管理",
                "separator": True,
                "collapsible": True,
                "items": [
                    {
                        "title": "首页 Banner",
                        "icon": "view_carousel",
                        "link": reverse_lazy(
                            "admin:platform_settings_banner_changelist"
                        ),
                        "permission": can_manage_platform,
                    },
                    {
                        "title": "平台公告",
                        "icon": "campaign",
                        "link": reverse_lazy(
                            "admin:platform_settings_announcement_changelist"
                        ),
                        "permission": can_manage_platform,
                    },
                    {
                        "title": "首页推荐位",
                        "icon": "recommend",
                        "link": reverse_lazy(
                            "admin:platform_settings_recommendationslot_changelist"
                        ),
                        "permission": can_manage_platform,
                    },
                    {
                        "title": "商品 FAQ",
                        "icon": "quiz",
                        "link": reverse_lazy(
                            "admin:platform_settings_productfaq_changelist"
                        ),
                        "permission": can_manage_platform,
                    },
                ],
            },
            {
                "title": "交易配置",
                "separator": True,
                "collapsible": True,
                "items": [
                    {
                        "title": "商品类目",
                        "icon": "category",
                        "link": reverse_lazy("admin:catalog_category_changelist"),
                        "permission": can_manage_catalog,
                    },
                    {
                        "title": "瑕疵等级",
                        "icon": "layers",
                        "link": reverse_lazy("admin:catalog_defectlevel_changelist"),
                        "permission": can_manage_catalog,
                    },
                    {
                        "title": "瑕疵类型",
                        "icon": "sell",
                        "link": reverse_lazy("admin:catalog_defecttype_changelist"),
                        "permission": can_manage_catalog,
                    },
                    {
                        "title": "商品属性",
                        "icon": "label",
                        "link": reverse_lazy("admin:catalog_attributetag_changelist"),
                        "permission": can_manage_catalog,
                    },
                    {
                        "title": "地区管理",
                        "icon": "location_on",
                        "link": reverse_lazy("admin:catalog_region_changelist"),
                        "permission": can_manage_catalog,
                    },
                    {
                        "title": "平台参数",
                        "icon": "settings",
                        "link": reverse_lazy(
                            "admin:platform_settings_platformsetting_changelist"
                        ),
                        "permission": can_manage_platform,
                    },
                    {
                        "title": "购买须知",
                        "icon": "policy",
                        "link": reverse_lazy(
                            "admin:platform_settings_purchasenotice_changelist"
                        ),
                        "permission": can_manage_platform,
                    },
                    {
                        "title": "敏感词",
                        "icon": "block",
                        "link": reverse_lazy(
                            "admin:platform_settings_sensitiveword_changelist"
                        ),
                        "permission": can_manage_platform,
                    },
                    {
                        "title": "功能开关",
                        "icon": "toggle_on",
                        "link": reverse_lazy(
                            "admin:platform_settings_featureflag_changelist"
                        ),
                        "permission": can_manage_platform,
                    },
                ],
            },
            {
                "title": "博客",
                "separator": True,
                "collapsible": True,
                "items": [
                    {
                        "title": "发布文章",
                        "icon": "edit_note",
                        "link": reverse_lazy("admin:blog_post_add"),
                        "permission": can_manage_blog_posts,
                    },
                    {
                        "title": "文章列表",
                        "icon": "article",
                        "link": reverse_lazy("admin:blog_post_changelist"),
                        "permission": can_view_blog_posts,
                    },
                    {
                        "title": "分类管理",
                        "icon": "folder",
                        "link": reverse_lazy("admin:blog_category_changelist"),
                        "permission": can_view_blog_posts,
                    },
                    {
                        "title": "标签管理",
                        "icon": "tag",
                        "link": reverse_lazy("admin:blog_tag_changelist"),
                        "permission": can_view_blog_posts,
                    },
                    {
                        "title": "作者管理",
                        "icon": "person",
                        "link": reverse_lazy("admin:blog_author_changelist"),
                        "permission": can_view_blog_posts,
                    },
                ],
            },
            {
                "title": "AI 集成",
                "separator": True,
                "collapsible": True,
                "items": [
                    {
                        "title": "模型配置",
                        "icon": "model_training",
                        "link": reverse_lazy(
                            "admin:ai_integration_aimodelconfig_changelist"
                        ),
                        "permission": can_manage_ai_configs,
                    },
                    {
                        "title": "生成任务",
                        "icon": "auto_awesome",
                        "link": reverse_lazy(
                            "admin:ai_integration_aigenerationtask_changelist"
                        ),
                        "permission": can_view_ai_tasks,
                    },
                ],
            },
        ],
    },
}
