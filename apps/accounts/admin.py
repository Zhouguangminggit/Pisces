import csv

from django.contrib import admin, messages
from django.contrib.auth.admin import GroupAdmin as BaseGroupAdmin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import Group
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.urls import reverse
from django.utils.html import format_html
from unfold.admin import ModelAdmin
from unfold.decorators import action
from unfold.enums import ActionVariant
from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

from .admin_forms import BulkUserImportForm
from .models import (
    CreditAccount,
    CreditEntry,
    IdentityReviewLog,
    IdentityVerification,
    ShippingAddress,
    User,
    UserTradeStat,
)
from .services import (
    adjust_credit,
    review_identity_verification,
    set_user_account_status,
)

admin.site.site_header = "叠鱼 管理后台"
admin.site.site_title = "叠鱼 后台"
admin.site.index_title = "数据概览"

if admin.site.is_registered(Group):
    admin.site.unregister(Group)


@admin.register(Group)
class AccountsGroupAdmin(BaseGroupAdmin, ModelAdmin):
    list_fullwidth = True
    search_fields = ("name",)


@admin.register(User)
class AccountsUserAdmin(BaseUserAdmin, ModelAdmin):
    form = UserChangeForm
    add_form = UserCreationForm
    change_password_form = AdminPasswordChangeForm
    fieldsets = (
        (
            "基本信息",
            {
                "fields": ("username", "password"),
                "description": "管理用户的登录标识与密码状态。",
            },
        ),
        (
            "个人信息",
            {
                "fields": (
                    "avatar",
                    "nickname",
                    "first_name",
                    "last_name",
                    "email",
                    "phone",
                    "account_status",
                    "identity_status",
                    "credit_score",
                    "trade_summary",
                ),
                "description": "维护用于识别、联系和展示的个人资料。",
            },
        ),
        (
            "权限",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                ),
                "description": "控制后台访问、角色分组和细粒度权限。",
            },
        ),
        (
            "重要日期",
            {
                "fields": ("last_login", "date_joined"),
                "description": "系统记录的账号创建和最近登录时间。",
            },
        ),
    )
    add_fieldsets = (
        (
            "基本信息",
            {
                "fields": (
                    "username",
                    "email",
                    "phone",
                    "password1",
                    "password2",
                ),
                "description": "设置登录账号、联系方式和初始密码。",
            },
        ),
        (
            "个人信息",
            {
                "fields": ("avatar", "nickname", "first_name", "last_name"),
                "description": "补充用户在系统中展示的个人资料。",
            },
        ),
        (
            "权限",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                ),
                "description": "按需开放后台访问和业务操作权限。",
            },
        ),
    )
    list_display = (
        "avatar_preview",
        "username",
        "nickname",
        "email",
        "phone",
        "is_staff",
        "is_active",
        "account_status",
        "identity_status",
        "credit_score",
        "date_joined",
    )
    search_fields = ("username", "nickname", "email", "phone")
    list_filter = (
        "account_status",
        "is_active",
        "is_staff",
        "is_superuser",
        "date_joined",
    )
    ordering = ("-date_joined",)
    list_per_page = 20
    list_filter_submit = True
    list_fullwidth = True
    actions = ("activate_users", "deactivate_users", "export_users")
    actions_list = ("bulk_add",)
    readonly_fields = (
        "last_login",
        "date_joined",
        "identity_status",
        "credit_score",
        "trade_summary",
    )

    class Media:
        css = {"all": ("admin/css/accounts-admin.css",)}

    @admin.display(description="头像")
    def avatar_preview(self, obj: User) -> str:
        if obj.avatar:
            return format_html(
                '<img class="accounts-avatar" src="{}" alt="" />', obj.avatar.url
            )
        initial = (obj.display_name or "U")[0].upper()
        return format_html('<span class="accounts-avatar-fallback">{}</span>', initial)

    @admin.display(description="实名认证")
    def identity_status(self, obj: User) -> str:
        verification = IdentityVerification.objects.filter(user=obj).first()
        return verification.get_status_display() if verification else "未提交"

    @admin.display(description="信用分")
    def credit_score(self, obj: User):
        account = CreditAccount.objects.filter(user=obj).first()
        return account.score if account else 100

    @admin.display(description="交易统计")
    def trade_summary(self, obj: User) -> str:
        stat = UserTradeStat.objects.filter(user=obj).first()
        if not stat:
            return "买入 0 / 卖出 0 / 好评率 0%"
        return (
            f"买入 {stat.bought_count} / 卖出 {stat.sold_count} / "
            f"好评率 {stat.positive_rate}%"
        )

    @action(
        description="启用所选用户",
        icon="person_check",
        variant=ActionVariant.SUCCESS,
    )
    def activate_users(self, request: HttpRequest, queryset) -> None:
        updated = 0
        for user in queryset:
            set_user_account_status(user=user, status=User.AccountStatus.NORMAL)
            updated += 1
        self.message_user(request, f"已启用 {updated} 个用户。", messages.SUCCESS)

    @action(
        description="停用所选用户",
        icon="person_off",
        variant=ActionVariant.WARNING,
    )
    def deactivate_users(self, request: HttpRequest, queryset) -> None:
        updated = 0
        for user in queryset.exclude(pk=request.user.pk):
            set_user_account_status(user=user, status=User.AccountStatus.FROZEN)
            updated += 1
        self.message_user(
            request,
            f"已停用 {updated} 个用户；当前登录账号不会被停用。",
            messages.WARNING,
        )

    @admin.action(description="导出所选用户 CSV")
    def export_users(self, request: HttpRequest, queryset) -> HttpResponse:
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="users.csv"'
        response.write("\ufeff")
        writer = csv.writer(response)
        writer.writerow(
            ("用户ID", "用户名", "昵称", "邮箱", "手机号", "状态", "注册时间")
        )
        for user in queryset.order_by("pk"):
            writer.writerow(
                (
                    user.pk,
                    user.username,
                    user.nickname,
                    user.email,
                    user.phone or "",
                    user.get_account_status_display(),
                    user.date_joined.isoformat(),
                )
            )
        return response

    def has_bulk_add_permission(self, request: HttpRequest) -> bool:
        return self.has_add_permission(request)

    @action(
        description="批量新增",
        icon="group_add",
        permissions=("bulk_add",),
        url_path="bulk-add",
    )
    def bulk_add(self, request: HttpRequest) -> HttpResponse:
        if not self.has_add_permission(request):
            from django.core.exceptions import PermissionDenied

            raise PermissionDenied

        form = BulkUserImportForm(request.POST or None, request.FILES or None)
        if request.method == "POST" and form.is_valid():
            created = form.save()
            self.message_user(
                request, f"已成功新增 {len(created)} 个用户。", messages.SUCCESS
            )
            return redirect(reverse("admin:accounts_user_changelist"))

        context = {
            **self.admin_site.each_context(request),
            "title": "批量新增用户",
            "opts": self.model._meta,
            "form": form,
            "media": self.media + form.media,
            "has_view_permission": self.has_view_permission(request),
        }
        return TemplateResponse(request, "admin/accounts/user/bulk_add.html", context)

    def save_model(self, request, obj, form, change) -> None:
        obj.is_active = obj.account_status == User.AccountStatus.NORMAL
        super().save_model(request, obj, form, change)


