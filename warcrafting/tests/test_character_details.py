"""Tests for the character/profession details added in migrations 0005 and 0006."""

import importlib

import pytest
from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.urls import reverse

from warcrafting.models import (
    SPEC_CHOICES,
    Asset,
    Character,
    CharacterProfession,
    Profession,
    ProfessionTier,
)

migration = importlib.import_module(
    "warcrafting.migrations.0006_fill_reference_data_and_gold"
)


def make_character(owner, name="Aaa", **kwargs):
    values = {"wow_class": "druid", "race": "night_elf", "level": 80, **kwargs}
    return Character.objects.create(owner=owner, name=name, **values)


def tier(profession, expansion):
    return ProfessionTier.objects.get(
        profession__name=profession, expansion_label=expansion
    )


def learn(character, profession, expansion, skill=5, **kwargs):
    return CharacterProfession.objects.create(
        character=character,
        profession_tier=tier(profession, expansion),
        current_skill=skill,
        **kwargs,
    )


@pytest.fixture
def admin_user(db):
    return get_user_model().objects.create_superuser(
        username="boss", password="testpass123", registration_accepted=True
    )


# --- Seeded data -----------------------------------------------------------


@pytest.mark.django_db
def test_seed_matches_the_model_rules():
    """The migration has its own copy of the values, so check they agree."""
    assert Profession.objects.count() == 14
    assert ProfessionTier.objects.count() == 157
    for t in ProfessionTier.objects.select_related("profession"):
        fresh = ProfessionTier(
            profession=t.profession, expansion_label=t.expansion_label
        )
        t_values = (t.max_skill, t.expansion_order)
        t.delete()
        fresh.save()
        assert (fresh.max_skill, fresh.expansion_order) == t_values, str(t)
    for p in Profession.objects.all():
        assert p.kind == Profession.KIND_BY_NAME.get(p.name, "crafting")


@pytest.mark.django_db
def test_seed_corrects_automatic_max_skill_but_not_typed_one():
    ProfessionTier.objects.filter(
        profession__name="Alchemy", expansion_label="Shadowlands"
    ).update(max_skill=150)
    ProfessionTier.objects.filter(
        profession__name="Alchemy", expansion_label="Classic"
    ).update(max_skill=42)
    migration.forwards(apps, None)
    assert tier("Alchemy", "Shadowlands").max_skill == 175
    assert tier("Alchemy", "Classic").max_skill == 42


@pytest.mark.django_db
def test_migration_copies_gold_and_keeps_assets(user):
    char = make_character(user)
    for name, category, quantity in [
        ("Gold", "gold", 1200),
        ("Stash", "gold", 300),
        ("Mount", "mount", 1),
    ]:
        Asset.objects.create(
            character=char, name=name, category=category, quantity=quantity
        )
    migration.forwards(apps, None)
    char.refresh_from_db()
    assert char.gold == 1500
    assert char.assets.count() == 3


# --- Getting between characters and professions ----------------------------


@pytest.mark.django_db
def test_navigation_lists_each_result_once(user):
    x, y = make_character(user, "X"), make_character(user, "Y")
    make_character(user, "Z")
    learn(x, "Alchemy", "Midnight")
    learn(x, "Alchemy", "Legion")
    learn(x, "Fishing", "Midnight")
    learn(y, "Alchemy", "Legion")
    alchemy = Profession.objects.get(name="Alchemy")
    assert [c.name for c in alchemy.characters] == ["X", "Y"]
    assert [c.name for c in tier("Alchemy", "Midnight").characters.all()] == ["X"]
    assert [p.name for p in x.base_professions] == ["Alchemy", "Fishing"]


@pytest.mark.django_db
def test_headline_shows_newest_tier_only(user):
    char = make_character(user)
    assert char.profession_headline() == "No professions"
    learn(char, "Fishing", "Midnight", 60)
    learn(char, "Alchemy", "Midnight", 88)
    learn(char, "Alchemy", "Classic", 300)
    ProfessionTier.objects.filter(pk=tier("Fishing", "Midnight").pk).update(
        max_skill=None
    )
    assert char.profession_headline() == "Midnight Alchemy 88/100, Midnight Fishing 60"


