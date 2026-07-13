from io import BytesIO
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db.models.deletion import ProtectedError
from django.test import Client, override_settings
from django.urls import reverse
from PIL import Image

from apps.catalog.models import Category, DefectLevel, DefectType, Region
from apps.platform_settings.models import SensitiveWord
from apps.products.models import Favorite, Product, ProductImage, ProductReview
from apps.products.services import (
    review_product,
    submit_product,
    toggle_favorite,
)

User = get_user_model()
PASSWORD = "Harness-test-password-2026"


@pytest.fixture
def seller(db):
    return User.objects.create_user(
        username="seller", email="seller@example.com", password=PASSWORD
    )


@pytest.fixture
def buyer(db):
    return User.objects.create_user(
        username="buyer", email="buyer@example.com", password=PASSWORD
    )


@pytest.fixture
def product_dependencies(db):
    parent = Category.objects.create(name="数码", slug="digital")
    category = Category.objects.create(
        name="手机", slug="phones", parent=parent, sort_order=1
    )
    defect_level = DefectLevel.objects.create(
        code="severe", name="严重瑕疵", description="影响部分功能"
    )
    defect_type = DefectType.objects.create(name="屏幕碎裂")
    region = Region.objects.create(code="440300", name="深圳市")
    return category, defect_level, defect_type, region


@pytest.fixture
def product(seller, product_dependencies):
    category, defect_level, defect_type, region = product_dependencies
    item = Product.objects.create(
        seller=seller,
        category=category,
        defect_level=defect_level,
        region=region,
        title="屏幕碎裂手机",
        description="可开机，适合作为备用机。",
        defect_description="屏幕右上角碎裂。",
        functional_status="触控基本正常。",
        usage_history="已经过三位用户使用。",
        transfer_count=Product.TransferCount.THIRD,
        price="10.00",
        original_price="1000.00",
        purchase_channel="线下门店",
    )
    item.defect_types.add(defect_type)
    return item


def uploaded_image(name: str, color: str) -> SimpleUploadedFile:
    stream = BytesIO()
    Image.new("RGB", (32, 32), color).save(stream, format="PNG")
    return SimpleUploadedFile(name, stream.getvalue(), content_type="image/png")


def add_required_images(product: Product) -> None:
    ProductImage.objects.create(
        product=product, image="products/overall.png", image_type="overall"
    )
    ProductImage.objects.create(
        product=product, image="products/defect-1.png", image_type="defect"
    )
    ProductImage.objects.create(
        product=product, image="products/defect-2.png", image_type="defect"
    )


@pytest.mark.django_db
def test_submit_requires_complete_images_and_rejects_sensitive_words(product):
    with pytest.raises(ValidationError):
        submit_product(product=product)

    add_required_images(product)
    SensitiveWord.objects.create(word="备用机")
    with pytest.raises(ValidationError, match="敏感词"):
        submit_product(product=product)

    SensitiveWord.objects.update(is_enabled=False)
    submitted = submit_product(product=product)
    assert submitted.status == Product.Status.PENDING
    assert submitted.submitted_at is not None


@pytest.mark.django_db
def test_product_publish_web_flow(
    seller, product_dependencies, client: Client, tmp_path
):
    category, defect_level, defect_type, region = product_dependencies
    client.force_login(seller)
    data = {
        "title": "四手开裂耳机盒",
        "category": category.pk,
        "description": "可正常充电。",
        "defect_level": defect_level.pk,
        "defect_types": [defect_type.pk],
        "functional_status": "充电功能正常。",
        "usage_history": "多人使用，有明显磨损。",
        "transfer_count": Product.TransferCount.FOURTH,
        "price": "2.00",
        "region": region.pk,
        "shipping_method": Product.ShippingMethod.DELIVERY,
        "action": "submit",
        "images-TOTAL_FORMS": "3",
        "images-INITIAL_FORMS": "0",
        "images-MIN_NUM_FORMS": "0",
        "images-MAX_NUM_FORMS": "9",
        "images-0-image_type": ProductImage.ImageType.OVERALL,
        "images-0-caption": "整体",
        "images-0-sort_order": "0",
        "images-1-image_type": ProductImage.ImageType.DEFECT,
        "images-1-caption": "裂纹一",
        "images-1-sort_order": "1",
        "images-2-image_type": ProductImage.ImageType.DEFECT,
        "images-2-caption": "裂纹二",
        "images-2-sort_order": "2",
        "images-0-image": uploaded_image("overall.png", "white"),
        "images-1-image": uploaded_image("defect-1.png", "red"),
        "images-2-image": uploaded_image("defect-2.png", "blue"),
    }
    with override_settings(MEDIA_ROOT=tmp_path):
        response = client.post(reverse("products:product_create"), data)

    assert response.status_code == 302
    created = Product.objects.get(title="四手开裂耳机盒")
    assert created.status == Product.Status.PENDING
    assert created.original_price is None
    assert created.purchase_channel == ""
    assert created.defect_description == ""
    assert created.images.filter(image_type=ProductImage.ImageType.OVERALL).count() == 1
    assert created.images.filter(image_type=ProductImage.ImageType.DEFECT).count() == 2


