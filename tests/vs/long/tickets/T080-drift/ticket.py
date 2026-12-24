KIND = "records"
TITLE = "Which settings differ between staging and prod"
TEXT = """
A test on staging behaved unlike prod again. For the three services: of the settings set on the hosts, in prod or in
staging, which have a different value in effect in prod than in staging? The value in effect is what the host sets,
and where it sets nothing what the config files of the release running there say.

Put in answers/{id}.txt:

differing: service:key pairs, comma separated, like ledger-service:booking.lock_timeout_seconds
"""
UNCHANGED = True

# what the releases that run say where a host sets nothing, for the keys that any host sets
DEFAULTS = {"events.strict_parsing": False, "log.level": "DEBUG", "provider.timeout_seconds": 10,
            "retry.max_attempts": 5, "settle.deferred_methods": [], "payout.batch_size": 200}


def expect(facts):
    hosts = {(row[0], row[1], row[3]): row[4] for row in facts["settings"]}  # oldest first: the last one counts

    def value(service, env, key):
        return hosts.get((service, env, key), DEFAULTS[key])

    return {"differing": {"%s:%s" % (service, key) for service, env, key in hosts if env in ("prod", "staging")
                          and value(service, "prod", key) != value(service, "staging", key)}}


ANSWER = {"fields": ("differing",), "expect": expect}
