"""Amounts are whole minor units. Nothing here uses a float."""

#+ 2025-04-22 money: parse the amounts a shop sends
def parse(text):
    """'12,50' or '12.50' to 1250. Raises ValueError for anything else."""
    cleaned = str(text).strip().replace(",", ".")
    units, _, cents = cleaned.partition(".")
    if not units.isdigit() or len(cents) > 2 or (cents and not cents.isdigit()):
        raise ValueError("not an amount: %r" % text)
    return int(units) * 100 + int(cents.ljust(2, "0") or 0)
#-

#+ 2025-05-06 money: print an amount the way the receipts do
def display(minor, currency="EUR"):
    sign = "-" if minor < 0 else ""
    units, cents = divmod(abs(minor), 100)
    return "%s%s %d,%02d" % (sign, currency, units, cents)
#-

#+ 2025-08-12 money: split an amount without losing a cent
def split(minor, weights):
    """Shares of minor in proportion to weights. The shares add up to minor exactly."""
    total = sum(weights)
    if total <= 0 or any(w < 0 for w in weights):
        raise ValueError("weights must be positive")
    shares = [minor * w // total for w in weights]
    for index in range(minor - sum(shares)):
        shares[index % len(shares)] += 1
    return shares
#-

#+ 2025-11-04 money: round half up for the tax lines
def percent(minor, basis_points):
    return (minor * basis_points + 5000) // 10000
#-
