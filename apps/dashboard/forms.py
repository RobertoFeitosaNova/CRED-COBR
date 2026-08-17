from django import forms

from apps.collections.models import CollectionStatus


class CollectionUpdateForm(forms.ModelForm):
    class Meta:
        model = CollectionStatus
        fields = ["status", "notes", "expected_payment_date", "expected_amount", "next_action"]
        widgets = {"expected_payment_date": forms.DateInput(attrs={"type": "date"})}


class PaymentPromiseForm(forms.Form):
    promised_date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    promised_amount = forms.DecimalField(min_value=0, max_digits=14, decimal_places=2)


class PaymentAgreementForm(forms.Form):
    negotiated_amount = forms.DecimalField(min_value=0, max_digits=14, decimal_places=2)
    installment_count = forms.IntegerField(min_value=1)
    first_due_date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    periodicity_days = forms.IntegerField(min_value=1, initial=30)
