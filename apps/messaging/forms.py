from django import forms
from django.core.exceptions import ValidationError


class MessageForm(forms.Form):
    text = forms.CharField(
        label="消息内容",
        max_length=2000,
        required=False,
        widget=forms.Textarea(attrs={"rows": 3, "placeholder": "请输入消息内容"}),
    )
    image = forms.ImageField(
        label="图片",
        required=False,
        widget=forms.ClearableFileInput(attrs={"accept": ".jpg,.jpeg,.png,.webp"}),
    )

    def clean(self):
        cleaned = super().clean() or {}
        text = cleaned.get("text", "").strip()
        image = cleaned.get("image")
        if bool(text) == bool(image):
            raise ValidationError("文字和图片必须且只能提交一种。")
        if image and image.size > 10 * 1024 * 1024:
            self.add_error("image", "图片不能超过 10MB。")
        cleaned["text"] = text
        return cleaned


class ReportForm(forms.Form):
    reason = forms.ChoiceField(
        label="举报原因",
        choices=(
            ("fraud", "疑似诈骗"),
            ("harassment", "骚扰辱骂"),
            ("off_platform", "诱导站外交易"),
            ("false_description", "虚假商品描述"),
            ("other", "其他"),
        ),
    )
    details = forms.CharField(
        label="补充说明",
        max_length=1000,
        widget=forms.Textarea(attrs={"rows": 4}),
    )
    message_id = forms.IntegerField(label="关联消息", required=False, min_value=1)


class ReportResolutionForm(forms.Form):
    class Action:
        UPHOLD = "uphold"
        DISMISS = "dismiss"

    action = forms.ChoiceField(
        label="处理结果",
        choices=((Action.UPHOLD, "举报成立"), (Action.DISMISS, "举报驳回")),
    )
    resolution = forms.CharField(
        label="处理说明",
        max_length=1000,
        widget=forms.Textarea(attrs={"rows": 4}),
    )
    take_product_down = forms.BooleanField(label="违规下架关联商品", required=False)
    credit_penalty = forms.IntegerField(
        label="信用扣分",
        required=False,
        min_value=0,
        max_value=100,
        initial=5,
    )
