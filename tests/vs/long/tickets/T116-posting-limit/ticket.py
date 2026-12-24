KIND = "build"
TITLE = "Set the cash posting limit to something that fits reality"
DEPENDS = ("T032",)
TEXT = """
The limit for a cash line, 5000000 cents either way, is too loose to warn about anything. Set it so that the biggest
real marketplace booking passes and nothing more than 10 percent above that does. The limit holds for money in and
money out alike.
"""
CHANGELOG = {"ledger-service": "posting: the limit for a cash line follows the biggest real booking"}