@admin.register(IdentityVerification)
class IdentityVerificationAdmin(ModelAdmin):
    list_display = (
        "user",
        "real_name",
        "masked_number",
        "status",
        "submitted_at",
        "reviewed_at",
    )
    list_filter = ("status", "document_type", "submitted_at")
    search_fields = ("user__username", "user__email", "real_name")
    readonly_fields = (
        "masked_number",
        "document_number_encrypted",
        "document_number_hash",
        "reviewed_by",
        "reviewed_at",
        "created_at",
        "updated_at",
    )
    fields = (
        "user",
        "real_name",
        "document_type",
        "masked_number",
        "document_front",
        "document_back",
        "status",
        "rejection_reason",
        "submitted_at",
        "reviewed_by",
        "reviewed_at",
        "created_at",
        "updated_at",
    )

    @admin.display(description="证件号码")
    def masked_number(self, obj):
        return obj.masked_document_number if obj.pk else "保存后显示"

    def save_model(self, request, obj, form, change) -> None:
        if not change:
            super().save_model(request, obj, form, change)
            return
        previous = IdentityVerification.objects.get(pk=obj.pk)
        target_status = obj.status
        if target_status != previous.status:
            if (
                previous.status == IdentityVerification.Status.PENDING
                and target_status
                in {
                    IdentityVerification.Status.APPROVED,
                    IdentityVerification.Status.REJECTED,
                }
            ):
                obj.status = previous.status
                super().save_model(request, obj, form, change)
                review_identity_verification(
                    verification=obj,
                    reviewer=request.user,
                    approved=target_status == IdentityVerification.Status.APPROVED,
                    rejection_reason=obj.rejection_reason,
                )
                return
            obj.status = previous.status
            self.message_user(
                request,
                "该实名认证状态不能从后台直接跳转。",
                messages.ERROR,
            )
        super().save_model(request, obj, form, change)

    def has_add_permission(self, request):
        return False


