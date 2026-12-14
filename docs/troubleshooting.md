# Troubleshooting and glossary

Back to the [README](../README.md).

## Troubleshooting

| Problem | Fix |
|---|---|
| The kit agents are not there | Run `bash ~/project-scaffold/install.sh --check`: it lists each kit file as `same`, `missing` or `differs`. A file with the same name that you had before was kept (see [install](install.md#what-installsh-does)). `install.sh` adds the missing ones, `install.sh --update` replaces the ones that differ and saves your copy first ([updating](install.md#updating)). Start a new session if the list looks old. |
| `/handoff` or `/pickup` is not found | The skills are installed to `~/.claude/skills/`. Run `bash ~/project-scaffold/install.sh --check`, then start a new session: a new skill folder is not picked up by an open one. |
| An agent reports "No such tool available: ..." | The tool is missing from the `tools:` line of that agent's file in `~/.claude/agents/`. Add it there. The kit's agents list `Monitor` and `TaskStop` for this reason, see [reference.md](reference.md#tool-limits-and-why). |
| An agent still behaves like its old version | Edits to an agent file are picked up by an open session within seconds. If it still does, start a new session. If you never edited it, your copy may be older than the kit: `install.sh --check` shows `differs`, and `install.sh --update` brings it up to date ([updating](install.md#updating)). |
| No warnings, no status line | You had a `settings.json` and have not merged `settings.scaffold.json` yet, see [install](install.md#settings-the-merge-flow). Hooks and settings also load only in a new session. |
| The size or idle warning never shows | The hook reads the session transcript, a file layout Anthropic does not document. If an update changed it, the hook fails silent. See [reference.md](reference.md#session-bloat-warnsh). It also needs jq. Check `SCAFFOLD_CONTEXT_WARN` too: `off` silences it, and `model` shows nothing to you. The size warning comes once per 50k tokens of growth, so a second prompt at the same size is quiet on purpose. |
| The reminder to delegate never shows | It fires once, after six heavy reads in a row in the main session, and it needs jq. Lower `CC_DELEGATE_AT` to see it sooner. Reads with `tail`, `head`, `sed -n` or `grep` on one file do not count. MCP tools count when the tool name contains `search` or `query`; add others with `CC_HEAVY_MCP`. |
| Status line shows no usage | It appears after Claude's first answer. Limits are only there on Pro, Max or a Claude apps gateway with a spend limit. With `CC_STATUS_USAGE=limits` an Enterprise account shows nothing here, see [reference](reference.md#the-status-line). |
| Status line shows no spend limit or no cache fields | Both need a recent Claude Code: the cache fields and the spend percentage need v2.1.251, the dollar amounts v2.1.284. |
| The cost fields stay empty and ccusage works by hand | A failed refresh is not tried again for 60 seconds. Delete `~/.claude/.cache/.refresh-failed` to try at once, and run `ccusage daily --json` to see the error. |
| Status line shows only the session's dollars | Install ccusage (`npm i -g ccusage`) for today. The month shows when you also set `CC_MONTH_BUDGET`. |
| `expert-reviewer` stops with "ABORTED: running on ..." | Your account does not have Fable, and the replacement Claude Code picked was not Opus (Haiku or Sonnet, say). Claude starts it again on Opus. To skip that detour every time, set `model: opus` and `effort: xhigh` in `~/.claude/agents/expert-reviewer.md`. [More](reference.md#when-the-strongest-model-is-not-on-your-account). |
| A kit file you copied is cut off or differs | Copy kit files with `new-project.sh` or plain `cp`. A shell wrapper that shortens command output can cut a file copied through a pipe (seen with `git show <sha>:<file> > file`). Compare the copy with the kit afterwards: `new-project.sh --dry-run` marks each skipped file "same as the kit" or "differs from the kit". |
| `new-project.sh` says "missing required tools" | Install the listed tools. Nothing was changed. |
| `new-project.sh` says the folder is not a git repo | It continues anyway. Run `git init` there, since worktrees and PRs need it. |
| Claude follows a placeholder like `<test>` literally | Fill in or delete the blanks in `CLAUDE.md`. |
| Commits or PRs get a sign-off line you did not want | The `attribution` block from the kit settings is not active. Merge it in, see [reference.md](reference.md#settings-line-by-line). |
| `gate.sh` says NOT_APPROVED | `CI_APPROVAL_LABEL` is set and CI is green. Read `approval` in the output: `missing` means the label is not on the PR, `stale` means it was added before the last push, `unknown` means the gate could not tell (a failed `gh` call, a PR from a fork, no push of this head in the newest 100 pushes of the branch). Label names are case sensitive: `Approved` is not `approved`. After the last push take the label off and put it on again (`gh pr edit <pr> --remove-label <label>`, then `gh pr edit <pr> --add-label <label>`): adding a label that is already on the PR makes no new label event, so the gate keeps saying stale. Builders and reviewers never add or remove the approval label. See [run kit](run-kit.md#the-ci-scripts). |
| `gh pr create` or `gh pr view` prints `hint: ... gh event listen ...`, and the lines show up in a report, a PR description or a JSON parse | The hint comes from `gh` itself (since 2.105.0): when it detects an agent (variables such as `AI_AGENT` or `CLAUDECODE`) it prints a suggestion for `gh event listen` on stderr. There is no switch for it: `gh help environment` and `gh config list` list none in 2.107.0, and cli/cli issue 15113 asks for one. Unsetting the agent variables hides it but also takes the agent name out of gh's requests, so the kit does not do that. Keep stderr out of the text (write it to a file), pass PR bodies with `--body-file`, and run `.claude/pr-text-check.sh <pr>` before the merge, see [run kit](run-kit.md#the-pr-text-check). |
| `ci-green.sh` reports a result for the commit before your push | Pass the pushed SHA as the second argument: `.claude/ci-green.sh <pr> <sha>`. It then waits until the PR shows that head. |
| `gate.sh` says GREEN but a job was disabled or removed | Without `CI_CHECK` a skipped or deleted check does not count against the PR. Set `CI_CHECK` to a summary job, see [run kit](run-kit.md#the-ci-scripts). |
| `gate.sh` says CHECK_NOT_FOUND, or `ci-green.sh` exits 2 with it | `CI_CHECK` (from the environment or `.claude/gate.conf`) names a check that is not on the PR head. Read `checks_found` for the names that exist and fix the spelling. `ci-green.sh` only gives up when no other check on the head is pending: a summary check appears after the jobs it depends on, so it keeps waiting while those run, then applies `CI_GREEN_GRACE` (300 seconds by default). So with a mistyped name it keeps waiting up to the overall limit of two hours as long as any other check stays pending, and `gh pr checks` does not show why, because it lists only checks that exist. Run `bash .claude/gate.sh <pr>` by hand: it prints `CHECK_NOT_FOUND` and the names in `checks_found`. See [run kit](run-kit.md#the-ci-scripts). |
| `gate.sh` exits 2 and names `gate.conf` and a line | The file has a key it does not know, an empty value or a line it cannot read. Only `CI_CHECK=name` and `CI_APPROVAL_LABEL=name` are allowed, see [run kit](run-kit.md#the-ci-scripts). |
| `ci-green.sh` exits 1 with HEAD_MOVED soon after start | The PR never showed the sha you passed (a typo, or a force-push replaced it). Check the sha with `gh pr view <pr> --json headRefOid`. |
| `gate.sh` says RED but the PR looks fine | Run it by hand and read `not_green`. If your repo has a summary check, set `CI_CHECK`, see [run kit](run-kit.md#the-ci-scripts). |

## Glossary

| Term | Meaning |
|---|---|
| Agent / subagent | A separate Claude worker your main session starts for one task. It has its own context and returns a result. |
| ADR | Architecture decision record: a written decision about how the system is built, kept in `docs/adr/` (`new-project.sh --docs`). Its status is Proposed, Accepted, Rejected or Superseded by ADR-NNN. An accepted ADR is binding and only a human changes it. |
| Attribution | The sign-off lines (a trailer in a commit, a line in a PR) that Claude Code adds by default. The kit's settings turn them off. |
| Brief | The short description of what to build. You write it, and the planner personas work from it. The template is `docs/brief-template.md` (`new-project.sh --docs`). |
| Cache | A stored copy of the conversation that makes re-reading cheap. It expires after a period without messages: for the main conversation 1 hour on a subscription within plan usage and 5 minutes on an API key or a cloud provider, for subagents 5 minutes. See [cost and context](cost-and-context.md#cache-lifetime). |
| Compaction / summarising | Claude Code replacing the older part of a long conversation by a summary to make room. Detail is lost, the progress log keeps it. |
| Context | Everything Claude currently has in view: the conversation, files it read, tool output. Measured in tokens (roughly three quarters of a word each). |
| Coordinator | Your main Claude Code session, the one you type into. |
| Effort | How much Claude thinks before answering. Higher is slower and more expensive. |
| Gate | The check before the merge (and before review, when the run waits for CI first): are all CI checks green on the latest commit. |
| Handoff | Two things. The handoff file (`.claude/handoff-<topic>.md`) is the briefing for one long run: goal, rules of engagement, done criteria, budget, roles, tickets, written by Claude from the template. The `handoff` skill is the habit of leaving a repo resumable before you clear or quit: the progress log current, a note ending in "Next", nothing uncommitted left unmentioned. |
| Hook | A small script Claude Code runs at a set moment, for example before every tool call. |
| MCP | Model Context Protocol: how Claude Code connects to outside tools (GitHub, issue trackers, databases). |
| Persona | A written reviewer or planner role with its own checklist, in `docs/personas/`. |
| PR | Pull request. |
| PRD | Product requirements document. |
| Pickup | The `pickup` skill: start a session by reading the progress log and checking it against git and open pull requests. |
| Progress log (ledger) | `.claude/PROGRESS.md`, the written record of a piece of work that survives summarising: a state table, decisions, what is blocked on you and dated notes that each end in "Next". The coordinator keeps it. |
| Rules of engagement | The list in a handoff of the documents every agent in the run must read and obey: `CLAUDE.md`, ADRs and other binding docs. |
| Skill | A folder with a `SKILL.md` that Claude loads when your request matches its description, or when you type its name. See [reference.md](reference.md#the-two-skills). |
| Slice | A small end-to-end piece of the work, as the architect persona cuts it. |
| Worktree | A second checkout of the same git repo in another folder (`git worktree add`), so parallel builders do not overwrite each other. |
