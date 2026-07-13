from django import forms
from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from unfold.admin import ModelAdmin

from .models import (
    AfterSaleLog,
    Appeal,
    RefundEvidence,
    RefundRequest,
    RefundTransaction,
)
from .services import platform_decide


class PlatformDecisionForm(forms.ModelForm):
    platform_action = forms.ChoiceField(
        label="平台裁决",
        required=False,
        choices=(("", "不处理"), ("approve", "同意退款"), ("reject", "驳回退款")),
    )
    decision_reason = forms.CharField(
        label="裁决说明",
        required=False,
        max_length=1000,
        widget=forms.Textarea(attrs={"rows": 4}),
    )

    class Meta:
        model = RefundRequest
        fields = ()

    def clean(self):
        cleaned = super().clean() or {}
        if (
            cleaned.get("platform_action")
            and not cleaned.get("decision_reason", "").strip()
        ):
            self.add_error("decision_reason", "执行平台裁决必须填写说明。")
        return cleaned


class EvidenceInline(admin.TabularInline):
    model = RefundEvidence
    extra = 0
    can_delete = False
    readonly_fields = ("file", "description", "created_at")

    def has_add_permission(self, request, obj=None):
        return False


class LogInline(admin.TabularInline):
    model = AfterSaleLog
    extra = 0
    can_delete = False
    readonly_fields = (
        "from_status",
        "to_status",
        "action",
        "note",
        "actor",
        "created_at",
    )

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(RefundRequest)
class RefundRequestAdmin(ModelAdmin):
    form = PlatformDecisionForm
    inlines = (EvidenceInline, LogInline)
    list_display = (
        "number",
        "order",
        "buyer",
        "seller",
        "status",
        "refund_amount",
        "applied_at",
    )
    list_filter = ("status", "applied_at", "completed_at")
    search_fields = (
        "number",
        "order__number",
        "buyer__username",
        "seller__username",
        "reason",
    )
    readonly_fields = (
        "number",
        "order",
        "buyer",
        "seller",
        "status",
        "previous_order_status",
        "reason",
        "refund_amount",
        "seller_response",
        "platform_decision",
        "applied_at",
        "seller_processed_at",
        "platform_processed_at",
        "completed_at",
        "stats_reversed",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        action = form.cleaned_data.get("platform_action")
        if not action:
            return
        try:
            platform_decide(
                refund=obj,
                operator=request.user,
                approve=action == "approve",
                reason=form.cleaned_data["decision_reason"],
            )
        except ValidationError as exc:
            self.message_user(request, "; ".join(exc.messages), messages.ERROR)
        else:
            self.message_user(request, "平台裁决已完成。", messages.SUCCESS)


class ImmutableAdmin(ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return request.user.has_perm(
            f"{self.opts.app_label}.view_{self.opts.model_name}"
        )

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(RefundTransaction)
class RefundTransactionAdmin(ImmutableAdmin):
    list_display = (
        "provider_refund_id",
        "refund_request",
        "payment",
        "amount",
        "status",
        "created_at",
    )
    list_filter = ("status", "created_at")
    search_fields = (
        "provider_refund_id",
        "refund_request__number",
        "payment__number",
    )
    readonly_fields = (
        "refund_request",
        "payment",
        "amount",
        "provider_refund_id",
        "status",
        "created_at",
    )


@admin.register(Appeal)
class AppealAdmin(ImmutableAdmin):
    list_display = ("refund_request", "applicant", "created_at")
    search_fields = ("refund_request__number", "applicant__username", "reason")
    readonly_fields = ("refund_request", "applicant", "reason", "created_at")


@admin.register(AfterSaleLog)
class AfterSaleLogAdmin(ImmutableAdmin):
    list_display = (
        "refund_request",
        "action",
        "from_status",
        "to_status",
        "actor",
        "created_at",
    )
    list_filter = ("to_status", "created_at")
    search_fields = ("refund_request__number", "action", "note")
    readonly_fields = (
        "refund_request",
        "from_status",
        "to_status",
        "action",
        "note",
        "actor",
        "created_at",
    )
