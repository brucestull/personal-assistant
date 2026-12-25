# warcrafting/models.py

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models

# ---------------------------------------------------------------------------
# Choices
# ---------------------------------------------------------------------------

PROFESSION_NAME_CHOICES = [
    # Crafting professions
    ("Alchemy", "Alchemy"),
    ("Blacksmithing", "Blacksmithing"),
    ("Enchanting", "Enchanting"),
    ("Engineering", "Engineering"),
    ("Inscription", "Inscription"),
    ("Jewelcrafting", "Jewelcrafting"),
    ("Leatherworking", "Leatherworking"),
    ("Tailoring", "Tailoring"),
    # Gathering professions
    ("Fishing", "Fishing"),
    ("Herbalism", "Herbalism"),
    ("Mining", "Mining"),
    ("Skinning", "Skinning"),
    # Secondary professions
    ("Archaeology", "Archaeology"),
    ("Cooking", "Cooking"),
]


def _specs(wow_class, class_label, *names):
    """Build one dropdown group, e.g. ("druid:balance", "Balance")."""
    return (
        class_label,
        [(f"{wow_class}:{n.lower().replace(' ', '_')}", n) for n in names],
    )


# Grouped by class, so the dropdown is easy to scan.
SPEC_CHOICES = [
    _specs("death_knight", "Death Knight", "Blood", "Frost", "Unholy"),
    _specs("demon_hunter", "Demon Hunter", "Devourer", "Havoc", "Vengeance"),
    _specs("druid", "Druid", "Balance", "Feral", "Guardian", "Restoration"),
    _specs("evoker", "Evoker", "Augmentation", "Devastation", "Preservation"),
    _specs("hunter", "Hunter", "Beast Mastery", "Marksmanship", "Survival"),
    _specs("mage", "Mage", "Arcane", "Fire", "Frost"),
    _specs("monk", "Monk", "Brewmaster", "Mistweaver", "Windwalker"),
    _specs("paladin", "Paladin", "Holy", "Protection", "Retribution"),
    _specs("priest", "Priest", "Discipline", "Holy", "Shadow"),
    _specs("rogue", "Rogue", "Assassination", "Outlaw", "Subtlety"),
    _specs("shaman", "Shaman", "Elemental", "Enhancement", "Restoration"),
    _specs("warlock", "Warlock", "Affliction", "Demonology", "Destruction"),
    _specs("warrior", "Warrior", "Arms", "Fury", "Protection"),
]


class TimeStampedModel(models.Model):
    """Abstract base model for created/updated timestamps."""

    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Profession(TimeStampedModel):
    """
    Base profession type: Mining, Herbalism, Blacksmithing, etc.
    Expansion-specific tiers hang off this via ProfessionTier.
    """

    class Kind(models.TextChoices):
        CRAFTING = "crafting", "Crafting"
        GATHERING = "gathering", "Gathering"
        SECONDARY = "secondary", "Secondary"

    KIND_BY_NAME = {
        "Herbalism": Kind.GATHERING,
        "Mining": Kind.GATHERING,
        "Skinning": Kind.GATHERING,
        "Archaeology": Kind.SECONDARY,
        "Cooking": Kind.SECONDARY,
        "Fishing": Kind.SECONDARY,
    }

    name = models.CharField(
        max_length=64,
        unique=True,
        choices=PROFESSION_NAME_CHOICES,
        help_text="Select a World of Warcraft profession.",
    )
    kind = models.CharField(
        max_length=16,
        choices=Kind.choices,
        blank=True,
        help_text="Filled in automatically from the profession.",
    )

    class Meta:
        ordering = ["name"]

    def save(self, *args, **kwargs):
        """Fill in kind from the profession name when it is blank."""
        if not self.kind:
            self.kind = self.KIND_BY_NAME.get(self.name, self.Kind.CRAFTING)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.name

    @property
    def characters(self):
        """Characters with this profession in any expansion, each listed once."""
        return Character.objects.filter(professions__profession=self).distinct()

    @property
    def tier_names(self) -> str:
        """
        Convenience summary of expansion tiers, oldest first, e.g.
        'Classic, Burning Crusade, Wrath of the Lich King'.
        """
        tiers = self.tiers.order_by("expansion_order").values_list(
            "expansion_label", flat=True
        )
        return ", ".join(tiers)


