KIND = "build"
TITLE = "List the orders that wait too long"
TEXT = """
Support wants to see the open orders without reading through everything the sweeper writes. Add
`checkout waiting --older-than SECONDS --now EPOCH`: the orders in status new or pending that were created more than
SECONDS before EPOCH, the longest waiting first, one `order_id status amount_minor` line each. An order that is
exactly SECONDS old is not late yet.
"""
CHANGELOG = {"checkout-api": "cli: `checkout waiting` lists the orders that wait too long"}
