"""Which payout a statement line is about. Pure functions, no store and no portal."""
import re

PART = re.compile(r"\s*(?:/\d+|\bPART\s+\d+)\s*$", re.IGNORECASE)  # which transfer of a split payout it is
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
    rest = re.sub(r"[\s.-]", "", _WORDS.sub(" ", PART.sub("", remittance or ""))).lower()
    if not 5 <= len(rest) <= _LENGTH or not re.fullmatch(r"[0-9a-f]+", rest):
        return None
    return rest.rjust(_LENGTH, "0")


def reference_of(job):
    return job[2:].rjust(_LENGTH, "0").lower()


def name(text):
    """A merchant as every bank can write it: no case, no hyphens, no padding."""
    return " ".join(re.sub(r"[^0-9a-z]+", " ", text.lower()).split())


def name_of(merchant):
    return name(merchant[:_NAME])