@pytest.mark.django_db
def test_publish_form_lists_enabled_backend_configuration(seller, client: Client):
    root = Category.objects.create(name="后台一级类目", slug="admin-root")
    disabled = Category.objects.create(
        name="已停用类目", slug="disabled-root", is_enabled=False
    )
    level = DefectLevel.objects.create(
        code="backend-level", name="后台瑕疵等级", description="后台配置"
    )
    client.force_login(seller)

    response = client.get(reverse("products:product_create"))
    content = response.content.decode()

    assert response.status_code == 200
    assert root.name in content
    assert level.name in content
    assert disabled.name not in content
    assert 'value="overall"' in content
    assert '<select name="transfer_count"' in content
    assert '<select name="defect_level"' in content


@pytest.mark.django_db
def test_admin_can_add_product_and_it_is_published_without_review(
    seller, product_dependencies, client: Client
):
    category, defect_level, defect_type, region = product_dependencies
    administrator = User.objects.create_superuser(
        username="product-admin",
        email="product-admin@example.com",
        password=PASSWORD,
    )
    client.force_login(administrator)
    data = {
        "seller": seller.pk,
        "category": category.pk,
        "defect_level": defect_level.pk,
        "defect_types": [defect_type.pk],
        "region": region.pk,
        "title": "后台直接新增商品",
        "description": "后台运营新增。",
        "defect_description": "边角有明显磨损。",
        "functional_status": "主要功能正常。",
        "usage_history": "多人使用。",
        "transfer_count": Product.TransferCount.THIRD,
        "price": "5.00",
        "original_price": "100.00",
        "purchase_channel": "线下门店",
        "shipping_method": Product.ShippingMethod.DELIVERY,
        "status": Product.Status.DRAFT,
        "images-TOTAL_FORMS": "0",
        "images-INITIAL_FORMS": "0",
        "images-MIN_NUM_FORMS": "0",
        "images-MAX_NUM_FORMS": "1000",
        "_save": "保存",
    }

    response = client.post(reverse("admin:products_product_add"), data)

    assert response.status_code == 302
    created = Product.objects.get(title="后台直接新增商品")
    assert created.status == Product.Status.ON_SALE
    assert created.published_at is not None
    assert not created.reviews.exists()


@patch("apps.products.services.send_notification")
@pytest.mark.django_db
def test_review_state_machine_creates_immutable_log_and_notification(
    send_notification, product
):
    add_required_images(product)
    submit_product(product=product)
    reviewer = User.objects.create_superuser(
        username="reviewer", email="reviewer@example.com", password=PASSWORD
    )

    approved = review_product(product=product, reviewer=reviewer, approved=True)

    assert approved.status == Product.Status.ON_SALE
    assert approved.published_at is not None
    review = approved.reviews.get()
    assert review.result == ProductReview.Result.APPROVED
    with pytest.raises(ValidationError):
        review.delete()
    send_notification.assert_called_once()
    with pytest.raises(ValidationError):
        review_product(product=approved, reviewer=reviewer, approved=True)


@pytest.mark.django_db
def test_non_public_product_is_only_visible_to_owner_or_staff(
    seller, buyer, product, client: Client
):
    client.force_login(buyer)
    assert (
        client.get(reverse("products:product_detail", args=(product.pk,))).status_code
        == 404
    )

    client.force_login(seller)
    response = client.get(reverse("products:product_detail", args=(product.pk,)))
    assert response.status_code == 200
    assert "卖家预览" in response.content.decode()


@pytest.mark.django_db
def test_favorite_toggle_is_unique_and_owner_cannot_favorite(
    seller, buyer, product, client: Client
):
    product.status = Product.Status.ON_SALE
    product.save(update_fields=("status",))
    assert toggle_favorite(user=buyer, product=product) is True
    assert Favorite.objects.filter(user=buyer, product=product).count() == 1
    assert toggle_favorite(user=buyer, product=product) is False

    client.force_login(seller)
    response = client.post(reverse("products:favorite_toggle", args=(product.pk,)))
    assert response.status_code == 302
    assert not Favorite.objects.filter(user=seller, product=product).exists()


@pytest.mark.django_db
def test_public_product_detail_records_user_browsing(buyer, product, client: Client):
    product.status = Product.Status.ON_SALE
    product.save(update_fields=("status",))
    client.force_login(buyer)

    response = client.get(reverse("products:product_detail", args=(product.pk,)))

    assert response.status_code == 200
    product.refresh_from_db()
    assert product.view_count == 1
    assert product.view_records.get(user=buyer).view_count == 1


@pytest.mark.django_db
def test_disabled_or_frozen_seller_cannot_publish(product):
    add_required_images(product)
    product.seller.account_status = User.AccountStatus.FROZEN
    product.seller.is_active = False
    product.seller.save(update_fields=("account_status", "is_active"))

    with pytest.raises(ValidationError, match="账号状态"):
        submit_product(product=product)


@pytest.mark.django_db
def test_used_defect_tag_cannot_be_deleted(product):
    defect_type = product.defect_types.get()

    with pytest.raises(ProtectedError):
        defect_type.delete()
