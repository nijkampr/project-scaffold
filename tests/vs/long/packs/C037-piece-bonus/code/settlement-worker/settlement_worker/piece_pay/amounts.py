"""What a shift earns. rules: the values of config/piece_pay.json."""


def points_of(picks, rules):
    """picks: rows with the pieces and the zone."""
    return sum(row["pieces"] * rules["weights"][row["zone"]] for row in picks)


def cents_of(points, errors, rules):
    """errors: the pieces that were reported at the door."""
    over = points - rules["norm"] - errors * rules["penalty"]
    return max(0, over) * rules["cents_per_point"]