# --- Character rules -------------------------------------------------------


@pytest.mark.django_db
def test_mains_sort_first(user):
    make_character(user, "Aaa", roster_role=Character.RosterRole.PARKED)
    make_character(user, "Zzz", roster_role=Character.RosterRole.MAIN)
    assert [c.name for c in Character.objects.all()] == ["Zzz", "Aaa"]


@pytest.mark.django_db
def test_faction_follows_race(user):
    assert make_character(user, "A", race="human").faction == "alliance"
    assert make_character(user, "B", race="vulpera", faction="").faction == "horde"
    assert make_character(user, "C", race="haranir").faction == ""
    assert make_character(user, "D", race="haranir", faction="horde").faction == "horde"


def test_every_race_has_a_faction_or_is_known_to_be_neutral():
    neutral = set(Character.WowRace.values) - set(Character.FACTION_BY_RACE)
    assert neutral == {"pandaren", "dracthyr", "earthen", "haranir"}


def test_specs_cover_every_class():
    specs = [value for _, group in SPEC_CHOICES for value, _ in group]
    assert len(specs) == len(set(specs)) == 40
    assert {s.split(":")[0] for s in specs} == set(Character.WowClass.values)


@pytest.mark.django_db
def test_spec_must_match_class(user):
    char = make_character(user, spec="druid:balance")
    char.full_clean()
    char.spec = "mage:fire"
    with pytest.raises(ValidationError):
        char.full_clean()


# --- Web forms -------------------------------------------------------------

CHARACTER_POST = {
    "name": "Aaa",
    "realm": "Area 52",
    "region": "us",
    "roster_role": 1,
    "wow_class": "druid",
    "spec": "druid:balance",
    "race": "night_elf",
    "level": 90,
    "item_level": 300,
    "gold": 5000,
    "notes": "Next: finish the campaign",
}


@pytest.mark.django_db
def test_duplicate_character_shows_message_instead_of_error(client, user):
    client.force_login(user)
    url = reverse("warcrafting:character_create")
    assert client.post(url, CHARACTER_POST).status_code == 302
    response = client.post(url, CHARACTER_POST)
    assert response.status_code == 200
    assert "already have this character" in response.content.decode()
    # The same name on another realm is fine
    other = {**CHARACTER_POST, "realm": "Stormrage"}
    assert client.post(url, other).status_code == 302
    assert Character.objects.count() == 2


@pytest.mark.django_db
def test_another_user_can_have_the_same_character(client, user, another_user):
    make_character(another_user, "Aaa", realm="Area 52")
    client.force_login(user)
    response = client.post(reverse("warcrafting:character_create"), CHARACTER_POST)
    assert response.status_code == 302


@pytest.mark.django_db
def test_wrong_spec_shows_message(client, user):
    client.force_login(user)
    response = client.post(
        reverse("warcrafting:character_create"),
        {**CHARACTER_POST, "spec": "mage:fire"},
    )
    assert response.status_code == 200
    assert Character.objects.count() == 0
    assert response.context["form"].non_field_errors()
    assert "different class" in response.content.decode()


@pytest.mark.django_db
def test_duplicate_profession_tier_shows_message_instead_of_error(client, user):
    client.force_login(user)
    char = make_character(user)
    cp = learn(char, "Alchemy", "Midnight", 10)
    data = {"profession_tier": cp.profession_tier_id, "current_skill": 20}
    response = client.post(
        reverse("warcrafting:characterprofession_create", args=[char.pk]), data
    )
    assert response.status_code == 200
    assert "already has this profession tier" in response.content.decode()
    # Editing the existing one still works
    url = reverse("warcrafting:characterprofession_update", args=[cp.pk])
    assert client.post(url, data).status_code == 302


