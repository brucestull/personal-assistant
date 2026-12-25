# warcrafting/forms.py

from django import forms

from .models import Character, CharacterProfession


class CharacterForm(forms.ModelForm):
    class Meta:
        model = Character
        fields = [
            "name",
            "realm",
            "region",
            "roster_role",
            "wow_class",
            "spec",
            "race",
            "faction",
            "level",
            "item_level",
            "gold",
            "notes",
        ]

    def clean(self):
        """
        Report a duplicate as a form error. Django skips this check by itself,
        because `owner` is not a field on the form.
        """
        cleaned = super().clean()
        if (
            Character.objects.filter(
                owner_id=self.instance.owner_id,
                region=cleaned.get("region"),
                realm=cleaned.get("realm"),
                name=cleaned.get("name"),
            )
            .exclude(pk=self.instance.pk)
            .exists()
        ):
            self.add_error("name", "You already have this character on this realm.")
        return cleaned


class CharacterProfessionForm(forms.ModelForm):
    class Meta:
        model = CharacterProfession
        fields = ["profession_tier", "current_skill", "focus", "notes"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["profession_tier"].label = "Profession Tier"
        self.fields["current_skill"].label = "Current Skill Level"

    def clean(self):
        """Report a duplicate as a form error (`character` is not on the form)."""
        cleaned = super().clean()
        if (
            CharacterProfession.objects.filter(
                character_id=self.instance.character_id,
                profession_tier=cleaned.get("profession_tier"),
            )
            .exclude(pk=self.instance.pk)
            .exists()
        ):
            self.add_error(
                "profession_tier", "This character already has this profession tier."
            )
        return cleaned

    def clean_current_skill(self):
        skill = self.cleaned_data.get("current_skill")
        if skill is None:
            return skill
        tier = self.cleaned_data.get("profession_tier")
        if tier and tier.max_skill is not None and skill > tier.max_skill:
            raise forms.ValidationError(
                f"Skill cannot exceed the tier maximum of {tier.max_skill}."
            )
        return skill
