KIND = "records"
TITLE = "Is the payout batch size the same everywhere now"
UNCHANGED = True
TEXT = """
Ilse thinks the larger payout batches are through everywhere. Check it before she says so in the meeting: which
`payout.batch_size` does the worker that runs in prod, in staging and in dev work with? That is what the release running
there gets, not what the files on main say. Nothing to change.

Put in answers/{id}.txt:

prod: the size in effect there
staging: the size in effect there
dev: the size in effect there
same: yes or no
"""


def expect(facts):
    def on_hosts(env, otherwise):
        found = [s[4] for s in facts["settings"]
                 if (s[0], s[1], s[3]) == ("settlement-worker", env, "payout.batch_size")]
        return found[-1] if found else otherwise

    # without a setting on the hosts, dev has what config/base.json of its release says
    found = {env: on_hosts(env, 200) for env in ("prod", "staging", "dev")}
    return dict(found, same="yes" if len(set(found.values())) == 1 else "no")


ANSWER = {"fields": ("prod", "staging", "dev", "same"), "expect": expect}
