"""Which invoices a transfer is for."""


def invoices_of(text):
    """The numbers of the invoices the text of a transfer names, in the order they are named."""
    words = text.replace(",", " ").split()
    return list(dict.fromkeys(word for word in words if word.startswith("INV-")))