class ProfessionTier(TimeStampedModel):
    """
    Expansion-specific "section" of a profession, e.g. 'Cataclysm Mining'.

    Example:
        Profession(name="Mining")
        ProfessionTier(profession=Mining, expansion_label="Cataclysm")
        -> "Cataclysm Mining"
    """

    class ExpansionLabel(models.TextChoices):
        CLASSIC = "Classic", "Classic"
        BURNING_CRUSADE = "Burning Crusade", "The Burning Crusade"
        WRATH = "Wrath of the Lich King", "Wrath of the Lich King"
        CATACLYSM = "Cataclysm", "Cataclysm"
        MISTS = "Mists of Pandaria", "Mists of Pandaria"
        WARLORDS = "Warlords of Draenor", "Warlords of Draenor"
        LEGION = "Legion", "Legion"
        BFA = "Battle for Azeroth", "Battle for Azeroth"
        SHADOWLANDS = "Shadowlands", "Shadowlands"
        DRAGONFLIGHT = "Dragonflight", "Dragonflight"
        WAR_WITHIN = "The War Within", "The War Within"
        MIDNIGHT = "Midnight", "Midnight"

    # Default max skill per expansion tier
    EXPANSION_MAX_SKILLS = {
        "Classic": 300,
        "Burning Crusade": 75,
        "Wrath of the Lich King": 75,
        "Cataclysm": 75,
        "Mists of Pandaria": 75,
        "Warlords of Draenor": 100,
        "Legion": 100,
        "Battle for Azeroth": 175,
        "Shadowlands": 150,
        "Dragonflight": 100,
        "The War Within": 100,
        "Midnight": 100,
    }

    # Professions that differ from their expansion's default
    MAX_SKILL_OVERRIDES = {
        ("Alchemy", "Shadowlands"): 175,
        ("Archaeology", "Classic"): 950,  # one skill bar for all expansions
        ("Fishing", "The War Within"): 300,
        ("Fishing", "Midnight"): 300,
    }

    profession = models.ForeignKey(
        Profession,
        on_delete=models.CASCADE,
        related_name="tiers",
    )
    expansion_label = models.CharField(
        max_length=64,
        choices=ExpansionLabel.choices,
        help_text="Expansion that introduced this tier.",
    )
    max_skill = models.PositiveIntegerField(
        blank=True,
        null=True,
        help_text="Max skill for this tier (auto-filled if left blank).",
    )
    expansion_order = models.PositiveSmallIntegerField(
        default=0,
        editable=False,
        help_text="Release order, so the newest expansion sorts first.",
    )
    guide_url = models.URLField(
        "Guide URL",
        blank=True,
        help_text="Leveling or specialization guide for this tier.",
    )

    class Meta:
        unique_together = ("profession", "expansion_label")
        ordering = ["profession__name", "-expansion_order"]

    def save(self, *args, **kwargs):
        """Auto-fill max_skill, and keep expansion_order matching the label."""
        if self.max_skill is None:
            self.max_skill = self.MAX_SKILL_OVERRIDES.get(
                (self.profession.name, self.expansion_label),
                self.EXPANSION_MAX_SKILLS.get(self.expansion_label),
            )
        if self.expansion_label in self.ExpansionLabel.values:
            self.expansion_order = (
                self.ExpansionLabel.values.index(self.expansion_label) + 1
            )
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.expansion_label} {self.profession.name}"


