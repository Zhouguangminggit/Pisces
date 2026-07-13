import json
import re
from typing import Any, cast

from allauth.account.views import LoginView, LogoutView, SignupView
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import (
    AccountSignupForm,
    IdentityVerificationForm,
    NewPasswordForm,
    PasswordResetVerifyForm,
    PhoneRegisterForm,
    ProfileForm,
    ProfilePasswordChangeForm,
    ShippingAddressForm,
)
from .models import IdentityVerification, ShippingAddress
from .services import (
    VerificationPurpose,
    VerificationRateLimited,
    delete_shipping_address,
    ensure_user_trade_profile,
    request_verification_code,
    save_shipping_address,
    submit_identity_verification,
)
from .tasks import send_welcome_email

User = get_user_model()
RESET_SESSION_KEY = "password_reset_grant"


class AccountLoginView(LoginView):
    template_name = "account/login.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["media_page"] = "login"
        return context


class AccountSignupView(SignupView):
    template_name = "account/signup.html"

    def get_form_class(self):
        mode = self.request.POST.get("mode") or self.request.GET.get("mode", "account")
        return PhoneRegisterForm if mode == "phone" else AccountSignupForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["mode"] = self.request.POST.get("mode") or self.request.GET.get(
            "mode", "account"
        )
        context["media_page"] = "register"
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        if self.user and settings.USE_THIRD_PARTY_SERVICES:
            send_welcome_email.delay(self.user.username)
        return response


class AccountLogoutView(LogoutView):
    template_name = "account/logout.html"
    http_method_names = ["post", "options"]

    def post(self, *args, **kwargs):
        response = super().post(*args, **kwargs)
        messages.success(self.request, "你已安全退出")
        return response


login_view = AccountLoginView.as_view()
register = AccountSignupView.as_view()
logout_view = AccountLogoutView.as_view()


@login_required
def profile(request: HttpRequest):
    action = request.POST.get("action")
    profile_form = ProfileForm(
        request.POST if action == "profile" else None,
        request.FILES if action == "profile" else None,
        instance=request.user,
    )
    password_form = ProfilePasswordChangeForm(
        request.user,
        request.POST if action == "password" else None,
    )
    if request.method == "POST" and action == "profile" and profile_form.is_valid():
        profile_form.save()
        messages.success(request, "个人信息已更新")
        return redirect("accounts:profile")
    if request.method == "POST" and action == "password" and password_form.is_valid():
        user = password_form.save()
        update_session_auth_hash(request, user)
        messages.success(request, "登录密码已修改")
        return redirect("accounts:profile")
    from apps.after_sales.models import RefundRequest
    from apps.commerce.models import Order
    from apps.products.models import Product

    user = cast(Any, request.user)
    order_queryset = Order.objects.filter(buyer=user)
    dashboard = {
        "order_count": order_queryset.count(),
        "pending_payment_count": order_queryset.filter(
            status=Order.Status.PENDING_PAYMENT
        ).count(),
        "pending_receipt_count": order_queryset.filter(
            status=Order.Status.PENDING_RECEIPT
        ).count(),
        "published_count": Product.objects.filter(seller=user)
        .exclude(status=Product.Status.DRAFT)
        .count(),
        "favorite_count": user.product_favorites.count(),
        "after_sales_count": RefundRequest.objects.filter(buyer=user).count(),
    }
    recent_orders = order_queryset.prefetch_related("items")[:3]
    return render(
        request,
        "accounts/profile.html",
        {
            "profile_form": profile_form,
            "password_form": password_form,
            "dashboard": dashboard,
            "recent_orders": recent_orders,
        },
    )


@login_required
def identity_verification(request: HttpRequest):
    user = cast(Any, request.user)
    verification = IdentityVerification.objects.filter(user=user).first()
    if verification and verification.status == IdentityVerification.Status.APPROVED:
        return render(
            request,
            "accounts/identity_verification.html",
            {"verification": verification, "form": None},
        )
    form = IdentityVerificationForm(
        request.POST or None,
        request.FILES or None,
        user=user,
        instance=verification,
    )
    if request.method == "POST" and form.is_valid():
        submit_identity_verification(
            user=user,
            real_name=form.cleaned_data["real_name"],
            document_type=form.cleaned_data["document_type"],
            document_number=form.cleaned_data["document_number"],
            document_front=form.cleaned_data["document_front"],
            document_back=form.cleaned_data.get("document_back"),
        )
        messages.success(request, "实名认证资料已提交，请等待后台审核。")
        return redirect("accounts:identity_verification")
    return render(
        request,
        "accounts/identity_verification.html",
        {"verification": verification, "form": form},
    )


@login_required
def address_list(request: HttpRequest):
    user = cast(Any, request.user)
    return render(
        request,
        "accounts/address_list.html",
        {"addresses": user.shipping_addresses.select_related("region")},
    )


