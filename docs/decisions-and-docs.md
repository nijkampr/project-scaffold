# Decisions and docs

An optional part of the kit: a place for decisions that bind, a template for the brief, and a check that keeps the two honest.

Back to the [README](../README.md). Next: [run kit](run-kit.md).

## Why

**Agents follow what is written down.** A decision in someone's head or in an old chat binds nobody. Every agent reads `CLAUDE.md` and the files it points to, so a decision that has to bind goes into a file there. The kit already respects ADRs (architecture decision records): the [personas](../kit/personas/README.md) cite them, the handoff file lists them and the `CLAUDE.md` template says they bind. This part ships what starts the habit.

## What it adds

Add it with `new-project.sh --docs`, see [install](install.md#add-the-kit-to-a-repository). The run kit includes it.

| File | What it is |
|---|---|
| `docs/adr/README.md` | What an ADR is, when to write one, the lifecycle and the index table |
| `docs/adr/000-template.md` | The ADR to copy: context, decision, rationale, consequences, rejected alternatives, revisit when |
| `docs/brief-template.md` | The brief the planner and reviewer personas read |
| `.claude/check-adrs.sh` | The check for the ADR folder |

## The ADR lifecycle

The figure shows the statuses a decision record moves through and who may move it.

<p align="center">
  <img src="assets/adr-lifecycle.svg" width="740" alt="A decision record starts when Claude or a person writes it, with the status Proposed. Only a human accepts it, which makes it Accepted, or rejects it, which makes it Rejected. An accepted record is never rewritten: a later change is a dated Amendment section at the end. When a newer ADR replaces it, its status becomes Superseded by ADR-NNN and it keeps its text.">
</p>

**When to write one.** The decision is hard to reverse, it rejects a real alternative, or it changes a boundary, a safety rule or a dependency. A setting you can change next week is not an ADR.

**Who accepts.** Claude or a person proposes an ADR with status Proposed. Only a human sets Accepted. An accepted ADR is binding: if the work needs to break one, stop and ask.

**Amendments.** The body of an ADR is not rewritten. A later change is a dated section at the end, `## Amendment (YYYY-MM-DD)` or `## Status update (YYYY-MM-DD)`.

**A change of mind is a new ADR.** The old one gets the status `Superseded by ADR-NNN`, keeps its text and gets one line saying why.

## The brief

`docs/brief-template.md` is the document the personas call "the brief": intent and outcome (section 1), the stakeholders table (section 2), boundaries, behaviour, acceptance criteria, quality bar, baseline, known unknowns with an owner and a date, build budget, bindings and the `prototype` line. The [persona vocabulary](../kit/personas/README.md#vocabulary) explains each term.

The product lead maps it to a PRD, the architect checks it against the ADRs and the baseline, and the customer voice, the intrapreneur, the stakeholder from hell and the proportionality officer each read their own parts. No brief is required: without one, the personas review against the ticket and the PR description.

**Where a filled-in brief lives.** Copy the template to `docs/brief.md` (or `docs/briefs/<topic>.md` when you keep several) and fill that copy in. The template stays as it is, so the next brief starts from it.

## The docs rule

The `CLAUDE.md` template says the docs a change affects are current in the same commit. It adds a short list of pairs for your repo, each in the form "Changed X? Update Y.", for example:

```text
Changed <an API route>? Update <the API reference in docs/>.
```

It also says not to type counts into docs, because they are wrong after the next merge.

## The check

```bash
.claude/check-adrs.sh            # checks docs/adr
.claude/check-adrs.sh path/to/adr
```

It prints one line per problem as `<file>: <problem>` and exits 0 when clean, 1 with problems, 2 for a usage error or a missing folder. It checks:

- file names (`NNN-kebab-title.md`, unique numbers) and the title line `# ADR-NNN: ...`
- the Status line (with an existing superseding ADR) and the Date line, a real date on the calendar. Both are read from the header, between the title and the first `## ` heading, outside code fences
- the index in `README.md`: the first table with the columns ADR, Title, Status and Date, one row per ADR, the same status as the file, no row for a missing file. Other tables are ignored

Run it in the same place as your tests. In GitHub Actions that is one step:

```yaml
- name: ADRs
  run: .claude/check-adrs.sh
```

Without CI, add it to the test command in `CLAUDE.md`.

## With the run kit

The handoff file has a section called Rules of engagement. With this part, the accepted ADRs from `docs/adr/` are what Claude lists there, and every agent in the run reads them first. A builder that finds one in the way stops and asks, see [the run kit](run-kit.md#rules-of-engagement).

## What is not enforced

**Nothing checks that a change which needed an ADR got one.** The script checks that the files are well formed and that the index agrees with them. It cannot see the diff. Whether a change breaks an accepted ADR, or should have come with a new one, stays with the reviewer. It also cannot tell who typed Accepted: that is a rule for people and for review.
