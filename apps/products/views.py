from decimal import Decimal
from typing import Any, cast

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.models import CreditAccount, IdentityVerification, UserTradeStat
from apps.blog.services import get_published_posts
from apps.platform_settings.models import ProductFAQ
from apps.platform_settings.services import active_announcements, active_banners

from .discovery import (
    enabled_root_categories,
    filter_products,
    homepage_slots,
    marketplace_metrics,
    product_cards,
)
from .forms import ProductForm, ProductImageFormSet, ProductSearchForm
from .models import Favorite, Product, ProductView
from .services import (
    record_product_view,
    submit_product,
    toggle_favorite,
    validate_product_submission,
)

EDITABLE_STATUSES = {
    Product.Status.DRAFT,
    Product.Status.REJECTED,
    Product.Status.ON_SALE,
    Product.Status.OFF_SHELF,
}


def marketplace_home(request: HttpRequest) -> HttpResponse:
    showcase_products = list(
        product_cards(
            Product.objects.filter(status=Product.Status.ON_SALE).order_by(
                "price", "-published_at"
            )
        )[:6]
    )
    return render(
        request,
        "products/marketplace_home.html",
        {
            "banners": active_banners(),
            "announcements": active_announcements().filter(
                placement__in=("global", "home")
            ),
            "categories": enabled_root_categories(),
            "metrics": marketplace_metrics(),
            "recommendation_sections": homepage_slots(request.user),
            "showcase_products": showcase_products,
            "help_posts": get_published_posts()
            .filter(category__slug__in=("help", "rules", "guide"))
            .select_related("category")[:6],
        },
    )


def product_list(request: HttpRequest) -> HttpResponse:
    form = ProductSearchForm(request.GET or None)
    if form.is_valid():
        queryset = filter_products(form.cleaned_data)
        view_mode = form.cleaned_data["view"]
    else:
        queryset = product_cards(
            Product.objects.filter(status=Product.Status.ON_SALE).order_by(
                "-published_at"
            )
        )
        view_mode = "grid"
    paginator = Paginator(queryset, 20)
    page = paginator.get_page(request.GET.get("page"))
    query_params = request.GET.copy()
    query_params.pop("page", None)
    fallback = []
    if not page.object_list:
        fallback = list(
            product_cards(
                Product.objects.filter(status=Product.Status.ON_SALE).order_by(
                    "-view_count", "-published_at"
                )
            )[:8]
        )
    return render(
        request,
        "products/product_list.html",
        {
            "form": form,
            "page": page,
            "view_mode": view_mode,
            "fallback_products": fallback,
            "query_params": query_params.urlencode(),
        },
    )


@login_required
def my_products(request: HttpRequest) -> HttpResponse:
    status = request.GET.get("status", "")
    products = Product.objects.filter(seller=cast(Any, request.user)).select_related(
        "category", "defect_level", "region"
    )
    if status in Product.Status.values:
        products = products.filter(status=status)
    return render(
        request,
        "products/my_products.html",
        {
            "products": products,
            "selected_status": status,
            "status_choices": Product.Status,
        },
    )


@login_required
def favorite_list(request: HttpRequest) -> HttpResponse:
    user = cast(Any, request.user)
    favorites = (
        Favorite.objects.filter(user=user)
        .select_related(
            "product",
            "product__seller",
            "product__category",
            "product__defect_level",
            "product__region",
        )
        .prefetch_related("product__images")
    )
    return render(
        request,
        "products/favorite_list.html",
        {"favorites": favorites},
    )


@login_required
def view_history(request: HttpRequest) -> HttpResponse:
    user = cast(Any, request.user)
    records = (
        ProductView.objects.filter(user=user)
        .select_related(
            "product",
            "product__seller",
            "product__category",
            "product__defect_level",
            "product__region",
        )
        .prefetch_related("product__images")
    )
    return render(
        request,
        "products/view_history.html",
        {"records": records},
    )


@login_required
def product_create(request: HttpRequest) -> HttpResponse:
    user = cast(Any, request.user)
    if user.account_status != user.AccountStatus.NORMAL:
        messages.error(request, "当前账号状态不允许发布商品。")
        return redirect("products:my_products")
    product = Product(seller=user)
    return _product_form(request, product=product, is_new=True)


