from django import forms
from .models import Experience


class ExperienceForm(forms.ModelForm):
    class Meta:
        model = Experience
        fields = ["title", "trigger_type", "explanation"]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "e.g. Inside an electric motor"}),
            "explanation": forms.Textarea(attrs={"rows": 7, "placeholder": "What should your learners discover? Describe the object, key parts, and learning objectives."}),
            "trigger_type": forms.RadioSelect,
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["trigger_type"].choices = [
            ("qr", "QR code"), ("image", "Image target"),
        ]
        # Preserve existing metadata created in staff admin before the editor existed.
        if self.instance.pk and self.instance.trigger_type == "object":
            self.fields["trigger_type"].choices.append(("object", "Object target (planned)"))
