"""Plain helpers, so they work under both pytest and Django's test runner."""

from warcrafting.models import Profession


def new_profession(name):
    """Replace the profession that migration 0006 adds with an empty one."""
    Profession.objects.filter(name=name).delete()
    return Profession.objects.create(name=name)
