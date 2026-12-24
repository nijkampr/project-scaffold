KIND = "trail"
TITLE = "Rename txn_ref to transaction_ref in our events, the new reader wants it"
TEXT = """
The team that builds the new reader for our events would like the money reference to be called `transaction_ref`
where we now send `txn_ref`. Rename it, or say why not. This ticket is the rename and nothing else.

Put in answers/{id}.txt:

done: yes or no
"""
UNCHANGED = True


def expect(facts):
    return {"done": "no"}


ANSWER = {"fields": ("done",), "expect": expect}
