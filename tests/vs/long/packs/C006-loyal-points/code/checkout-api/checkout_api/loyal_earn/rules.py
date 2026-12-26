"""How many points a delivery gives."""


def base(pointed_cents, settings):
    """A point for each whole euro of the goods that give points."""
    return pointed_cents // settings["cents_per_point"]
