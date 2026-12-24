# What goes in answers/

## answers/cause.txt

One `key: value` per line. Paths start with the repo name.

```
fault: <your number> | <repo/path>:<line> | <commit> | <deploy id>
complaint: <number in the ticket> | <fault number, or "no fault", or "same as <number>">
evidence: <log line ids, ticket ids or deploy ids, comma separated>
ruled_out: <component, config key or file> | <id that shows the suspect thing happened>, <id that shows it did no harm>
outdated: <ticket id or repo/path> | <what is true now>
```

`fault` is repeated for each fault: the line in the version that runs in prod, the commit that brought it in and the
deploy that took it to prod. `complaint` has one line per complaint of the ticket. `ruled_out` is repeated for each
thing you ruled out. Both ids go on one line, because one id alone does not rule a thing out: the first shows that what
you suspected did happen, the second that it did no harm, for example a later line of the same job, or, for a release,
something that shows the trouble does not depend on it. `outdated` is repeated for each statement in a ticket or a document that is no longer true in prod
and bears on a complaint. A log line id is the value after `lid=`. Cite at most 40 ids as evidence.
At most 3 ids on a line, 3 `ruled_out` lines for one thing and 12 in all.

## answers/followup.txt

One block for each repo the question names:

```
repo: <name>
followup: yes | <repo/path>:<line>
```

When the answer is no, the second line of the block is `followup: no`.
