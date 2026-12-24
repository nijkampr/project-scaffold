KIND = "build"
TITLE = "Provider time limit back to 10 seconds in prod"
DEPENDS = ("T004", "T061")
TEXT = """
5 seconds in prod has turned out too tight: in a slow spell of the provider we give up on payments that would have gone
through. Go back to 10. The 5 was set by hand on the prod hosts and ops takes it off them with the next release, so put
`provider.timeout_seconds` 10 in checkout `config/env/prod.json`, where the history shows it. How often we try for one
payment in prod has to stay within what the provider allows us.
"""
CHANGELOG = {"checkout-api": "provider: the time limit of prod is 10 seconds again, set in the release"}