@pytest.mark.django_db
def test_detail_page_shows_new_fields(client, user):
    client.force_login(user)
    client.post(reverse("warcrafting:character_create"), CHARACTER_POST)
    char = Character.objects.get()
    learn(char, "Alchemy", "Midnight", 88, focus="Potions")
    ProfessionTier.objects.filter(pk=tier("Alchemy", "Midnight").pk).update(
        guide_url="https://example.com/guide"
    )
    html = client.get(
        reverse("warcrafting:character_detail", args=[char.pk])
    ).content.decode()
    for text in [
        "Balance",
        "300",
        "Main",
        "Area 52",
        "Alliance",
        "5000",
        "finish the campaign",
        "Potions",
        "https://example.com/guide",
    ]:
        assert text in html


# --- Admin -----------------------------------------------------------------


@pytest.fixture
def admin_client_with_data(client, admin_user):
    client.force_login(admin_user)
    char = make_character(admin_user, "Aaa", gold=10)
    learn(char, "Alchemy", "Midnight", 88)
    learn(char, "Alchemy", "Legion", 100)
    Asset.objects.create(character=char, name="Ashes", category="mount", quantity=1)
    return client


@pytest.mark.django_db
def test_admin_pages_open(admin_client_with_data):
    client = admin_client_with_data
    for model in [Character, CharacterProfession, Profession, ProfessionTier, Asset]:
        base = f"admin:warcrafting_{model._meta.model_name}"
        assert client.get(reverse(f"{base}_changelist")).status_code == 200
        assert client.get(reverse(f"{base}_add")).status_code == 200
    char = Character.objects.get()
    alchemy = Profession.objects.get(name="Alchemy")
    midnight = tier("Alchemy", "Midnight")
    char_url = reverse("admin:warcrafting_character_change", args=[char.pk])
    tier_url = reverse("admin:warcrafting_professiontier_change", args=[midnight.pk])
    prof_url = reverse("admin:warcrafting_profession_change", args=[alchemy.pk])

    assert tier_url in client.get(char_url).content.decode()
    assert char_url in client.get(tier_url).content.decode()
    page = client.get(prof_url).content.decode()
    assert char_url in page
    assert "Midnight 88/100, Legion 100/100" in page
    fishing = Profession.objects.get(name="Fishing")
    page = client.get(
        reverse("admin:warcrafting_profession_change", args=[fishing.pk])
    ).content.decode()
    assert "No characters have this profession yet." in page


@pytest.mark.django_db
def test_admin_filters_characters_by_profession(admin_client_with_data, admin_user):
    make_character(admin_user, "Bbb")
    alchemy = Profession.objects.get(name="Alchemy")
    response = admin_client_with_data.get(
        reverse("admin:warcrafting_character_changelist"),
        {"professions__profession__id__exact": alchemy.pk},
    )
    assert [c.name for c in response.context["cl"].result_list] == ["Aaa"]


@pytest.mark.django_db
def test_admin_edits_gold_on_the_list_page(admin_client_with_data):
    char = Character.objects.get()
    response = admin_client_with_data.post(
        reverse("admin:warcrafting_character_changelist"),
        {
            "form-TOTAL_FORMS": 1,
            "form-INITIAL_FORMS": 1,
            "form-0-id": char.pk,
            "form-0-roster_role": 1,
            "form-0-level": 90,
            "form-0-item_level": 300,
            "form-0-gold": 777,
            "_save": "Save",
        },
    )
    assert response.status_code == 302
    char.refresh_from_db()
    assert (char.gold, char.level, char.roster_role) == (777, 90, 1)


@pytest.mark.django_db
def test_admin_add_page_preselects_owner(admin_client_with_data, admin_user):
    response = admin_client_with_data.get(reverse("admin:warcrafting_character_add"))
    form = response.context["adminform"].form
    assert form.get_initial_for_field(form.fields["owner"], "owner") == admin_user.pk