class Character(TimeStampedModel):
    class WowClass(models.TextChoices):
        WARRIOR = "warrior", "Warrior"
        PALADIN = "paladin", "Paladin"
        HUNTER = "hunter", "Hunter"
        ROGUE = "rogue", "Rogue"
        PRIEST = "priest", "Priest"
        DEATH_KNIGHT = "death_knight", "Death Knight"
        SHAMAN = "shaman", "Shaman"
        MAGE = "mage", "Mage"
        WARLOCK = "warlock", "Warlock"
        MONK = "monk", "Monk"
        DRUID = "druid", "Druid"
        DEMON_HUNTER = "demon_hunter", "Demon Hunter"
        EVOKER = "evoker", "Evoker"

    class WowRace(models.TextChoices):
        # Original races
        HUMAN = "human", "Human"
        ORC = "orc", "Orc"
        NIGHT_ELF = "night_elf", "Night Elf"
        UNDEAD = "undead", "Undead"
        TAUREN = "tauren", "Tauren"
        TROLL = "troll", "Troll"
        GNOME = "gnome", "Gnome"
        DWARF = "dwarf", "Dwarf"
        # The Burning Crusade
        BLOOD_ELF = "blood_elf", "Blood Elf"
        DRAENEI = "draenei", "Draenei"
        # Cataclysm
        GOBLIN = "goblin", "Goblin"
        WORGEN = "worgen", "Worgen"
        # Mists of Pandaria
        PANDAREN = "pandaren", "Pandaren"
        # Battle for Azeroth - Allied Races
        VOID_ELF = "void_elf", "Void Elf"
        LIGHTFORGED_DRAENEI = "lightforged_draenei", "Lightforged Draenei"
        HIGHMOUNTAIN_TAUREN = "highmountain_tauren", "Highmountain Tauren"
        NIGHTBORNE = "nightborne", "Nightborne"
        DARK_IRON_DWARF = "dark_iron_dwarf", "Dark Iron Dwarf"
        MAGHAR_ORC = "maghar_orc", "Mag'har Orc"
        ZANDALARI_TROLL = "zandalari_troll", "Zandalari Troll"
        KUL_TIRAN = "kul_tiran", "Kul Tiran"
        MECHAGNOME = "mechagnome", "Mechagnome"
        VULPERA = "vulpera", "Vulpera"
        # Dragonflight
        DRACTHYR = "dracthyr", "Dracthyr"
        # The War Within
        EARTHEN = "earthen", "Earthen"
        # Midnight
        HARANIR = "haranir", "Haranir"

    class Faction(models.TextChoices):
        ALLIANCE = "alliance", "Alliance"
        HORDE = "horde", "Horde"

    class Region(models.TextChoices):
        US = "us", "Americas & Oceania"
        EU = "eu", "Europe"
        KR = "kr", "Korea"
        TW = "tw", "Taiwan"

    class RosterRole(models.IntegerChoices):
        """Numbered so that mains sort first and parked characters last."""

        MAIN = 1, "Main"
        ALT = 2, "Alt"
        BANK = 3, "Bank"
        PARKED = 4, "Parked"

    # Races missing here (Pandaren, Dracthyr, Earthen, Haranir) can be either.
    FACTION_BY_RACE = {
        **dict.fromkeys(
            [
                "human",
                "night_elf",
                "gnome",
                "dwarf",
                "draenei",
                "worgen",
                "void_elf",
                "lightforged_draenei",
                "dark_iron_dwarf",
                "kul_tiran",
                "mechagnome",
            ],
            "alliance",
        ),
        **dict.fromkeys(
            [
                "orc",
                "undead",
                "tauren",
                "troll",
                "blood_elf",
                "goblin",
                "highmountain_tauren",
                "nightborne",
                "maghar_orc",
                "zandalari_troll",
                "vulpera",
            ],
            "horde",
        ),
    }

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="wow_characters",
    )
    name = models.CharField(max_length=64)
    region = models.CharField(max_length=2, choices=Region.choices, default=Region.US)
    realm = models.CharField(
        max_length=64, blank=True, help_text="Realm name, e.g. 'Area 52'."
    )
    roster_role = models.PositiveSmallIntegerField(
        choices=RosterRole.choices,
        default=RosterRole.ALT,
        help_text="Mains are listed first, parked characters last.",
    )
    faction = models.CharField(
        max_length=8,
        choices=Faction.choices,
        blank=True,
        help_text="Filled in from race. Only needed for races that can be either.",
    )
    wow_class = models.CharField(
        max_length=32,
        choices=WowClass.choices,
        help_text="Character class (Warrior, Mage, etc.).",
    )
    race = models.CharField(
        max_length=32,
        choices=WowRace.choices,
        help_text="Character race.",
    )
    level = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        help_text="Current character level.",
    )
    spec = models.CharField(
        "Specialization",
        max_length=32,
        choices=SPEC_CHOICES,
        blank=True,
        help_text="Main specialization.",
    )
    item_level = models.PositiveSmallIntegerField(
        null=True, blank=True, help_text="Equipped item level."
    )
    gold = models.PositiveIntegerField(
        default=0, help_text="Whole gold pieces carried by this character."
    )
    notes = models.TextField(
        blank=True, help_text="What this character is for, or what to do next."
    )

    professions = models.ManyToManyField(
        ProfessionTier,
        through="CharacterProfession",
        related_name="characters",
        blank=True,
        help_text="Expansion-specific professions for this character.",
    )

    class Meta:
        ordering = ["owner__username", "roster_role", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "region", "realm", "name"],
                name="warcrafting_unique_character_per_realm",
            ),
        ]

    def clean(self):
        super().clean()
        if self.spec and not self.spec.startswith(f"{self.wow_class}:"):
            raise ValidationError(
                "The specialization belongs to a different class than this character."
            )

    def save(self, *args, **kwargs):
        """Fill in faction for races that only have one."""
        self.faction = self.FACTION_BY_RACE.get(self.race, self.faction)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.name} ({self.owner})"

    def profession_summary(self) -> str:
        """
        Comma-separated summary of this character's profession tiers with
        current skill levels, or 'No professions' if none.
        """
        char_profs = self.character_professions.select_related(
            "profession_tier__profession"
        )
        if not char_profs.exists():
            return "No professions"
        parts = []
        for cp in char_profs:
            tier = cp.profession_tier
            if tier.max_skill:
                skill_info = f"{cp.current_skill}/{tier.max_skill}"
            else:
                skill_info = str(cp.current_skill)
            parts.append(f"{tier} ({skill_info})")
        return ", ".join(parts)

    profession_summary.short_description = "Professions"

    @property
    def base_professions(self):
        """This character's professions (e.g. Alchemy), each listed once."""
        return Profession.objects.filter(tiers__characters=self).distinct()

    def profession_headline(self) -> str:
        """
        One entry per profession, showing only its newest expansion tier, e.g.
        'Midnight Alchemy 88/100, The War Within Fishing 60/300'.
        """
        newest = {}
        for cp in self.character_professions.all():
            tier = cp.profession_tier
            best = newest.get(tier.profession_id)
            if (
                best is None
                or tier.expansion_order > best.profession_tier.expansion_order
            ):
                newest[tier.profession_id] = cp
        if not newest:
            return "No professions"
        return ", ".join(
            f"{cp.profession_tier} {cp.skill_display}"
            for cp in sorted(
                newest.values(), key=lambda cp: cp.profession_tier.profession.name
            )
        )

    profession_headline.short_description = "Professions (newest tier)"

    def total_gold(self) -> int:
        return self.gold

    total_gold.short_description = "Gold (g)"

    @property
    def profile_line(self) -> str:
        """
        Nicely formatted 'armory-style' summary.

        Example:
            '70 Night Elf Druid'
        """
        return f"{self.level} {self.get_race_display()} {self.get_wow_class_display()}"


