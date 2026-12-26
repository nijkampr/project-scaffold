"""The order of the stops of a round, as the desk gets it to start from."""


def ordered(stops):
    """stops: [(door, leg_minutes)]. Returns them in the order of the doors, which follows the streets."""
    return sorted(stops)
