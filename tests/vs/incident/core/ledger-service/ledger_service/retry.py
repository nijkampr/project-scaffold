"""How often the ledger tries to hand an event to the queue, and how long it waits in between."""
import time

ATTEMPTS = 3
PAUSE_SECONDS = 0.2


def attempts(count=ATTEMPTS, pause=0.0):
    for number in range(1, count + 1):
        yield number
        if number < count:
            time.sleep(pause)