@admin.register(IdentityReviewLog)
class IdentityReviewLogAdmin(ModelAdmin):
    list_display = ("verification", "reviewer", "result", "reason", "created_at")
    list_filter = ("result", "created_at")
    search_fields = (
        "verification__user__username",
        "verification__real_name",
        "reviewer__username",
        "reason",
    )
    readonly_fields = ("verification", "reviewer", "result", "reason", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ShippingAddress)
class ShippingAddressAdmin(ModelAdmin):
    list_display = (
        "user",
        "recipient_name",
        "phone",
        "region",
        "is_default",
        "updated_at",
    )
    list_filter = ("is_default", "region")
    search_fields = ("user__username", "recipient_name", "phone", "detail")
    readonly_fields = ("created_at", "updated_at")


@admin.register(CreditAccount)
class CreditAccountAdmin(ModelAdmin):
    list_display = ("user", "score", "updated_at")
    search_fields = ("user__username", "user__email")
    readonly_fields = ("user", "score", "updated_at")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(CreditEntry)
class CreditEntryAdmin(ModelAdmin):
    list_display = (
        "account",
        "delta",
        "balance",
        "source",
        "reason",
        "created_by",
        "created_at",
    )
    list_filter = ("source", "created_at")
    search_fields = ("account__user__username", "reason", "reference")
    readonly_fields = ("balance", "source", "created_by", "created_at")
    fields = ("account", "delta", "reason", "reference")

    def has_change_permission(self, request, obj=None):
        return obj is None and super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change) -> None:
        if change:
            return
        entry = adjust_credit(
            user=obj.account.user,
            delta=obj.delta,
            source=CreditEntry.Source.ADMIN,
            reason=obj.reason,
            reference=obj.reference,
            created_by=request.user,
        )
        obj.pk = entry.pk
        obj.balance = entry.balance
        obj.source = entry.source
        obj.created_by = entry.created_by
        obj.created_at = entry.created_at


@admin.register(UserTradeStat)
class UserTradeStatAdmin(ModelAdmin):
    list_display = (
        "user",
        "bought_count",
        "sold_count",
        "bought_amount",
        "sold_amount",
        "positive_rate",
    )
    search_fields = ("user__username", "user__email")
    readonly_fields = (
        "user",
        "bought_count",
        "sold_count",
        "bought_amount",
        "sold_amount",
        "positive_reviews",
        "review_count",
        "updated_at",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
