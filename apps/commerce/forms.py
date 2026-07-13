from django import forms

from apps.accounts.models import ShippingAddress

from .models import Payment


class CheckoutForm(forms.Form):
    address = forms.ModelChoiceField(
        label="收货地址", queryset=ShippingAddress.objects.none()
    )
    payment_provider = forms.ChoiceField(
        label="支付方式", choices=Payment.Provider.choices
    )
    notice_confirmed = forms.BooleanField(label="我已阅读并确认残次品购买须知")

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        field = self.fields["address"]
        if isinstance(field, forms.ModelChoiceField):
            field.queryset = ShippingAddress.objects.filter(user=user).select_related(
                "region"
            )


class ShipmentForm(forms.Form):
    carrier = forms.CharField(label="承运商", max_length=100)
    tracking_number = forms.CharField(label="运单号", max_length=100)


class TradeReviewForm(forms.Form):
    rating = forms.TypedChoiceField(
        label="评分",
        choices=((5, "5 星"), (4, "4 星"), (3, "3 星"), (2, "2 星"), (1, "1 星")),
        coerce=int,
    )
    content = forms.CharField(
        label="评价内容",
        max_length=1000,
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
    )
