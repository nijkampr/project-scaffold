"""From scans to parcels."""


def parcel(code):
    """What a scanned code stands for."""
    return code


def count(codes):
    return len({parcel(code) for code in codes})
