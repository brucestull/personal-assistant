"""Seed professions and tiers, fill the new fields, and copy gold to Character."""

from django.db import migrations
from django.db.models import Sum

EXPANSIONS = [
    ("Classic", 300),
    ("Burning Crusade", 75),
    ("Wrath of the Lich King", 75),
    ("Cataclysm", 75),
    ("Mists of Pandaria", 75),
    ("Warlords of Draenor", 100),
    ("Legion", 100),
    ("Battle for Azeroth", 175),
    ("Shadowlands", 150),
    ("Dragonflight", 100),
    ("The War Within", 100),
    ("Midnight", 100),
]
OVERRIDES = {
    ("Alchemy", "Shadowlands"): 175,
    ("Archaeology", "Classic"): 950,
    ("Fishing", "The War Within"): 300,
    ("Fishing", "Midnight"): 300,
}
KINDS = {
    "Alchemy": "crafting", "Blacksmithing": "crafting", "Enchanting": "crafting",
    "Engineering": "crafting", "Inscription": "crafting",
    "Jewelcrafting": "crafting", "Leatherworking": "crafting",
    "Tailoring": "crafting", "Herbalism": "gathering", "Mining": "gathering",
    "Skinning": "gathering", "Archaeology": "secondary", "Cooking": "secondary",
    "Fishing": "secondary",
}
ALLIANCE = [
    "human", "night_elf", "gnome", "dwarf", "draenei", "worgen", "void_elf",
    "lightforged_draenei", "dark_iron_dwarf", "kul_tiran", "mechagnome",
]
HORDE = [
    "orc", "undead", "tauren", "troll", "blood_elf", "goblin",
    "highmountain_tauren", "nightborne", "maghar_orc", "zandalari_troll", "vulpera",
]


def forwards(apps, schema_editor):
    Profession = apps.get_model("warcrafting", "Profession")
    ProfessionTier = apps.get_model("warcrafting", "ProfessionTier")
    Character = apps.get_model("warcrafting", "Character")
    Asset = apps.get_model("warcrafting", "Asset")

    for name, kind in KINDS.items():
        profession, _ = Profession.objects.get_or_create(name=name)
        profession.kind = kind
        profession.save()
        for order, (label, default) in enumerate(EXPANSIONS, start=1):
            wanted = OVERRIDES.get((name, label), default)
            tiers = ProfessionTier.objects.filter(
                profession=profession, expansion_label=label
            )
            if tiers.exists():
                tiers.update(expansion_order=order)
                # Only correct the old automatic value, never a hand-typed one.
                tiers.filter(max_skill=default).update(max_skill=wanted)
            elif name != "Archaeology" or label == "Classic":
                ProfessionTier.objects.create(
                    profession=profession,
                    expansion_label=label,
                    expansion_order=order,
                    max_skill=wanted,
                )

    Character.objects.filter(race__in=ALLIANCE).update(faction="alliance")
    Character.objects.filter(race__in=HORDE).update(faction="horde")
    # Gold asset rows are kept, so nothing is lost if this is reversed.
    for row in (
        Asset.objects.filter(category="gold")
        .order_by()
        .values("character")
        .annotate(total=Sum("quantity"))
    ):
        Character.objects.filter(pk=row["character"]).update(gold=row["total"])


class Migration(migrations.Migration):

    dependencies = [("warcrafting", "0005_character_and_profession_details")]

    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
