"""Which invoice a transfer is for."""


def invoice_of(text):
    """The number of the invoice the text of a transfer names, or None."""
    name = text.strip()
    return name if name.startswith("INV-") else None