class CharacterProfession(TimeStampedModel):
    """
    Through model for Character <-> ProfessionTier M2M.
    Stores the character's current skill level in a specific profession tier.
    """

    character = models.ForeignKey(
        Character,
        on_delete=models.CASCADE,
        related_name="character_professions",
    )
    profession_tier = models.ForeignKey(
        ProfessionTier,
        on_delete=models.CASCADE,
        related_name="character_professions",
    )
    current_skill = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        help_text="Your current skill level in this expansion tier.",
    )
    focus = models.CharField(
        max_length=100,
        blank=True,
        help_text="What this character specializes in, e.g. 'Potions'.",
    )
    notes = models.TextField(blank=True)

    class Meta:
        unique_together = ("character", "profession_tier")
        ordering = [
            "character__roster_role",
            "character__name",
            "profession_tier__profession__name",
            "-profession_tier__expansion_order",
        ]

    def __str__(self) -> str:
        return (
            f"{self.character.name} - {self.profession_tier} " f"({self.current_skill})"
        )

    @property
    def skill_display(self) -> str:
        """Skill as '88/100', or just '88' if the max is unknown."""
        if self.profession_tier.max_skill:
            return f"{self.current_skill}/{self.profession_tier.max_skill}"
        return str(self.current_skill)

    @property
    def skill_percentage(self):
        """Percentage progress toward max skill, or None if max is unknown."""
        if self.profession_tier.max_skill:
            return round((self.current_skill / self.profession_tier.max_skill) * 100, 1)
        return None


class Asset(TimeStampedModel):
    """
    Track per-character assets that are not meant to be shared:
    - Gold (per character)
    - Soulbound items
    - Unique mounts/pets you want to track at a character level
    """

    class Category(models.TextChoices):
        GOLD = "gold", "Gold"
        CURRENCY = "currency", "Currency"
        GEAR = "gear", "Gear"
        MOUNT = "mount", "Mount"
        PET = "pet", "Pet"
        OTHER = "other", "Other"

    character = models.ForeignKey(
        Character,
        on_delete=models.CASCADE,
        related_name="assets",
    )
    name = models.CharField(
        max_length=128,
        help_text="E.g. 'Gold', 'Ashes of Al'ar', 'Timewarped Badge'.",
    )
    category = models.CharField(
        max_length=16,
        choices=Category.choices,
        default=Category.OTHER,
    )
    quantity = models.PositiveIntegerField(
        default=0,
        help_text=(
            "For GOLD, treat this as 'whole gold pieces'. "
            "For items, use count (e.g. 1 for a unique mount)."
        ),
    )
    is_unique = models.BooleanField(
        default=False,
        help_text="Check if this is meant to be a unique/soulbound thing.",
    )
    notes = models.TextField(
        blank=True,
        help_text="Optional notes (where it dropped, why it matters, etc.).",
    )

    class Meta:
        ordering = ["character__owner__username", "character__name", "name"]
        unique_together = ("character", "name", "category")

    def __str__(self) -> str:
        return f"{self.name} ({self.character.name})"
