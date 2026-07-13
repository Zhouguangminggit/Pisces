from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from apps.catalog.models import Category, DefectLevel, Region
from apps.platform_settings.models import (
    Announcement,
    Banner,
    ProductFAQ,
    RecommendationSlot,
)
from apps.platform_settings.services import active_announcements
from apps.products.discovery import products_for_slot
from apps.products.models import Product

User = get_user_model()
PASSWORD = "Harness-test-password-2026"


@pytest.fixture
def discovery_data(db):
    seller = User.objects.create_user(
        username="discovery-seller",
        email="discovery@example.com",
        password=PASSWORD,
    )
    root = Category.objects.create(name="数码", slug="digital")
    phones = Category.objects.create(name="手机", slug="phones", parent=root)
    audio = Category.objects.create(name="耳机", slug="audio", parent=root)
    defect = DefectLevel.objects.create(
        code="obvious", name="明显瑕疵", description="影响美观"
    )
    region = Region.objects.create(code="440100", name="广州市")

    def create_product(
        title: str,
        price: str,
        *,
        category=phones,
        status=Product.Status.ON_SALE,
        view_count=0,
        transfer_count=3,
    ):
        return Product.objects.create(
            seller=seller,
            category=category,
            defect_level=defect,
            region=region,
            title=title,
            description=f"{title} 商品描述",
            defect_description="外观存在明显划痕",
            functional_status="基础功能正常",
            usage_history="已经过多位用户使用",
            transfer_count=transfer_count,
            price=price,
            original_price="100.00",
            purchase_channel="测试渠道",
            status=status,
            view_count=view_count,
            published_at=timezone.now(),
        )

    cheap = create_product("低价碎屏手机", "1.00", view_count=10)
    popular = create_product("热门旧手机", "20.00", view_count=100, transfer_count=6)
    audio_product = create_product("开裂旧耳机", "5.00", category=audio)
    return {
        "seller": seller,
        "root": root,
        "phones": phones,
        "audio": audio,
        "defect": defect,
        "region": region,
        "cheap": cheap,
        "popular": popular,
        "audio_product": audio_product,
        "create_product": create_product,
    }


@pytest.mark.django_db
def test_active_announcement_respects_enable_and_time_window():
    now = timezone.now()
    active = Announcement.objects.create(title="生效公告", body="内容")
    Announcement.objects.create(
        title="过期公告", body="内容", ends_at=now - timedelta(seconds=1)
    )
    Announcement.objects.create(
        title="未来公告", body="内容", starts_at=now + timedelta(days=1)
    )
    Announcement.objects.create(title="停用公告", body="内容", is_enabled=False)

    assert list(active_announcements()) == [active]


@pytest.mark.django_db
def test_marketplace_home_displays_operations_and_metrics(
    discovery_data, client: Client
):
    Announcement.objects.create(title="防骗公告", body="请在平台内交易")
    Banner.objects.create(title="首页活动", image="operations/banner.png")
    RecommendationSlot.objects.create(
        code=RecommendationSlot.Code.ULTRA_LOW,
        title="几毛钱专区",
        strategy=RecommendationSlot.Strategy.LOWEST_PRICE,
        max_items=2,
    )

    response = client.get(reverse("home"))

    assert response.status_code == 200
    content = response.content.decode()
    assert "防骗公告" in content
    assert "首页活动" in content
    assert "几毛钱专区" in content
    assert "破损专区" in content
    assert "低价碎屏手机" in content
    assert response.context["metrics"]["saved_amount"] == 0
    assert discovery_data["root"].name in content


@pytest.mark.django_db
def test_product_search_filters_parent_category_and_sorts_price(
    discovery_data, client: Client
):
    response = client.get(
        reverse("products:product_list"),
        {
            "category": discovery_data["root"].pk,
            "min_price": "2",
            "sort": "price_asc",
            "view": "list",
        },
    )

    assert response.status_code == 200
    products = list(response.context["page"].object_list)
    assert [item.title for item in products] == ["开裂旧耳机", "热门旧手机"]
    assert response.context["view_mode"] == "list"


@pytest.mark.django_db
def test_product_search_supports_transfer_count_and_empty_fallback(
    discovery_data, client: Client
):
    six_plus = client.get(reverse("products:product_list"), {"transfer_count": "6"})
    assert [item.title for item in six_plus.context["page"].object_list] == [
        "热门旧手机"
    ]

    empty = client.get(reverse("products:product_list"), {"q": "不存在的商品关键词"})
    assert empty.context["page"].paginator.count == 0
    assert empty.context["fallback_products"]
    assert "没有找到符合条件的商品" in empty.content.decode()


@pytest.mark.django_db
def test_manual_recommendation_only_returns_on_sale_products(discovery_data):
    draft = discovery_data["create_product"](
        "草稿商品", "2.00", status=Product.Status.DRAFT
    )
    slot = RecommendationSlot.objects.create(
        code=RecommendationSlot.Code.NEWEST,
        title="人工推荐",
        strategy=RecommendationSlot.Strategy.MANUAL,
    )
    slot.products.add(discovery_data["popular"], draft)

    assert products_for_slot(slot) == [discovery_data["popular"]]


@pytest.mark.django_db
def test_product_detail_displays_faq_similar_products_and_seller_data(
    discovery_data, client: Client
):
    discovery_data["create_product"]("同价位旧手机", "1.20")
    ProductFAQ.objects.create(
        category=discovery_data["root"],
        question="碎屏会影响使用吗？",
        answer="请以商品功能状态和实拍为准。",
    )

    response = client.get(
        reverse(
            "products:product_detail",
            args=(discovery_data["cheap"].pk,),
        )
    )

    content = response.content.decode()
    assert response.status_code == 200
    assert "碎屏会影响使用吗？" in content
    assert "同价位旧手机" in content
    assert "卖家信用" in content
