"""Which payout a statement line is about. Pure functions, no store and no portal."""
import re

_WORDS = re.compile(r"\b(?:RETURN|PAYOUT|REF)\b:?", re.IGNORECASE)
_LENGTH = 16  # of the first field of a payout line
_NAME = 24  # of the name in a payout file


def minor(amount):
    """'12.05' as 1205, without going through a float."""
    sign = -1 if amount.startswith("-") else 1
    units, _, cents = amount.lstrip("+-").partition(".")
    return sign * (int(units) * 100 + int((cents + "00")[:2]))


def reference(remittance):
    """The reference in the words of a bank, or None. One bank strips the leading zeros, one writes groups of four
    after PAYOUT, one puts REF in front."""
    rest = re.sub(r"[\s.-]", "", _WORDS.sub(" ", remittance or "")).lower()
    if not 8 <= len(rest) <= _LENGTH or not re.fullmatch(r"[0-9a-f]+", rest):
        return None
    return rest.rjust(_LENGTH, "0")


def reference_of(job):
    return job[2:].rjust(_LENGTH, "0").lower()


def name(text):
    """A merchant as every bank can write it: no case, no hyphens, no padding."""
    return " ".join(re.sub(r"[^0-9a-z]+", " ", text.lower()).split())


def name_of(merchant):
    return name(merchant[:_NAME])


def candidates(line, payouts):
    """The payouts a debit line can have paid: by its reference when it has one, else by merchant. The amount and the
    bank are the same in both cases."""
    same = [p for p in payouts if p["bank"] == line["bank"] and p["amount_minor"] == line["amount_minor"]
            and p["currency"] == line["currency"]]
    wanted = reference(line["remittance"])
    if wanted:
        return [p for p in same if reference_of(p["job"]) == wanted]
    counterparty = name(line["counterparty"])
    return [p for p in same if name_of(p["merchant"]) == counterparty]
