from django import forms
from .asset_validation import photo_file, glb_file, target_file


class MultiplePhotosInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class PhotosField(forms.FileField):
    def clean(self, data, initial=None):
        if not data:
            return []
        uploads = data if isinstance(data, (tuple, list)) else [data]
        if len(uploads) > 5:
            raise forms.ValidationError('Add up to five photos at a time.')
        return [photo_file(super(PhotosField, self).clean(upload, initial)) for upload in uploads]


class AssetForm(forms.Form):
    photos = PhotosField(required=False, widget=MultiplePhotosInput(attrs={'accept': 'image/jpeg,image/png,image/webp'}))
    model = forms.FileField(required=False, widget=forms.FileInput(attrs={'accept': '.glb'}))
    target = forms.FileField(required=False, widget=forms.FileInput(attrs={'accept': '.mind'}))
    source_photo = forms.UUIDField(required=False)
    illustrative = forms.BooleanField(required=False)

    def clean_model(self):
        upload = self.cleaned_data.get('model')
        return glb_file(upload) if upload else None

    def clean_target(self):
        upload = self.cleaned_data.get('target')
        return target_file(upload) if upload else None

    def clean(self):
        data = super().clean()
        if not self.errors and not any(data.get(key) for key in ['photos', 'model', 'target']):
            raise forms.ValidationError('Choose at least one photo or model to save.')
        if data.get('target') and not data.get('source_photo'):
            raise forms.ValidationError('Choose the photo used to prepare the image target.')
        return data
