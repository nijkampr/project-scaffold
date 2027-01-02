# Glossary

The terms the docs lean on, in alphabetical order. Models: Haiku, Sonnet, Opus and Fable are sizes, from cheapest to strongest.

Back to the [README](../README.md). Next: [why it is built this way](why.md).

### ADR

Architecture decision record: a written decision about how the system is built, kept in `docs/adr/` (`new-project.sh --docs`). Its status is Proposed, Accepted, Rejected or Superseded by ADR-NNN. An accepted ADR is binding and only a human changes it. See [decisions and docs](decisions-and-docs.md).

### Agent

A separate Claude worker your main session starts for one task, also called a helper agent. Claude Code's own name for it is `subagent`. It has its own context and returns a result. The kit ships six, see [reference](reference.md#the-six-agents).

### Approval label

A GitHub label such as `approved` that `gate.sh` requires when `CI_APPROVAL_LABEL` is set. The owner sets it, or the coordinator after the review passed on the current head or when [no reviewer is due](run-kit.md#which-pull-requests-get-a-review) for it. Builders and reviewers never add or remove it. With `CI_APPROVAL_ACTORS` the gate also checks which login added it. See [run kit](run-kit.md#the-ci-scripts).

### Attribution

The sign-off lines (a trailer in a commit, a line in a PR) that Claude Code adds by default. The kit's settings turn them off.

### Brief

The short description of what to build. You write it, and the planner personas work from it. The template is `docs/brief-template.md` (`new-project.sh --docs`).

### Builder

The `implementer` agent, or whoever builds one ticket in the run kit: it works in its own worktree, tests first, and stops at "pushed, PR open, local checks green". It reports to the coordinator and never merges.

### Cache

A stored copy of the conversation that makes re-reading cheap. It expires after a period without messages: for the main conversation 1 hour on a subscription within plan usage and 5 minutes on an API key or a cloud provider, for helper agents 5 minutes. See [cost and context](cost-and-context.md#cache-lifetime).

### ccusage

A third-party command line tool (not from Anthropic) that reads your Claude Code usage logs and adds up what the sessions cost. The kit's status line uses it for the dollar figures of today and the month (Claude Code only, even if it also finds other coding tools), and shows nothing of that without it. Install it with `npm i -g ccusage`. When the status line runs it, ccusage fetches the public price list over the network and sends no usage data, see [the status line](reference.md#the-status-line).

### CI

Continuous integration: the checks GitHub runs on every push to a pull request, such as the tests. The kit only reads their result, through `gh`.

### Claude apps gateway

A service your organisation runs between Claude Code and the model, which can carry a spend limit per user. The status line shows a spend limit only behind one. If nobody told you that you use one, you do not.

### Compaction

Also called summarising. Claude Code replaces the older part of a long conversation by a summary to make room. Detail is lost, the progress log keeps it. See [cost and context](cost-and-context.md#when-long-sessions-get-summarised).

### Context

Everything Claude currently has in view: the conversation, files it read, tool output. Measured in tokens (roughly three quarters of a word each).

### Coordinator

Your main Claude Code session, the one you type into. It plans, decides, keeps the progress log and, in the run kit, waits for CI and merges if you allow it.

### Detached worktree

A [worktree](#worktree) that is checked out at a commit and not on a branch, so nobody can commit on it by accident. The run kit keeps one of the default branch to run the gate from, see [the gate worktree](run-kit.md#the-gate-worktree).

### Effort

How much Claude thinks before answering. Higher is slower and more expensive.

### Fable

The strongest of the model sizes the kit names, above Opus. Not every account has it. `expert-reviewer` asks for it and falls back to Opus, see [reference](reference.md#when-the-strongest-model-is-not-on-your-account).

### Front matter

The few lines between two `---` lines at the top of an agent or skill file: its name, description, model and tools. Claude Code reads them. The text below them is the instruction.

### Gate

The check before the merge: `gate.sh` looks once and says whether CI is green on the head SHA you pass: the one the reviewer saw, or with no reviewer the head the check ran on (every check, or only the one you name in `CI_CHECK`). It never merges. See [run kit](run-kit.md#the-ci-scripts).

### Golden case

A task with a known good outcome and a script that checks it, run through a real `claude -p`. See [golden cases](golden.md).

### Haiku

The cheapest model size. `scout` runs on it, and the kit's settings use it for helper spawns that name no model.

### Handoff

Two things. The handoff file (`.claude/handoff-<topic>.md`) is the briefing for one long run: goal, rules of engagement, done criteria, budget, roles, tickets, written by Claude from the template. The `handoff` skill is the habit of leaving a repo resumable before you clear or quit: the progress log current, a note ending in "Next", nothing uncommitted left unmentioned.

### Head SHA

The id of the newest commit on a pull request's branch. A review belongs to one head: after a new push the head is another one, and `gate.sh <pr> <sha>` fails when the pull request has moved on since the review.

### Hook

A small script Claude Code runs at a set moment, for example before every tool call. The kit has three: two warn and one, the agent guard, can refuse a call. See [reference](reference.md#the-two-hooks).

### Lens

One persona applied in a review. The reviewer reviews a change through one to three lenses and gives a verdict per lens.

### MCP

Model Context Protocol: how Claude Code connects to outside tools (GitHub, issue trackers, databases).

### Mutation run

A test of the tests: change the code on purpose (break a rule, flip a condition) in a scratch copy and run the tests. If they still pass, they do not test that rule. Reviewers in the run kit do this for the guards a change adds.

### Opus

The strongest model size most accounts have, and the one the kit sets as your default. More capable and more expensive than Sonnet.

### Output style

A Markdown file in `~/.claude/output-styles/` that sets how Claude words its answers for a whole session. The kit ships `Direct`, switched off until you pick it. See [reference](reference.md#the-output-style).

### Persona

A written reviewer or planner role with its own checklist, in `~/.claude/personas/`, or in `docs/personas/` for a repo with its own copy. See [the personas](../kit/personas/README.md).

### Pickup

The `pickup` skill: start a session by reading the progress log and checking it against git and open pull requests.

### PR

Pull request.

### PRD

Product requirements document.

### Progress log

`PROGRESS.md` at the repo root (`.claude/PROGRESS.md` in repos set up by an older kit), the written record of a piece of work that survives summarising: decisions, what is blocked on you and dated notes that each end in "Next". It holds only what git, the code and the tracker do not. The coordinator keeps it.

### Reviewer

The `reviewer` agent (or `expert-reviewer`): a fresh agent that reads the finished change as one to three personas and returns a verdict per persona. A new one starts for every round.

### Rules of engagement

The list in a handoff of the documents every agent in the run must read and obey: `CLAUDE.md`, ADRs and other binding docs.

### Skill

A folder with a `SKILL.md` that Claude loads when your request matches its description, or when you type its name. See [reference](reference.md#the-two-skills).

### Slice

A small end-to-end piece of the work, as the architect persona cuts it.

### Sonnet

The middle model size. `analyst`, `implementer` and `reviewer` run on it.

### Status line

The two lines under the prompt: model, folder, branch and pull request on the first, context size and usage on the second. See [reference](reference.md#the-status-line).

### Streak

The heavy reads (reads, greps, log pulls) in the main session since your last prompt or the last helper agent. The delegation reminder counts it and fires once per streak.

### Summary check

One CI job that needs all the others and passes only when they do, such as `ci-ok`. Set `CI_CHECK` to its name and the gate looks at that one check. Without it, a job that was skipped or deleted from the workflow does not count against the pull request.

### Worktree

A second checkout of the same git repo in another folder (`git worktree add`), so parallel builders do not overwrite each other.
