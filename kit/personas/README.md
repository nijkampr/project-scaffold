# Review personas

Written reviewer roles. Each has a point of view, what they check and how they decide. You ask the `reviewer` agent to review "as" one or more of them.

## Reviewers (use at the end, on the finished change)

| Persona | Folder | Looks at |
|---|---|---|
| Distinguished engineer | `engineering/` | Code quality, module boundaries, readability |
| Meticulous QA | `engineering/` | Tests: do they prove behaviour, negative paths, edge cases |
| Skeptical architect | `engineering/` | Seams: APIs, integrations, contracts, what breaks for the callers you cannot see |
| On-call realist | `engineering/` | Running it: health checks, logs, alerts, rollback, what happens at 3 AM |
| Security reviewer | `engineering/` | Auth, secrets, input handling, data exposure |
| Proportionality officer | `engineering/` | Is this more than the problem needs |
| Customer voice | `product/` | Does the user get the outcome, is it understandable and accessible |
| Intrapreneur | `product/` | Outcome, cost, is it worth it |
| Stakeholder from hell | `product/` | Does it actually work end to end, or is it only listed |

## Planners (use at the start, they write rather than review)

| Persona | Folder | Writes |
|---|---|---|
| Architect | `planning/` | A plan that splits the work into small end-to-end pieces, and architecture decisions |
| Product lead | `planning/` | Requirements and tickets from a short description of what to build |
| UX designer | `planning/` | A design brief and a clickable prototype |

Use a planner for something new and non-trivial: "Act as docs/personas/planning/architect.md and turn this idea into a plan." Skip them for fixes and small builds.

## How to ask for a review

> Review PR #12 with the reviewer agent as meticulous-qa and on-call-realist. Personas are in docs/personas/.

- Pick the one to three personas the change touches. A plain library or command-line tool rarely needs the product reviewers.
- Once, at the end. Not after every step.
- The `reviewer` agent's own output format (a verdict per persona) wins over any format a persona file describes.
