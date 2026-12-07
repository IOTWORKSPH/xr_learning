from django import forms
from django.core.validators import MaxLengthValidator
from .models import Experience


class ExperienceForm(forms.ModelForm):
    class Meta:
        model = Experience
        fields = ["title", "learning_goal", "explanation", "reflection_question", "trigger_type"]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "e.g. Discover the parts of an electric motor", "autocomplete": "off", "data-preview": "title"}),
            "learning_goal": forms.Textarea(attrs={"rows": 2, "placeholder": "e.g. Learners can identify the rotor and explain which part moves.", "data-preview": "goal"}),
            "explanation": forms.Textarea(attrs={"rows": 8, "placeholder": "Imagine explaining this to a learner beside you. What is it? How does it work? What should they notice?", "data-preview": "explanation"}),
            "reflection_question": forms.TextInput(attrs={"placeholder": "e.g. Which part of the motor rotates?", "data-preview": "question"}),
            "trigger_type": forms.RadioSelect,
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["explanation"].max_length = 10000
        self.fields["explanation"].validators.append(MaxLengthValidator(10000))
        self.fields["explanation"].widget.attrs["maxlength"] = 10000
        self.fields["trigger_type"].choices = [
            ("qr", "A QR code"), ("image", "A printed image"),
            ("both", "Both QR code and image"),
        ]
        # Preserve existing metadata created in staff admin before the editor existed.
        if self.instance.pk and self.instance.trigger_type == "object":
            self.fields["trigger_type"].choices.append(("object", "Object target (planned)"))
