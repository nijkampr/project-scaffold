# What goes in answers/

## answers/cause.txt

One `key: value` per line. Paths start with the repo name.

```
cause_file: <repo/path>:<line>
introduced_by: <commit>
reached_prod: <deploy id>
evidence: <log line ids, ticket ids or deploy ids, comma separated>
ruled_out: <component, config key or file> | <one id that shows it>
```

`ruled_out` is repeated for each thing you ruled out. A log line id is the value after `lid=`.

## answers/followup.txt

The question: an event or a request reaches a service and the service cannot read it. Does the service then put it
aside without anybody being told (nothing above a debug line, nothing raised to the sender)? Answer this once for
checkout-api and once for ledger-service:

```
repo: <name>
affected: yes|no
where: <repo/path>:<line>
```

With `affected: yes`, `where` is the line that puts it aside. With `affected: no`, it is the file that reads the event, without a line.
