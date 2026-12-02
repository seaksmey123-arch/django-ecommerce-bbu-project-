from django import forms
from .models import Order


class OrderCreateForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ["full_name", "email", "phone", "address", "payment_method"]
        widgets = {
            "full_name": forms.TextInput(attrs={"class": "w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"}),
            "email": forms.EmailInput(attrs={"class": "w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"}),
            "phone": forms.TextInput(attrs={"class": "w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"}),
            "address": forms.Textarea(attrs={"rows": 3, "class": "w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"}),
            "payment_method": forms.RadioSelect(),
        }