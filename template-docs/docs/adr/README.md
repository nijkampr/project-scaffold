# Architecture decision records

An ADR (architecture decision record) is a decision that is hard to reverse, written down with its reasons. Agents and people read the accepted ones before they build, so a decision is followed and not made again by accident.

## When to write one

- The decision is hard to reverse.
- It rejects a real alternative.
- It changes a boundary, a safety rule or a dependency.

A setting you can change next week is not an ADR.

## Lifecycle

1. Claude or a person proposes an ADR with status **Proposed**.
2. Only a human sets **Accepted** (or **Rejected**).
3. An accepted ADR is binding. If the work needs to break one, stop and ask.
4. The body is not rewritten afterwards. Later changes are dated sections at the end: `## Amendment (YYYY-MM-DD)` or `## Status update (YYYY-MM-DD)`.
5. A change of mind is a new ADR. The old one gets the status `Superseded by ADR-NNN`, keeps its text and gets one line saying why. The new one says `Supersedes ADR-NNN` in its Context.

## Add one

1. Copy `000-template.md` to the next number: `NNN-short-title.md`. The first ADR is 001.
2. Fill it in. Keep the status at Proposed.
3. Add a row to the index below. The status in the row must be the same as the status in the file.
4. Run `.claude/check-adrs.sh`. It checks names, headers and the index.

## Index

The check reads the first table below whose header row has the columns ADR, Title, Status and Date. Other tables are ignored.

<!-- A row looks like this: | [ADR-NNN](NNN-short-title.md) | <title> | Proposed | <YYYY-MM-DD> | -->

| ADR | Title | Status | Date |
|---|---|---|---|
