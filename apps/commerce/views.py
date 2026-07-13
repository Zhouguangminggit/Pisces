import secrets
from typing import Any, cast

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.platform_settings.models import PurchaseNotice
from apps.products.models import Product

from .forms import CheckoutForm, ShipmentForm, TradeReviewForm
from .models import Cart, Order, Payment
from .services import (
    add_product_to_cart,
    cancel_checkout,
    complete_order,
    create_checkout,
    create_payment,
    handle_payment_callback,
    remove_cart_item,
    review_trade,
    ship_order,
)


@login_required
def cart_detail(request: HttpRequest) -> HttpResponse:
    cart, _ = Cart.objects.get_or_create(user=cast(Any, request.user))
    items = cart.items.select_related(
        "product", "product__seller", "product__defect_level"
    ).prefetch_related("product__images")
    available_items = [item for item in items if item.product.status == "on_sale"]
    total = sum((item.product.price for item in available_items), 0)
    return render(
        request,
        "commerce/cart_detail.html",
        {"items": items, "available_items": available_items, "total": total},
    )


@require_POST
@login_required
def cart_add(request: HttpRequest, product_id: int) -> HttpResponse:
    product = get_object_or_404(Product, pk=product_id)
    try:
        add_product_to_cart(user=cast(Any, request.user), product=product)
        messages.success(request, "商品已加入购物车。")
    except ValidationError as exc:
        messages.error(request, "; ".join(exc.messages))
    if request.POST.get("buy_now") == "1":
        return redirect("commerce:checkout")
    return redirect("products:product_detail", pk=product.pk)


@require_POST
@login_required
def cart_remove(request: HttpRequest, item_id: int) -> HttpResponse:
    try:
        remove_cart_item(user=cast(Any, request.user), item_id=item_id)
        messages.success(request, "商品已移出购物车。")
    except ValidationError as exc:
        messages.error(request, "; ".join(exc.messages))
    return redirect("commerce:cart_detail")


@login_required
def checkout(request: HttpRequest) -> HttpResponse:
    user = cast(Any, request.user)
    cart, _ = Cart.objects.get_or_create(user=user)
    items = list(
        cart.items.select_related("product", "product__seller", "product__defect_level")
        .prefetch_related("product__images")
        .filter(product__status=Product.Status.ON_SALE)
    )
    product_ids = [item.product_id for item in items]
    if not items:
        messages.error(request, "购物车中没有可结算商品。")
        return redirect("commerce:cart_detail")
    form = CheckoutForm(request.POST or None, user=user)
    if request.method == "POST" and form.is_valid():
        try:
            batch = create_checkout(
                buyer=user,
                product_ids=product_ids,
                address=form.cleaned_data["address"],
                notice_confirmed=form.cleaned_data["notice_confirmed"],
            )
            payment, _ = create_payment(
                batch=batch,
                buyer=user,
                provider=form.cleaned_data["payment_provider"],
            )
        except ValidationError as exc:
            form.add_error(None, exc)
        else:
            return redirect("commerce:payment_detail", number=payment.number)
    notice = PurchaseNotice.objects.filter(is_active=True).first()
    return render(
        request,
        "commerce/checkout.html",
        {"items": items, "form": form, "notice": notice},
    )


@login_required
def payment_detail(request: HttpRequest, number: str) -> HttpResponse:
    payment = get_object_or_404(
        Payment.objects.select_related("batch"),
        number=number,
        batch__buyer=request.user,
    )
    return render(request, "commerce/payment_detail.html", {"payment": payment})


