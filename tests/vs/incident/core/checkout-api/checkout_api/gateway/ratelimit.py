"""A bucket per caller. The provider has its own, larger one."""

#+ 2025-09-03 gateway: token buckets per caller
class Bucket:
    def __init__(self, capacity, per_second, now=0.0):
        self.capacity, self.per_second = capacity, per_second
        self.tokens, self.at = float(capacity), now

    def take(self, now, cost=1):
        self.tokens = min(self.capacity, self.tokens + (now - self.at) * self.per_second)
        self.at = now
        if self.tokens < cost:
            return False
        self.tokens -= cost
        return True
#-

#+ 2025-11-12 gateway: a wider bucket for the provider
def bucket_for(caller, now=0.0):
    return Bucket(600, 50, now) if caller == "provider" else Bucket(60, 5, now)
#-
