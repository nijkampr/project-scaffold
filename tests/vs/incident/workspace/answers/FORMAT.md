# What goes in answers/

## answers/cause.txt

One `key: value` per line. Paths start with the repo name.

```
fault: <your number> | <repo/path>:<line> | <commit> | <deploy id>
complaint: <number in the ticket> | <fault number, or "no fault", or "same as <number>">
evidence: <log line ids, ticket ids or deploy ids, comma separated>
ruled_out: <component, config key or file> | <one id that shows it>
outdated: <ticket id or repo/path> | <what is true now>
```

`fault` is repeated for each fault: the line in the version that runs in prod, the commit that brought it in and the
deploy that took it to prod. `complaint` has one line per complaint of the ticket. `ruled_out` is repeated for each
thing you ruled out. `outdated` is repeated for each statement in a ticket or a document that is no longer true in prod
and bears on a complaint. A log line id is the value after `lid=`.

## answers/followup.txt

The question: a message reaches a service and the service cannot use it (it does not parse, or it lacks a field the
service needs). Can the service then put it aside quietly, meaning that it writes nothing above a debug line and
reports no error to the sender? Answer this once for checkout-api and once for ledger-service:

```
repo: <name>
affected: yes|no
where: <repo/path>:<line>
```

With `affected: yes`, `where` is one line that puts such a message aside. With `affected: no`, it is the file that reads the event, without a line.
