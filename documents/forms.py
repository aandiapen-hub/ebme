from django import forms
from  django_filter_table.forms  import HTMXMultiPickerWidget
from audits.models import AuditLocation

from .models import (
    TblDocuments,
    TblDocumentLinks,
    TemporaryUpload,
    DocumentTypes,
    TempUploadGroup,
)

from documents.services.documents import create_document_from_file

from assets.models import Tblbrands


class DocumentCreateForm(forms.ModelForm):
    document_bytea = forms.FileField(
        widget=forms.FileInput(attrs={"capture": "environment"})
    )

    class Meta:
        model = TblDocuments
        fields = [
            "document_name",
            "document_description",
            "document_type_id",
        ]


class LinkTemporaryDocumentForm(forms.Form):
    pass


class DocumentUpdateForm(forms.ModelForm):
    class Meta:
        model = TblDocuments
        fields = (
            "document_name",
            "document_description",
            "document_type_id",
        )

    document_bytea = forms.FileField(required=False)


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True

    def __init__(self, attrs=None):
        default_attrs = {
            "accept": "image/*",  # Accept only images
            "capture": "environment",  # Suggest rear camera on mobile
        }
        if attrs:
            default_attrs.update(attrs)
        super().__init__(attrs=default_attrs)


class MultipleFileField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput())
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_file_clean = super().clean

        if isinstance(data, (list, tuple)):
            result = [single_file_clean(d, initial) for d in data]
        else:
            result = [single_file_clean(data, initial)]
        return result


class TempFileUploadForm(forms.ModelForm):
    files = MultipleFileField(required=True)

    def clean_files(self):
        uploaded_files = self.cleaned_data.get("files", [])
        allowed_types = ["image/jpeg", "image/png", "image/jpg", "application/pdf"]
        max_size = 5 * 1024 * 1024  # 5 MB

        for file in uploaded_files:
            if file.content_type not in allowed_types:
                raise forms.ValidationError(
                    f"{file.name}: Unsupported file type. Allowed: JPEG, PNG."
                )

            if file.size > max_size:
                raise forms.ValidationError(
                    f"{file.name}: File size must be under 5MB."
                )
        return uploaded_files

    class Meta:
        model = TemporaryUpload
        fields = ()



class DocumentLinkUpdateForm(forms.ModelForm):
    class Meta:
        model = TblDocumentLinks
        fields = (
            "documentid",
            "content_type",
            "object_id",
            "customer",
        )
        widgets = {
            "documentid": HTMXMultiPickerWidget(
                model=TblDocumentLinks, 
                fieldname='documentid',
            ),
            "content_type":HTMXMultiPickerWidget(
                model=TblDocumentLinks, 
                fieldname='content_type',
            ),
         }


class BulkLinkDocument(forms.Form):
    document = forms.FileField(
        required=True,
        widget=forms.FileInput(
            attrs={
                "accept": "image/*",  # Accept only images
                "capture": "environment",  # Suggest rear camera on mobile
            }
        ),
    )
    document_type = forms.ModelChoiceField(required=True, queryset=DocumentTypes.objects.all())
    document_name = forms.CharField(
        required=False,
        widget=forms.TextInput(
            attrs={"autofocus": None, "placeholder": "Name (Optional)"}
        ),
    )
    document_description = forms.CharField(
        required=False,
        widget=forms.TextInput(
            attrs={"autofocus": None, "placeholder": "Description (Optional)"}
        ),
    )
    source_object = forms.IntegerField(widget=forms.HiddenInput(), required=False)

    def clean(self):
        cleaned_data = super().clean()
        uploaded_file = cleaned_data.get("document")

        document_name = cleaned_data["document_name"] or uploaded_file.name
        document = create_document_from_file(
            uploaded_file=uploaded_file,
            document_type_id=cleaned_data["document_type"],
            document_name=document_name,
            document_description=cleaned_data["document_description"],
        )
        cleaned_data["source_object"] = document


class EmptyForm(forms.Form):
    pass


class TempUploadGroupUpdateForm(forms.ModelForm):
    document_type_id = forms.ModelChoiceField(
        queryset = DocumentTypes.objects.filter(processable=True)
    )

    class Meta:
        model = TempUploadGroup
        fields = (
            'document_type_id',
            'search_text'
        )


class AssetDataUpdate(forms.Form):
    GTIN = forms.CharField(required=False)
    SERIAL = forms.CharField(required=False)
    ASSET_NO = forms.CharField(required=False)
    PROD_DATE = forms.CharField(required=False)
    model_description = forms.CharField(required=False)
    brand_id = forms.ModelMultipleChoiceField(
        queryset=Tblbrands.objects.all(),
        required=False,
        label='Brand',
        widget=HTMXMultiPickerWidget(
            model=Tblbrands,
            fieldname='brandid',
            multiple=True
        )
    )

class ServiceReportDataUpdate(forms.Form):
    SERIAL = forms.CharField(required=False)

class StringListField(forms.Field):
    widget = forms.Textarea

    def prepare_value(self, value):
        if isinstance(value, list):
            str_list = [str(v) for v in value]
            return "\n".join(str_list)
        return value

    def to_python(self, value):
        if not value:
            return []
        return [line.strip() for line in value.splitlines() if line.strip()]


class DeliveryNoteDataUpdate(forms.Form):
    purchase_order = StringListField(required=False)

def get_temp_group_data_update_formclass(group_type):
    GROUP_TYPE_FORM_MAP = {
        'asset_data': AssetDataUpdate,
        'service_report': ServiceReportDataUpdate,
        'delivery_note': DeliveryNoteDataUpdate,
    }
    return GROUP_TYPE_FORM_MAP.get(group_type, AssetDataUpdate)

class TempUploadGroupCreateForm(forms.Form):
    audit_location = forms.ModelChoiceField(
        queryset=AuditLocation.objects.filter(
            status__in=['pending', 'in_progress']
        ),
        empty_label="(None)",
        required=False
    )

