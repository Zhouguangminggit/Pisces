from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from apps.notifications_center.services import send_notification
from apps.platform_settings.models import SensitiveWord

from .models import Favorite, Product, ProductReview, ProductView


def _matched_sensitive_words(product: Product) -> list[str]:
    content = " ".join(
        (
            product.title,
            product.description,
            product.defect_description,
            product.functional_status,
            product.usage_history,
        )
    ).lower()
    return [
        word
        for word in SensitiveWord.objects.filter(is_enabled=True).values_list(
            "word", flat=True
        )
        if word.lower() in content
    ]


def validate_product_submission(product: Product) -> None:
    product.full_clean(exclude=("seller",))
    if product.seller.account_status != product.seller.AccountStatus.NORMAL:
        raise ValidationError("当前账号状态不允许发布商品。")
    parent = product.category.parent
    if not product.category.is_enabled or (
        parent is not None and not parent.is_enabled
    ):
        raise ValidationError("所选商品类目已停用。")
    if not product.defect_level.is_enabled:
        raise ValidationError("所选瑕疵等级已停用。")
    if not product.region.is_enabled:
        raise ValidationError("所选地区已停用。")
    matched = _matched_sensitive_words(product)
    if matched:
        raise ValidationError(f"商品内容包含敏感词：{'、'.join(matched)}")
    if product.pk:
        overall = product.images.filter(image_type="overall").count()
        defects = product.images.filter(image_type="defect").count()
        if overall < 1 or defects < 2:
            raise ValidationError("至少需要 1 张整体图和 2 张瑕疵特写图。")


@transaction.atomic
def submit_product(*, product: Product) -> Product:
    product = Product.objects.select_for_update().get(pk=product.pk)
    if product.status not in {
        Product.Status.DRAFT,
        Product.Status.REJECTED,
        Product.Status.ON_SALE,
        Product.Status.OFF_SHELF,
    }:
        raise ValidationError("当前商品状态不能提交审核。")
    validate_product_submission(product)
    product.status = Product.Status.PENDING
    product.rejection_reason = ""
    product.violation_reason = ""
    product.submitted_at = timezone.now()
    product.reviewed_at = None
    product.save(
        update_fields=(
            "status",
            "rejection_reason",
            "violation_reason",
            "submitted_at",
            "reviewed_at",
            "updated_at",
        )
    )
    return product


@transaction.atomic
def review_product(
    *,
    product: Product,
    reviewer,
    approved: bool,
    reason: str = "",
) -> Product:
    product = Product.objects.select_for_update().get(pk=product.pk)
    if product.status != Product.Status.PENDING:
        raise ValidationError("只有待审核商品可以处理。")
    if not approved and not reason.strip():
        raise ValidationError("驳回商品时必须填写原因。")
    now = timezone.now()
    product.status = Product.Status.ON_SALE if approved else Product.Status.REJECTED
    product.rejection_reason = "" if approved else reason.strip()
    product.reviewed_at = now
    product.published_at = now if approved else None
    product.save(
        update_fields=(
            "status",
            "rejection_reason",
            "reviewed_at",
            "published_at",
            "updated_at",
        )
    )
    ProductReview.objects.create(
        product=product,
        reviewer=reviewer,
        result=(
            ProductReview.Result.APPROVED if approved else ProductReview.Result.REJECTED
        ),
        reason=product.rejection_reason,
    )
    send_notification(
        actor=reviewer,
        recipients=product.seller,
        title="商品审核已通过" if approved else "商品审核未通过",
        body=product.rejection_reason,
        target_path=f"/products/{product.pk}/",
        action_object=product,
    )
    return product


@transaction.atomic
def take_product_off_shelf(
    *,
    product: Product,
    reviewer,
    reason: str,
    violation: bool = False,
) -> Product:
    product = Product.objects.select_for_update().get(pk=product.pk)
    if product.status != Product.Status.ON_SALE:
        raise ValidationError("只有在售商品可以下架。")
    if not reason.strip():
        raise ValidationError("下架商品必须填写原因。")
    product.status = Product.Status.VIOLATION if violation else Product.Status.OFF_SHELF
    product.violation_reason = reason.strip() if violation else ""
    product.save(update_fields=("status", "violation_reason", "updated_at"))
    ProductReview.objects.create(
        product=product,
        reviewer=reviewer,
        result=(
            ProductReview.Result.VIOLATION
            if violation
            else ProductReview.Result.OFF_SHELF
        ),
        reason=reason.strip(),
    )
    send_notification(
        actor=reviewer,
        recipients=product.seller,
        title="商品已违规下架" if violation else "商品已下架",
        body=reason.strip(),
        target_path=f"/products/{product.pk}/",
        action_object=product,
        level="warning",
    )
    return product


@transaction.atomic
def toggle_favorite(*, user, product: Product) -> bool:
    favorite = Favorite.objects.filter(user=user, product=product).first()
    if favorite:
        favorite.delete()
        return False
    Favorite.objects.create(user=user, product=product)
    return True


def record_product_view(*, product: Product, user=None, session_key: str = "") -> None:
    Product.objects.filter(pk=product.pk).update(view_count=F("view_count") + 1)
    lookup: dict[str, Any] = {"product": product}
    if user and user.is_authenticated:
        lookup["user"] = user
    elif session_key:
        lookup["session_key"] = session_key
    else:
        return
    record, created = ProductView.objects.get_or_create(**lookup)
    if not created:
        ProductView.objects.filter(pk=record.pk).update(
            view_count=F("view_count") + 1,
            last_viewed_at=timezone.now(),
        )
