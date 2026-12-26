"""A kill in the middle of a step: the process ends before its at-th write to a database runs, so what was not
committed is lost and nothing more is written."""
import os
import sqlite3

WRITES = ("INSERT", "UPDATE", "DELETE", "REPLACE", "WITH", "COMMIT", "END", "RELEASE")


def arm(at, marker, before_death=lambda: None, spared=lambda: False, committed=lambda: None):
    """From here on, every connection this process opens counts its writes. The marker says the kill happened. No kill
    while spared() says so; committed() is told of each commit."""
    count, connect = [0], sqlite3.connect

    def seen(statement):
        if statement.lstrip().upper().startswith(WRITES):
            count[0] += 1
            if count[0] == at and not spared():
                before_death()
                with open(marker, "w"):
                    pass
                os._exit(77)
        if statement.lstrip().upper().startswith("COMMIT"):
            committed()

    def counted(*args, **kwargs):
        conn = connect(*args, **kwargs)
        conn.set_trace_callback(seen)
        return conn

    sqlite3.connect = counted
