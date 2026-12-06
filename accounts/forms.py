from django import forms
from .models import User


class RoleForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["role"]
        widgets = {"role": forms.RadioSelect}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["role"].required = True
        self.fields["role"].choices = User.Role.choices
