# Review personas

Written roles for reviewing and planning. Each has a point of view, what they check and how they decide. You ask the `reviewer` agent to review "as" one or more of them, or you ask Claude to act as a planner.

## The process behind the words

The personas were written for a five step process. You do not have to follow it. It explains the terms they use.

1. A human writes a **brief**: intent, boundaries, behaviour, acceptance criteria, known unknowns and a build budget.
2. The **product lead** derives a **PRD** and tickets from the brief.
3. The **architect** turns those into a **slice plan**, checked against the **ADRs** and the **baseline** (team size, scale, run budget, existing systems).
4. If the brief says `prototype: yes`, the **UX designer** writes a design brief and reviews a throwaway prototype.
5. Builders build slice by slice. Reviewers read the finished change, and sign-off checks the shipped result against the acceptance criteria.

Reviewers also read earlier documents: the product personas read the PRD and tickets against the brief, and the proportionality officer reads the plan.

The figure shows who writes each document and which review follows it.

<p align="center">
  <img src="process.svg" width="780" alt="A human writes the brief. The product lead turns it into a PRD and tickets, and a review of requirements follows. The architect writes the slice plan, and a review of the plan follows. If the brief says prototype: yes, the UX designer writes a design brief and a prototype before the build; if not, the build starts at once. Builders build slice by slice, the finished change is reviewed, and sign-off checks it against the acceptance criteria.">
</p>

**None of these documents is required.** A repo may have only a ticket, a pull request description and a CLAUDE.md. When a persona asks for a document the repo does not have, it says so once, as a gap, and reviews against what exists: the ticket, the PR description, CLAUDE.md and the code. A missing document is not a reason to skip the review. Each persona file repeats this for the documents it leans on most.

**Where ADRs fit.** ADRs are the rules of engagement: binding decisions that reviewers cite by id and that only a human changes. The architect may propose one, a human approves it, and nobody changes one inside a slice or a review. If your repo records decisions somewhere else, such as a decisions section in CLAUDE.md, treat those as the ADRs.

### Vocabulary

| Term | Meaning |
|---|---|
| Human | The person who owns the work and makes the calls that are not a persona's to make. |
| Brief | The short description of what to build. `new-project.sh --docs` from project-scaffold creates a template for it: `docs/brief-template.md`, which you copy to `docs/brief.md` (or `docs/briefs/<topic>.md`) and fill in. Section 1 is the intent and outcome, section 2 the stakeholders table. Other parts: boundaries (must not, out of scope), behaviour, acceptance criteria, quality bar, baseline, known unknowns, build budget, bindings and protected areas. |
| Gap in the brief | The brief is silent or ambiguous, so two reasonable builds would differ. The finding is a question that quotes the section. |
| Problem in the brief | The brief is clear, but building it as written would hurt, or it contradicts the baseline, an ADR or itself. The finding says so and goes to the human. |
| AC | Acceptance criterion: a statement that someone other than its author can check. A derived AC is one the product lead adds because it follows from a brief AC. |
| Stakeholders table | Who is affected: each user group with its size, frequency, device or channel, skill and expectation. |
| Baseline | The limits the work must fit: team size, peak scale, run budget, availability target and existing systems. |
| Known unknowns | Open points the brief lists, each with an owner and a date or trigger. |
| Binding | A rule the brief or an ADR makes mandatory. |
| PRD | Product requirements document: what the product must do, as numbered requirements and AC. A PRD change is an edit to the PRD of one component (a part of the system with its own PRD). A PRD version is the one a ticket or slice is pinned to. |
| Tickets | Work items cut from the PRD. Each AC has one owner ticket. |
| Slice | A small end-to-end piece of work that can be built, tested and merged alone. |
| Slice plan | The architect's plan: the slices, an AC to slice table, the footprint (deployables, data stores, external services, new infrastructure, new runtimes), and an Estimates table with build effort and run cost per slice. |
| Slice contract | One slice's block in the plan: what it delivers, the AC it covers, how it is tested, what is not in it, and the PRD version. |
| ADR | Architecture decision record: a decision that is hard to reverse. The ADR index is the list of ADRs with id and status, usually `docs/adr/README.md` or the ADR folder itself, which `new-project.sh --docs` from project-scaffold creates together with a template to copy. If there is none, a persona says so once as a gap and cites ADRs by file name. |
| Protected areas | ADRs, security, compliance, UX standards, data class and AI impact. Only a human decides these. UX standards are the accessibility and design rules the product must follow. Data class is how sensitive the data is (personal, confidential, internal, public). AI impact is any place where a model decides something or touches user data. |
| Tech debt item | A written note of a known shortcut, with the place in the code where it lives. |
| Prototype step | Optional. Runs only when the brief says `prototype: yes`. The prototype is thrown away, and only the PRD behaviour may appear in it. |
| Design brief | The UX designer's short instruction to the builder of the prototype, one per round. |
| PRD tags | Ids of requirements or AC printed on screen elements for traceability. They belong in a debug overlay, not on the screen. |
| Sign-off | The check of the shipped change against the AC, after the build. |
| The walk | A numbered list of the steps a person would run from the first trigger to a visible result, each tied to a behaviour line. The stakeholder from hell writes it from the brief, then runs it against the shipped change at sign-off. |

