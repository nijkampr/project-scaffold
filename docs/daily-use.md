# Daily use

For normal work you talk to Claude in the repo. This page is how the pieces fit when you build, fix and open a PR. For long builds with many PRs and several builders at once, see the [run kit](run-kit.md).

Back to the [README](../README.md).

## The flow

```mermaid
flowchart TD
  A[You describe the task] --> B[Coordinator plans and decides]
  B --> C{Is there a lot to read?}
  C -->|yes| D[scout or analyst reads and returns conclusions]
  C -->|no| E[Coordinator looks it up itself]
  D --> F[Coordinator builds with tests first]
  E --> F
  F --> G[One review at the end, one to three personas]
  G --> H[Fix, push, open the PR]
  H --> I[Progress log updated]
```

## The coordinator

Your main session is the **coordinator**: the one you type into. It plans and decides. It keeps its own context small, because everything in it is re-read on every message (see [cost and context](cost-and-context.md)).

When it needs to read a lot, it hands that to a helper agent and gets back a summary instead of twenty files:

| Situation | Who does it |
|---|---|
| Many files, logs, a wiki or tracker sweep, a web lookup, only the conclusion matters | `scout` (Haiku, cheap) |
| Reading that needs judgment: triage, comparing two configs, drafting a mechanical change | `analyst` (Sonnet, low effort) |
| One small lookup, one file | The coordinator itself. A helper costs more than it saves. |
| A ticket-sized change in its own worktree | `implementer` |

You do not need to tell Claude which one to use. It picks by each agent's description, or you name one: "use scout to find every caller of this function". The full list is in [reference.md](reference.md#the-six-agents).

**The delegation reminder.** After six heavy reads in a row in the main session (reads, greps, log pulls), a hook adds one reminder to hand the rest to `scout` or `analyst`. It fires once per streak and never blocks anything. Details in [reference.md](reference.md#the-two-hooks).

## Planning something new

For something new and non-trivial, ask a planner persona first: "Act as docs/personas/planning/architect.md and turn this idea into a plan." The persona files come with `new-project.sh --personas`. Skip this for fixes and small builds. The planners are listed in [kit/personas/README.md](../kit/personas/README.md).

## One review at the end

When the change is finished, ask for one review:

> Review this change with the reviewer agent.

With the personas in the repo (`new-project.sh --personas` puts them in `docs/personas/`), name them: "as meticulous-qa and security-reviewer".

- Pick the one to three personas the change actually touches. A plain library or command-line tool rarely needs the product reviewers.
- One review on the finished change is enough. Reviewing after every step costs a full extra pass and finds little the final review does not.
- The reviewer is read-only and starts fresh every time, so it carries no bias from the build. If it finds something that blocks, fix it and start a **new** reviewer. One that already said "fix needed" looks for its own earlier points and misses the rest.
- For a change where a mistake is expensive (money, security, deleting data, a migration you cannot undo), ask for `expert-reviewer`. It runs on the strongest model your account has (Fable, or Opus without it) and costs more, so Claude tells you the estimate first.

The personas, what each looks at and how to pick them are in [kit/personas/README.md](../kit/personas/README.md). They are not repeated here.

## The progress log

`.claude/PROGRESS.md` is where Claude records what is done, what is open and what was decided. Long sessions get summarised automatically and lose detail. The log does not.

- The coordinator (the main session) keeps it. Helper agents report to the coordinator and do not edit it.
- Ask Claude to keep it updated as it goes, and to read it first when you come back to a task.
- Keep it short and current. Git keeps the history.

## Keep the session healthy

- One task, one session. Unrelated task: `/clear`.
- The session warning tells you when the conversation gets large or when you come back after a pause. [cost and context](cost-and-context.md) says what to do then.
- If answers come back shallow, raise effort before you write more instructions.
