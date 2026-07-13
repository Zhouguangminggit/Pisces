from django import forms
from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from unfold.admin import ModelAdmin

from .models import (
    Conversation,
    ConversationMember,
    Message,
    ReadCursor,
    Report,
    UserBlock,
)
from .services import handle_report


class MemberInline(admin.TabularInline):
    model = ConversationMember
    extra = 0
    can_delete = False
    readonly_fields = ("user", "joined_at")

    def has_add_permission(self, request, obj=None):
        return False


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    can_delete = False
    readonly_fields = ("sender", "kind", "text", "image", "created_at")

    def has_add_permission(self, request, obj=None):
        return False


class ReadOnlyAdmin(ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return request.user.has_perm(
            f"{self.opts.app_label}.view_{self.opts.model_name}"
        )

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Conversation)
class ConversationAdmin(ReadOnlyAdmin):
    inlines = (MemberInline, MessageInline)
    list_display = (
        "number",
        "product",
        "order",
        "status",
        "last_message_at",
        "created_at",
    )
    list_filter = ("status", "created_at", "last_message_at")
    search_fields = (
        "number",
        "product__title",
        "order__number",
        "members__user__username",
    )
    readonly_fields = (
        "number",
        "context_key",
        "product",
        "order",
        "created_by",
        "status",
        "last_message_at",
        "created_at",
        "updated_at",
    )


@admin.register(Message)
class MessageAdmin(ReadOnlyAdmin):
    list_display = ("id", "conversation", "sender", "kind", "created_at")
    list_filter = ("kind", "created_at")
    search_fields = ("conversation__number", "sender__username", "text")
    readonly_fields = (
        "conversation",
        "sender",
        "kind",
        "text",
        "image",
        "created_at",
    )


class ReportAdminForm(forms.ModelForm):
    action = forms.ChoiceField(
        label="处理结果",
        required=False,
        choices=(("", "不处理"), ("uphold", "举报成立"), ("dismiss", "举报驳回")),
    )
    decision_note = forms.CharField(
        label="处理说明",
        required=False,
        max_length=1000,
        widget=forms.Textarea(attrs={"rows": 4}),
    )
    take_product_down = forms.BooleanField(label="违规下架关联商品", required=False)
    credit_penalty = forms.IntegerField(
        label="信用扣分", required=False, min_value=0, max_value=100, initial=5
    )

    class Meta:
        model = Report
        fields = ()

    def clean(self):
        cleaned = super().clean() or {}
        action = cleaned.get("action")
        if action and not cleaned.get("decision_note", "").strip():
            self.add_error("decision_note", "处理举报必须填写说明。")
        if action != "uphold" and (
            cleaned.get("take_product_down") or cleaned.get("credit_penalty")
        ):
            self.add_error("action", "只有举报成立时可以执行处罚。")
        return cleaned


@admin.register(Report)
class ReportAdmin(ModelAdmin):
    form = ReportAdminForm
    list_display = (
        "id",
        "reporter",
        "reported_user",
        "reason",
        "status",
        "created_at",
    )
    list_filter = ("status", "reason", "created_at", "handled_at")
    search_fields = (
        "reporter__username",
        "reported_user__username",
        "conversation__number",
        "details",
    )
    readonly_fields = (
        "reporter",
        "reported_user",
        "conversation",
        "message",
        "product",
        "reason",
        "details",
        "status",
        "resolution",
        "handled_by",
        "handled_at",
        "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        action = form.cleaned_data.get("action")
        if not action:
            return
        try:
            handle_report(
                report=obj,
                operator=request.user,
                upheld=action == "uphold",
                resolution=form.cleaned_data["decision_note"],
                take_down_product=form.cleaned_data["take_product_down"],
                credit_penalty=form.cleaned_data.get("credit_penalty") or 0,
            )
        except ValidationError as exc:
            self.message_user(request, "; ".join(exc.messages), messages.ERROR)
        else:
            self.message_user(request, "举报处理完成。", messages.SUCCESS)


@admin.register(UserBlock)
class UserBlockAdmin(ReadOnlyAdmin):
    list_display = ("blocker", "blocked", "created_at")
    search_fields = ("blocker__username", "blocked__username")
    readonly_fields = ("blocker", "blocked", "created_at")


admin.site.register(ReadCursor, ReadOnlyAdmin)