@login_required
def address_edit(request: HttpRequest, pk: int | None = None):
    user = cast(Any, request.user)
    address = get_object_or_404(ShippingAddress, pk=pk, user=user) if pk else None
    form = ShippingAddressForm(
        request.POST or None,
        user=user,
        instance=address,
    )
    if request.method == "POST" and form.is_valid():
        address = form.save(commit=False)
        address.user = user
        save_shipping_address(address=address)
        messages.success(request, "收货地址已保存。")
        return redirect("accounts:address_list")
    return render(request, "accounts/address_form.html", {"form": form})


@require_POST
@login_required
def address_delete(request: HttpRequest, pk: int):
    address = get_object_or_404(ShippingAddress, pk=pk, user=cast(Any, request.user))
    delete_shipping_address(address=address)
    messages.success(request, "收货地址已删除。")
    return redirect("accounts:address_list")


@require_POST
@login_required
def address_set_default(request: HttpRequest, pk: int):
    address = get_object_or_404(ShippingAddress, pk=pk, user=cast(Any, request.user))
    address.is_default = True
    save_shipping_address(address=address)
    messages.success(request, "默认地址已更新。")
    return redirect("accounts:address_list")


@login_required
def credit_center(request: HttpRequest):
    credit, trade_stat = ensure_user_trade_profile(cast(Any, request.user))
    return render(
        request,
        "accounts/credit_center.html",
        {
            "credit": credit,
            "entries": credit.entries.select_related("created_by")[:100],
            "trade_stat": trade_stat,
        },
    )


def password_reset(request: HttpRequest):
    form = PasswordResetVerifyForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = User.objects.filter(email__iexact=form.cleaned_data["email"]).first()
        if user:
            request.session[RESET_SESSION_KEY] = {
                "user_id": user.pk,
                "expires": int(timezone.now().timestamp())
                + settings.AUTH_RESET_GRANT_SECONDS,
            }
            return redirect("accounts:password_reset_confirm")
        messages.info(request, "如果邮箱已注册，你可以继续完成密码重置")
    return render(
        request,
        "accounts/password_reset_form.html",
        {"form": form, "media_page": "password_reset"},
    )


def password_reset_confirm(request: HttpRequest):
    grant = request.session.get(RESET_SESSION_KEY)
    if (
        not isinstance(grant, dict)
        or grant.get("expires", 0) < timezone.now().timestamp()
    ):
        request.session.pop(RESET_SESSION_KEY, None)
        messages.error(request, "密码重置授权已失效，请重新验证")
        return redirect("accounts:password_reset")
    user_id = grant.get("user_id")
    if not isinstance(user_id, int):
        request.session.pop(RESET_SESSION_KEY, None)
        return redirect("accounts:password_reset")
    user = User.objects.filter(pk=user_id, is_active=True).first()
    if not user:
        request.session.pop(RESET_SESSION_KEY, None)
        return redirect("accounts:password_reset")
    form = NewPasswordForm(user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        request.session.pop(RESET_SESSION_KEY, None)
        return redirect("accounts:password_reset_complete")
    return render(
        request,
        "accounts/password_reset_confirm.html",
        {"form": form, "media_page": "password_reset"},
    )


def password_reset_complete(request: HttpRequest):
    return render(
        request,
        "accounts/password_reset_complete.html",
        {"media_page": "password_reset"},
    )


def _json_payload(request: HttpRequest) -> dict[str, str]:
    if request.content_type == "application/json":
        try:
            value = json.loads(request.body)
        except json.JSONDecodeError:
            return {}
        return value if isinstance(value, dict) else {}
    return request.POST.dict()


@require_POST
def send_phone_code(request: HttpRequest) -> JsonResponse:
    phone = _json_payload(request).get("phone", "").strip()
    if not re.fullmatch(r"1\d{10}", phone):
        return JsonResponse({"ok": False, "message": "请输入有效手机号"}, status=400)
    if User.objects.filter(phone=phone).exists():
        return JsonResponse({"ok": True, "message": "验证码请求已受理"})
    return _send_code(VerificationPurpose.PHONE_REGISTER, phone)


@require_POST
def send_email_code(request: HttpRequest) -> JsonResponse:
    email = _json_payload(request).get("email", "").strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return JsonResponse({"ok": False, "message": "请输入有效邮箱"}, status=400)
    if not User.objects.filter(email__iexact=email, is_active=True).exists():
        return JsonResponse({"ok": True, "message": "验证码请求已受理"})
    return _send_code(VerificationPurpose.PASSWORD_RESET, email)


def _send_code(purpose: VerificationPurpose, target: str) -> JsonResponse:
    try:
        result = request_verification_code(purpose, target)
    except VerificationRateLimited as exc:
        return JsonResponse({"ok": False, "message": str(exc)}, status=429)
    message = (
        "验证码请求已受理" if settings.USE_THIRD_PARTY_SERVICES else result.message
    )
    return JsonResponse({"ok": result.accepted, "message": message})