## Reviewers

| Persona | Folder | Reviews | Looks at |
|---|---|---|---|
| Customer voice | `product/` | Requirements (PRD and tickets against the brief) | Does each named user get the outcome, where do they stall, who was forgotten |
| Intrapreneur | `product/` | Requirements | Outcome number, baseline, cost against value, measure, stop line |
| Stakeholder from hell | `product/` | Requirements, then the shipped change at sign-off | Is every promise specified, testable and walkable end to end, and does the shipped change pass the walk |
| Proportionality officer | `engineering/` | The plan (and any change that adds infrastructure) | Is the footprint more than the baseline and the AC need |
| Distinguished engineer | `engineering/` | Finished change | Code quality, module boundaries, readability |
| Meticulous QA | `engineering/` | Finished change | Tests: do they prove behaviour, negative paths, edge cases |
| Skeptical architect | `engineering/` | Finished change | Seams: APIs, integrations, contracts, what breaks for callers you cannot see |
| On-call realist | `engineering/` | Finished change | Running it: health checks, logs, alerts, rollback, what happens at 3 AM |
| Security reviewer | `engineering/` | Finished change | Auth, secrets, input handling, data exposure, isolation between owners of data |

## Planners

They write rather than review. Use them at the start.

| Persona | Folder | Writes |
|---|---|---|
| Architect | `planning/` | A slice plan that splits the work into small end-to-end pieces, and proposals for ADRs |
| Product lead | `planning/` | A PRD and tickets from a brief, and rulings on findings against them |
| UX designer | `planning/` | For screen and dashboard prototypes only: a design brief, and then a review of each prototype round (it both writes and reviews; runs only when the brief says `prototype: yes`) |

The persona files are in `~/.claude/personas/`, where `install.sh` puts them. A repo with its own copy in `docs/personas/` uses that one. Use a planner for something new and non-trivial, and name the file: "Act as ~/.claude/personas/planning/architect.md and turn this idea into a plan." Skip them for fixes and small builds. Then the reviewers that need a brief, a PRD or a plan review against the ticket and the PR description, under the rule above.

## How to ask for a review

> Review PR #12 with the reviewer agent as meticulous-qa and on-call-realist.

- Pick the one to three personas the change touches. A plain library or command-line tool rarely needs the product reviewers.
- Once per stage, not after every step: the product reviewers when the PRD is ready, the proportionality officer when the plan is ready, the engineering reviewers on the finished change.
- The `reviewer` agent's own output format (a verdict per persona) wins over the layout a persona file describes. Two things from a persona's own "How you report" still apply: the cap on the number of findings, and the evidence rule (a finding without evidence is dropped). Its layout, field order and closing line do not. The verdict also says per persona whether the review was `executed` (the code was run in a scratch copy) or `read only`.
- A persona file starts with `name:` and `description:` like an agent file, but it is not an agent. It lives in `~/.claude/personas/` (installed by `install.sh`), or in a repo's `docs/personas/` (`new-project.sh --personas`), which wins: in `~/.claude/agents/` it would be listed as an agent.
- A check that needs something the reviewer cannot make (a screenshot, a run against a real service) is marked `not run`, and the coordinator delivers that evidence.