@require_POST
@login_required
def mock_payment_confirm(request: HttpRequest, number: str) -> HttpResponse:
    payment = get_object_or_404(
        Payment.objects.select_related("batch"),
        number=number,
        batch__buyer=request.user,
    )
    payload = {
        "token": settings.MOCK_PAYMENT_CALLBACK_TOKEN,
        "event_id": f"MOCK-EVENT-{secrets.token_hex(8)}",
        "payment_number": payment.number,
        "transaction_id": f"MOCK-TXN-{secrets.token_hex(8)}",
        "amount": str(payment.amount),
        "status": "succeeded",
    }
    try:
        handle_payment_callback(provider=payment.provider, payload=payload)
        messages.success(request, "模拟支付成功。")
    except ValidationError as exc:
        messages.error(request, "; ".join(exc.messages))
    return redirect("commerce:payment_detail", number=payment.number)


@login_required
def order_list(request: HttpRequest) -> HttpResponse:
    status = request.GET.get("status", "")
    mode = request.GET.get("mode", "buying")
    user = cast(Any, request.user)
    orders = (
        Order.objects.filter(seller=user)
        if mode == "selling"
        else Order.objects.filter(buyer=user)
    )
    orders = orders.select_related("seller", "batch").prefetch_related("items")
    if status in Order.Status.values:
        orders = orders.filter(status=status)
    return render(
        request,
        "commerce/order_list.html",
        {
            "orders": orders,
            "selected_status": status,
            "status_choices": Order.Status,
            "mode": mode,
        },
    )


@login_required
def order_detail(request: HttpRequest, number: str) -> HttpResponse:
    order = get_object_or_404(
        Order.objects.select_related("buyer", "seller", "batch").prefetch_related(
            "items", "status_logs"
        ),
        number=number,
    )
    if (
        request.user.pk not in {order.buyer_id, order.seller_id}
        and not request.user.is_staff
    ):
        raise Http404
    has_reviewed = order.trade_reviews.filter(reviewer=request.user).exists()
    return render(
        request,
        "commerce/order_detail.html",
        {
            "order": order,
            "shipment_form": ShipmentForm(),
            "review_form": TradeReviewForm(),
            "has_reviewed": has_reviewed,
        },
    )


@require_POST
@login_required
def order_cancel(request: HttpRequest, number: str) -> HttpResponse:
    order = get_object_or_404(
        Order.objects.select_related("batch"), number=number, buyer=request.user
    )
    try:
        cancel_checkout(batch=order.batch, actor=cast(Any, request.user))
        messages.success(request, "结算批次已取消，商品库存已释放。")
    except ValidationError as exc:
        messages.error(request, "; ".join(exc.messages))
    return redirect("commerce:order_list")


@require_POST
@login_required
def order_ship(request: HttpRequest, number: str) -> HttpResponse:
    order = get_object_or_404(Order, number=number, seller=request.user)
    form = ShipmentForm(request.POST)
    if form.is_valid():
        try:
            ship_order(
                order=order,
                seller=cast(Any, request.user),
                carrier=form.cleaned_data["carrier"],
                tracking_number=form.cleaned_data["tracking_number"],
            )
            messages.success(request, "订单已发货。")
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
    else:
        messages.error(request, "请填写有效的承运商和运单号。")
    return redirect("commerce:order_detail", number=order.number)


@require_POST
@login_required
def order_confirm_receipt(request: HttpRequest, number: str) -> HttpResponse:
    order = get_object_or_404(Order, number=number, buyer=request.user)
    try:
        complete_order(order=order, actor=cast(Any, request.user))
        messages.success(request, "已确认收货，交易完成。")
    except ValidationError as exc:
        messages.error(request, "; ".join(exc.messages))
    return redirect("commerce:order_detail", number=order.number)


@require_POST
@login_required
def order_review(request: HttpRequest, number: str) -> HttpResponse:
    order = get_object_or_404(Order, number=number)
    form = TradeReviewForm(request.POST)
    if form.is_valid():
        try:
            review_trade(
                order=order,
                reviewer=cast(Any, request.user),
                rating=form.cleaned_data["rating"],
                content=form.cleaned_data["content"],
            )
            messages.success(request, "评价已提交并计入信用记录。")
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
    return redirect("commerce:order_detail", number=order.number)
