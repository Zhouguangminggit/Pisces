from django import forms
from django.core.exceptions import ValidationError


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    def clean(self, data, initial=None):
        single_clean = super().clean
        if isinstance(data, (list, tuple)):
            return [single_clean(item, initial) for item in data]
        return [single_clean(data, initial)]


class RefundApplicationForm(forms.Form):
    reason = forms.CharField(
        label="退款原因",
        max_length=1000,
        widget=forms.Textarea(attrs={"rows": 5}),
    )
    evidence = MultipleFileField(
        label="证据文件",
        help_text="至少 1 个，最多 5 个；支持 JPG、PNG、WEBP、PDF，单个不超过 10MB。",
        widget=MultipleFileInput(attrs={"accept": ".jpg,.jpeg,.png,.webp,.pdf"}),
    )

    def clean_evidence(self):
        files = self.cleaned_data["evidence"]
        if not 1 <= len(files) <= 5:
            raise ValidationError("请上传 1 至 5 个证据文件。")
        allowed = {"image/jpeg", "image/png", "image/webp", "application/pdf"}
        for uploaded in files:
            if uploaded.size > 10 * 1024 * 1024:
                raise ValidationError("单个证据文件不能超过 10MB。")
            if uploaded.content_type not in allowed:
                raise ValidationError("证据文件格式不支持。")
        return files


class SellerDecisionForm(forms.Form):
    class Decision:
        APPROVE = "approve"
        REJECT = "reject"

    decision = forms.ChoiceField(
        label="处理结果",
        choices=((Decision.APPROVE, "同意退款"), (Decision.REJECT, "拒绝退款")),
    )
    response = forms.CharField(
        label="处理说明",
        max_length=1000,
        widget=forms.Textarea(attrs={"rows": 4}),
    )


class AppealForm(forms.Form):
    reason = forms.CharField(
        label="平台介入说明",
        max_length=1000,
        widget=forms.Textarea(attrs={"rows": 5}),
    )
