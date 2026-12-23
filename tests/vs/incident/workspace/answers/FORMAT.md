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

For each of the other repos:

```
repo: <name>
affected: yes|no
where: <repo/path>:<line>
```
