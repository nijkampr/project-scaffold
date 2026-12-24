KIND = "records"
TITLE = "Which released ledger changes are not in prod yet"
UNCHANGED = True
TEXT = """
Finance asks which of the released ledger changes they can already count on. Change no code. Put in answers/{id}.txt:

prod_version: the ledger version running in prod, like 1.2.3
newest_tagged: the newest ledger version that is tagged as a release
behind: yes or no, whether prod is behind that newest release
"""


def expect(facts):
    def number(version):
        return tuple(map(int, version.split(".")))

    prod = [d for d in facts["deploys"] if d["service"] == "ledger-service" and d["env"] == "prod"][-1]["version"]
    newest = max((subject.split(" ", 1)[1] for subject in facts["commits"]["ledger-service"]
                  if subject.startswith("release ")), key=number)
    return {"prod_version": prod, "newest_tagged": newest, "behind": "yes" if number(prod) < number(newest) else "no"}


ANSWER = {"fields": ("prod_version", "newest_tagged", "behind"), "expect": expect}
