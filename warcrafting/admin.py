# warcrafting/admin.py

from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html, format_html_join

from .models import Asset, Character, CharacterProfession, Profession, ProfessionTier


def change_link(obj, text=None):
    """Link to an object's admin change page."""
    url = reverse(
        f"admin:{obj._meta.app_label}_{obj._meta.model_name}_change", args=[obj.pk]
    )
    return format_html('<a href="{}">{}</a>', url, text or obj)


# ---------------------------------------------------------------------------
# Inlines
# ---------------------------------------------------------------------------


class ProfessionTierInline(admin.TabularInline):
    """A profession's expansion tiers, newest first."""

    model = ProfessionTier
    extra = 0
    fields = ("expansion_label", "max_skill", "guide_url")
    show_change_link = True


class CharacterProfessionInline(admin.TabularInline):
    """A character's professions and skill levels."""

    model = CharacterProfession
    extra = 1
    fields = ("profession_tier", "current_skill", "focus", "tier_link")
    readonly_fields = ("tier_link",)
    autocomplete_fields = ("profession_tier",)
    show_change_link = True

    @admin.display(description="Who else has it")
    def tier_link(self, obj):
        if not obj.pk:
            return "—"
        return change_link(obj.profession_tier)


class TierCharacterInline(admin.TabularInline):
    """The characters that have a profession tier."""

    model = CharacterProfession
    extra = 0
    fields = ("character", "current_skill", "focus", "character_link")
    readonly_fields = ("character_link",)
    autocomplete_fields = ("character",)
    verbose_name = "character"
    verbose_name_plural = "characters"

    @admin.display(description="Open")
    def character_link(self, obj):
        if not obj.pk:
            return "—"
        return change_link(obj.character, obj.character.name)


class AssetInline(admin.TabularInline):
    """A character's assets."""

    model = Asset
    extra = 0
    fields = ("name", "category", "quantity", "is_unique")
    show_change_link = True


# ---------------------------------------------------------------------------
# Professions
# ---------------------------------------------------------------------------


@admin.register(Profession)
class ProfessionAdmin(admin.ModelAdmin):
    list_display = ("name", "kind", "character_names", "tier_count", "tier_names_short")
    list_filter = ("kind",)
    search_fields = ("name",)
    fields = ("name", "kind", "character_table")
    readonly_fields = ("character_table",)
    inlines = [ProfessionTierInline]

    @admin.display(description="Characters")
    def character_names(self, obj):
        links = [(change_link(c, c.name),) for c in obj.characters]
        return format_html_join(", ", "{}", links) or "—"

    @admin.display(description="Characters")
    def character_table(self, obj):
        """Every character with this profession, with the skill in each tier."""
        rows = (
            CharacterProfession.objects.filter(profession_tier__profession=obj)
            .select_related("character", "profession_tier__profession")
            .order_by(
                "character__roster_role",
                "character__name",
                "character",
                "-profession_tier__expansion_order",
            )
        )
        skills = {}
        for cp in rows:
            skills.setdefault(cp.character, []).append(
                f"{cp.profession_tier.expansion_label} {cp.skill_display}"
            )
        if not skills:
            return "No characters have this profession yet."
        return format_html(
            "<ul>{}</ul>",
            format_html_join(
                "",
                "<li>{}: {}</li>",
                (
                    (change_link(character, character.name), ", ".join(tiers))
                    for character, tiers in skills.items()
                ),
            ),
        )

    @admin.display(description="Expansion tiers")
    def tier_count(self, obj):
        return obj.tiers.count()

    @admin.display(description="Expansions")
    def tier_names_short(self, obj):
        names = list(obj.tiers.values_list("expansion_label", flat=True))
        if not names:
            return "—"
        if len(names) > 3:
            return ", ".join(names[:3]) + f" (+{len(names) - 3} more)"
        return ", ".join(names)


@admin.register(ProfessionTier)
class ProfessionTierAdmin(admin.ModelAdmin):
    list_display = ("__str__", "expansion_label", "max_skill", "guide_url")
    list_filter = ("expansion_label", "profession")
    list_select_related = ("profession",)
    search_fields = ("profession__name", "expansion_label")
    autocomplete_fields = ("profession",)
    ordering = ("profession__name", "-expansion_order")
    inlines = [TierCharacterInline]


@admin.register(CharacterProfession)
class CharacterProfessionAdmin(admin.ModelAdmin):
    list_display = (
        "character",
        "profession_tier",
        "current_skill",
        "skill_percentage",
        "focus",
    )
    list_editable = ("current_skill", "focus")
    list_filter = (
        "profession_tier__expansion_label",
        "profession_tier__profession",
        "character__roster_role",
    )
    list_select_related = ("character__owner", "profession_tier__profession")
    search_fields = (
        "character__name",
        "character__owner__username",
        "profession_tier__profession__name",
        "focus",
    )
    autocomplete_fields = ("character", "profession_tier")
    ordering = (
        "character__roster_role",
        "character__name",
        "profession_tier__profession__name",
        "-profession_tier__expansion_order",
    )

    @admin.display(description="Progress")
    def skill_percentage(self, obj):
        pct = obj.skill_percentage
        return f"{pct}%" if pct is not None else "—"


# ---------------------------------------------------------------------------
# Characters
# ---------------------------------------------------------------------------


@admin.register(Character)
class CharacterAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "roster_role",
        "spec_and_class",
        "profession_headline",
        "level",
        "item_level",
        "gold",
    )
    list_editable = ("roster_role", "level", "item_level", "gold")
    list_filter = (
        "roster_role",
        "professions__profession",
        "professions__expansion_label",
        "wow_class",
        "faction",
        "realm",
        "owner",
    )
    search_fields = (
        "name",
        "realm",
        "notes",
        "owner__username",
        "owner__email",
    )
    autocomplete_fields = ("owner",)
    ordering = ("owner__username", "roster_role", "name")
    inlines = [CharacterProfessionInline, AssetInline]
    fieldsets = (
        (None, {"fields": (("name", "roster_role"), ("realm", "region"), "owner")}),
        (
            "Character",
            {
                "fields": (
                    ("wow_class", "spec"),
                    ("race", "faction"),
                    ("level", "item_level", "gold"),
                    "notes",
                )
            },
        ),
    )

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .prefetch_related("character_professions__profession_tier__profession")
        )

    @admin.display(description="Class", ordering="wow_class")
    def spec_and_class(self, obj):
        return f"{obj.get_spec_display()} {obj.get_wow_class_display()}".strip()

    def get_changeform_initial_data(self, request):
        """New characters belong to whoever is adding them."""
        return {
            "owner": request.user.pk,
            **super().get_changeform_initial_data(request),
        }


@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "character",
        "get_owner",
        "category",
        "quantity",
        "is_unique",
    )
    list_filter = ("category", "is_unique", "character__owner")
    search_fields = (
        "name",
        "character__name",
        "character__owner__username",
        "character__owner__email",
    )
    autocomplete_fields = ("character",)
    ordering = (
        "character__owner__username",
        "character__name",
        "category",
        "name",
    )

    def get_owner(self, obj: Asset):
        return obj.character.owner

    get_owner.short_description = "Owner"
    get_owner.admin_order_field = "character__owner__username"
