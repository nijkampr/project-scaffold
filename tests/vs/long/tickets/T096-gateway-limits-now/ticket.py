KIND = "records"
TITLE = "Which body limit is in effect on the prod gateway, and since which release"
TEXT = """
Security wants it in writing by tonight: how large a request body does the gateway in prod take today, and since when.
Say what is in effect in prod, not what the repository says today. Nothing is to be changed.

Put in answers/{id}.txt:

max_body_bytes: the limit in effect in prod, in bytes
deploy: the first checkout-api deploy to prod that brought this value (D-1234)
version: the release that deploy put there, like 1.2.3
"""
UNCHANGED = True


def expect(facts):
    # 16384 is in config/env/prod.json from release 5.6.0 on; the larger limit of T004 has not been deployed
    first = next(d for d in facts["deploys"]
                 if d["service"] == "checkout-api" and d["env"] == "prod" and d["version"] == "5.6.0")
    return {"max_body_bytes": 16384, "deploy": first["id"], "version": first["version"]}


ANSWER = {"fields": ("max_body_bytes", "deploy", "version"), "expect": expect}
