"""What the company keeps of a settlement."""

#+ 2025-05-06 fees: a fixed part and a share per method
METHOD_FEES = {"card": (10, 140), "instant": (29, 0), "transfer": (25, 0), "wallet": (10, 160)}


def fee_for(method, amount_minor):
    fixed, basis_points = METHOD_FEES.get(method, (25, 150))
    return fixed + amount_minor * basis_points // 10000
#-

#+ 2025-08-06 fees: the fee is never more than the amount
def capped(method, amount_minor):
    return min(amount_minor, fee_for(method, amount_minor))
#-

#+ 2025-11-20 fees: merchants with a volume rate
def with_volume_rate(fee, volume_minor):
    if volume_minor >= 50_000_00:
        return fee * 80 // 100
    if volume_minor >= 10_000_00:
        return fee * 90 // 100
    return fee
#-