@login_required
def product_edit(request: HttpRequest, pk: int) -> HttpResponse:
    product = get_object_or_404(Product, pk=pk, seller=request.user)
    if product.status not in EDITABLE_STATUSES:
        messages.error(request, "当前商品状态不能编辑。")
        return redirect("products:product_detail", pk=product.pk)
    return _product_form(request, product=product, is_new=False)


def _product_form(
    request: HttpRequest, *, product: Product, is_new: bool
) -> HttpResponse:
    original_status = product.status
    form = ProductForm(request.POST or None, instance=product)
    formset = ProductImageFormSet(
        request.POST or None,
        request.FILES or None,
        instance=product,
        prefix="images",
    )
    requested_action = request.POST.get("action", "draft")
    require_submit = requested_action == "submit" or (
        request.method == "POST" and original_status == Product.Status.ON_SALE
    )
    cast(Any, formset).require_complete = require_submit
    if request.method == "POST" and form.is_valid() and formset.is_valid():
        candidate = form.save(commit=False)
        candidate.seller = cast(Any, request.user)
        try:
            if require_submit:
                validate_product_submission(candidate)
            with transaction.atomic():
                candidate.save()
                form.save_m2m()
                formset.instance = candidate
                formset.save()
                if require_submit:
                    submit_product(product=candidate)
        except ValidationError as exc:
            form.add_error(None, exc)
        else:
            messages.success(
                request,
                "商品已提交审核。" if require_submit else "商品草稿已保存。",
            )
            return redirect("products:product_detail", pk=candidate.pk)
    return render(
        request,
        "products/product_form.html",
        {
            "form": form,
            "formset": formset,
            "product": product,
            "is_new": is_new,
            "force_review": original_status == Product.Status.ON_SALE,
        },
    )


def product_detail(request: HttpRequest, pk: int) -> HttpResponse:
    queryset = Product.objects.select_related(
        "seller", "category", "category__parent", "defect_level", "region"
    ).prefetch_related("images", "defect_types", "attribute_tags", "reviews")
    product = get_object_or_404(queryset, pk=pk)
    is_owner = request.user.is_authenticated and product.seller_id == request.user.pk
    if product.status != Product.Status.ON_SALE and not (
        is_owner or request.user.is_staff
    ):
        raise Http404
    if product.status == Product.Status.ON_SALE:
        if not request.session.session_key:
            request.session.create()
        record_product_view(
            product=product,
            user=request.user,
            session_key=request.session.session_key or "",
        )
    is_favorite = (
        request.user.is_authenticated
        and product.favorites.filter(user=request.user).exists()
    )
    similar_products = product_cards(
        Product.objects.filter(
            status=Product.Status.ON_SALE,
            category=product.category,
            price__gte=product.price * Decimal("0.5"),
            price__lte=product.price * Decimal("1.5"),
        )
        .exclude(pk=product.pk)
        .order_by("-view_count", "-published_at")
    )[:6]
    faq_category_ids = [product.category_id]
    if product.category.parent_id:
        faq_category_ids.append(product.category.parent_id)
    faqs = ProductFAQ.objects.filter(is_enabled=True).filter(
        Q(category__isnull=True) | Q(category_id__in=faq_category_ids)
    )
    seller_credit = CreditAccount.objects.filter(user=product.seller).first()
    seller_stat = UserTradeStat.objects.filter(user=product.seller).first()
    identity_verified = IdentityVerification.objects.filter(
        user=product.seller,
        status=IdentityVerification.Status.APPROVED,
    ).exists()
    return render(
        request,
        "products/product_detail.html",
        {
            "product": product,
            "is_owner": is_owner,
            "is_favorite": is_favorite,
            "similar_products": similar_products,
            "faqs": faqs,
            "seller_credit": seller_credit,
            "seller_stat": seller_stat,
            "identity_verified": identity_verified,
        },
    )


@require_POST
@login_required
def favorite_toggle(request: HttpRequest, pk: int) -> HttpResponse:
    product = get_object_or_404(Product, pk=pk, status=Product.Status.ON_SALE)
    if product.seller_id == request.user.pk:
        messages.error(request, "不能收藏自己发布的商品。")
    else:
        enabled = toggle_favorite(user=request.user, product=product)
        messages.success(request, "已收藏商品。" if enabled else "已取消收藏。")
    return redirect("products:product_detail", pk=product.pk)
