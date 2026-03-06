from django import forms
from .models import Product
from django_select2.forms import ModelSelect2Widget

class ProductWidget(ModelSelect2Widget):
    model = Product
    search_fields = [
        "part_number__icontains",
        "part_name__icontains",
    ]


class IssueForm(forms.Form):

    product = forms.CharField(
        label="Product",
        max_length=100
    )

    quantity = forms.IntegerField(
        min_value=1,
        label="Quantity"
    )

class InboundForm(forms.Form):

    product = forms.CharField(
        max_length=100,
        label="Product (Part Number)"
    )

    batch_number = forms.CharField(
        max_length=100,
        label="Batch Number"
    )

    quantity = forms.IntegerField(
        min_value=1,
        label="Quantity"
    )
    
class ExcelUploadForm(forms.Form):
    file = forms.FileField()