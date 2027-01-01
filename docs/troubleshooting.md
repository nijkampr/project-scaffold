# Troubleshooting

What to do when something does not show up or says no, in four groups: [install and agents](#install-agents-and-new-projects), [hooks and settings](#hooks-settings-and-warnings), [the status line](#the-status-line) and [the run kit scripts](#the-run-kit-scripts). If a word is new, the [glossary](glossary.md) has it.

Back to the [README](../README.md). Next: [reference](reference.md).

## Install, agents and new projects

The kit is not where you expect it, or an agent does not act as written.

| Problem | Fix |
|---|---|
| The kit agents are not there | Run `bash ~/project-scaffold/install.sh --check`: it lists each kit file as `same`, `missing` or `differs`. A file with the same name that you had before was kept (see [install](install.md#what-installsh-does)). `install.sh` adds the missing ones, `install.sh --update` replaces the ones that differ and saves your copy first ([updating](install.md#updating)). Start a new session if the list looks old. |
| `/handoff` or `/pickup` is not found | The skills are installed to `~/.claude/skills/`. Run `bash ~/project-scaffold/install.sh --check`, then run `/reload-skills` or start a new session. |
| An agent reports "No such tool available: ..." | The tool is missing from the `tools:` line of that agent's file in `~/.claude/agents/`. Add it there. The kit's agents list `Monitor` and `TaskStop` for this reason, see the [reference](reference.md#tool-limits-and-why). |
| In code mode a kit agent lists only `REPL` as its direct tool | This is expected (seen in headless runs on one Claude Code version), and the agent can still run shell commands through it. You do not need to add `REPL` to its `tools:` line. [What was tried](reference.md#tool-limits-and-why). |
| An agent still behaves like its old version | If you edited the file, start a new session. If you never edited it, your copy may be older than the kit: `install.sh --check` shows `differs`, and `install.sh --update` brings it up to date ([updating](install.md#updating)). |
| `expert-reviewer` stops with "ABORTED: running on ..." | Your account does not have Fable, and the replacement Claude Code picked was not Opus (Haiku or Sonnet, say). Claude starts it again on Opus. To skip that detour every time, set `model: opus` and `effort: xhigh` in `~/.claude/agents/expert-reviewer.md`. [More](reference.md#when-the-strongest-model-is-not-on-your-account). |
| A kit file you copied is cut off or differs | Copy kit files with `new-project.sh` or plain `cp`. A shell wrapper that shortens command output can cut a file copied through a pipe (seen with `git show <sha>:<file> > file`). Compare the copy with the kit afterwards: `new-project.sh --dry-run` marks each skipped file "same as the kit" or "differs from the kit". |
| `new-project.sh` says "missing required tools" | Install the listed tools. Nothing was changed. |
| `install.sh` stops because it runs as root for another user's home, or because the kit path holds a tab | Run it as your own user, without sudo: a root run would put root-owned files in your home folder. For a tab in the kit path, move the folder. Nothing was changed. |
| `install.sh` or `new-project.sh` stops because a folder is a symlink | `~/.claude` subfolders (or `.claude`, `docs` in the target) that are symlinks would send kit files somewhere else. `--check` says how many files it could not compare and exits 1. Replace the link with a real folder, or copy by hand. Nothing was changed. |
| `new-project.sh` refuses `$HOME` or `/` as the target | Give it a project folder. |
| `install.sh` or `new-project.sh` says `error: <folder> cannot be written` | The folder it names is read-only or you have no permission there, and the run has to write in it (a kit file is missing there, or `--update` or `--uninstall` has to change one). A read-only folder with nothing to write does not stop the script. Make it writable (`chmod u+w <folder>`, or fix the owner) and run the script again. Nothing was changed. A dry run says the same. |
| `new-project.sh` did not copy a file you expected | Editor files, swap files and files git ignores in the kit checkout are not copied. |
| `install.sh --update` says a file is "an older kit version, you had not changed it" | `~/.claude/scaffold-manifest` holds the checksum of each file the kit put there. A match means the file is a past kit copy, so it is replaced without a warning. A mismatch is your edit: your copy goes to `~/.claude/backups/`. |
| `new-project.sh` says the folder is not a git repo | It continues anyway. Run `git init` there, since worktrees and PRs need it. |
| Claude follows a placeholder like `<test>` literally | Fill in or delete the blanks in `CLAUDE.md`. |

## Hooks, settings and warnings

Something that should warn you, or sign off, does not.

| Problem | Fix |
|---|---|
| No warnings, no status line | You had a `settings.json` and have not merged `settings.scaffold.json` yet, see [install](install.md#settings-the-merge-flow). Start a new session: that is the sure way to load new hooks and settings. |
| The session warning never shows | The hook reads the session transcript, a file layout Anthropic does not document. If an update changed it, the hook fails silent. See the [reference](reference.md#session-bloat-warnsh). It also needs jq. Check `SCAFFOLD_CONTEXT_WARN` too: `off` silences it, and `model` shows nothing to you. The size warning comes once per 50k tokens of growth, so a second prompt at the same size is quiet on purpose. To see the hook work, [run it by hand](#try-the-hooks-by-hand). |
| The reminder to delegate never shows | It is a note for Claude, and you do not see it at any setting, so lowering `CC_DELEGATE_AT` will not make it appear. It fires once, after the sixth heavy read since your last prompt or the last helper, and it needs jq. Reads with `tail`, `head`, `sed -n` or `grep` on one file do not count. MCP tools count when the tool name contains `search` or `query`; add others with `CC_HEAVY_MCP`. Add other Bash commands that read a lot with `CC_HEAVY_BASH`. To see the hook work, [run it by hand](#try-the-hooks-by-hand). |
| A helper agent says a command was refused by the agent guard | That is the guard working: the helper tried `gh pr merge` or a push to the default branch. Tell the coordinating session to merge, and have the helper push a feature branch. To switch the guard off, set `CC_AGENT_GUARD_OFF=1`, see the [reference](reference.md#agent-guardsh). |
| Commits or PRs get a sign-off line you did not want | The `attribution` block from the kit settings is not active. Merge it in, see the [reference](reference.md#settings-line-by-line). |

## The status line

A field is missing, or shows less than you expected.

| Problem | Fix |
|---|---|
| Status line shows no usage | The usage part shows once Claude Code sends the data. For the plan limits, its documentation says that is after the first API response of a session. Limits are only there on Pro, Max, Ultra or a [Claude apps gateway](glossary.md#claude-apps-gateway) with a spend limit. With `CC_STATUS_USAGE=limits` an Enterprise account shows nothing here, see [reference](reference.md#the-status-line). |
| Status line shows no spend limit or no cache fields | Both need a recent Claude Code: the cache fields and the spend percentage need v2.1.251, the dollar amounts v2.1.284. |
| The cost fields stay empty and ccusage works by hand | Each ccusage call has a time limit of 45 seconds. If yours takes longer (a slow machine or a large history), set `CC_CCUSAGE_TIMEOUT` higher, see [the status line](reference.md#the-status-line). Figures older than an hour or from an earlier day are hidden until a refresh succeeds. A failed refresh is not tried again for 60 seconds. Delete `~/.claude/.cache/.refresh-failed` to try at once, and run `ccusage claude daily --json` (`ccusage daily --json` on ccusage 18 or older) to see the error. After you upgrade ccusage the fields can go away on purpose: when its JSON no longer has the shape the script reads, the numbers are removed rather than shown wrong. |
| Status line shows only the session's dollars | Install ccusage (`npm i -g ccusage`) for today. If you have it already, see the row above: figures that are old or took longer than the time limit are not shown. The month shows when you also set `CC_MONTH_BUDGET`. The first render after a start shows no cost fields: the refresh runs in the background and the next render has them. |

## The run kit scripts

`ci-green.sh` and `gate.sh`. The two verdicts that need steps are further down.

| Problem | Fix |
|---|---|
| `gh pr create` or `gh pr view` prints `hint: ... gh event listen ...`, and the lines show up in a report, a PR description or a JSON parse | The hint comes from `gh` itself (since 2.105.0): when it detects an agent (variables such as `AI_AGENT` or `CLAUDECODE`) it prints a suggestion for `gh event listen` on stderr. There is no switch for it: `gh help environment` and `gh config list` list none in 2.107.0, and cli/cli issue 15113 asks for one. Unsetting the agent variables hides it but also takes the agent name out of gh's requests, so the kit does not do that. Keep stderr out of the text (write it to a file), pass PR bodies with `--body-file`, and run `.claude/pr-text-check.sh <pr>` before the merge, see [the run kit](run-kit.md#the-pr-text-check). |
| `ci-green.sh` reports a result for the commit before your push | Pass the pushed SHA as the second argument: `.claude/ci-green.sh <pr> <sha>`. It then waits until the PR shows that head. |
| `gate.sh` says GREEN but a job was disabled or removed | Without `CI_CHECK` a skipped or deleted check does not count against the PR. Set `CI_CHECK` to a [summary check](glossary.md#summary-check), see [run kit](run-kit.md#the-ci-scripts). |
| `gate.sh` prints `note: CI_CHECK is not set, so every check counts ...` on stderr | Neither the environment nor `gate.conf` sets `CI_CHECK`, so a PR that deletes the failing job gets GREEN. Set `CI_CHECK=ci-ok` (or the name of your [summary check](glossary.md#summary-check)) in `.claude/gate.conf`. The verdict and the JSON are not changed by the note. |
| `gate.sh` prints `note: CI_CHECK is not set and there is no .../gate.conf ...` (or `note: no gate.conf at ...` when `CI_CHECK` is set) on stderr, `"gate_conf":null` in the JSON | No `gate.conf` next to the script, so only the environment sets `CI_CHECK` and `CI_APPROVAL_LABEL`. Copy the file from the kit's `template-run/.claude/` or run `new-project.sh --run` again. |
| `gate.sh` exits 2 and says `gate.conf` is not a readable file | The file is there but has no read permission, is a folder or a broken symlink. The gate stops instead of running without it. |
| `gate.sh` or `ci-green.sh` exits 2 and says a `gate.conf` is next to a symlink to the script | `.claude/gate.sh` is a link to a shared copy, and the repo has its own `gate.conf` beside the link. The gate reads the one in the shared folder, so yours would be ignored: it stops instead. Copy the scripts into the repo, or keep one `gate.conf`. |
| `gate.sh` exits 2 and says `gate.conf` has a carriage return | The file has old Mac line endings. Save it with Unix line endings. |
| `gate.sh` exits 2 and says it has no workflow event for a run, or could not read the workflow runs | The gate asks GitHub (GraphQL) for the event of each workflow run, to tell a push run from a pull_request run. The question failed or the run is not listed yet. Check `gh auth status`, wait a moment and run it again. It never reads such a check as green. |
| `gate.sh` exits 2 and names `gate.conf` and a line | The file has a key it does not know, an empty value or a line it cannot read. Only `CI_CHECK=name`, `CI_APPROVAL_LABEL=name` and `CI_APPROVAL_ACTORS=login,login` are allowed, see [run kit](run-kit.md#the-ci-scripts). |
| `ci-green.sh` exits 1 with HEAD_MOVED soon after start | The PR never showed the sha you passed (a typo, or a force-push replaced it). Check the sha with `gh pr view <pr> --json headRefOid`. |
| `gate.sh` says GREEN and GitHub still refuses the merge | The gate is a check, the ruleset is the lock, and they can disagree. Compare the check named in `CI_CHECK` with the one in the ruleset (`gh api repos/OWNER/REPO/rules/branches/main > rules.json`): the names have to be the same. With the branch required to be up to date, update the branch and let CI run again. See [protect the default branch](run-kit.md#protect-the-default-branch-in-github). |
| GitHub's merge box waits for a check that never comes | The required check never reported: the job does not exist yet, was never run, has another name, or a path filter skipped its workflow. Require a summary job that always runs and has run once, see [protect the default branch](run-kit.md#protect-the-default-branch-in-github). |
| `gate.sh` says RED but the PR looks fine | Run it by hand and read `not_green`. If your repo has a [summary check](glossary.md#summary-check), set `CI_CHECK`, see [run kit](run-kit.md#the-ci-scripts). |

## Try the hooks by hand

All three hooks read one line of JSON on standard input and print JSON, so you can run them from a shell, without Claude Code. They need jq. This is the way to see that a hook works, and the only way to see the delegation reminder, because Claude Code does not show it to you.

**The session warning.** This feeds it a transcript that ends in about 205k tokens of context:

```bash
T=$(mktemp)
U='"input_tokens":1200,"cache_read_input_tokens":198000,"cache_creation_input_tokens":6100'
NOW=$(date -u +%Y-%m-%dT%H:%M:%S.000Z)
printf '{"type":"assistant","timestamp":"%s","message":{"model":"claude-opus-4-5","usage":{%s}}}\n' "$NOW" "$U" > "$T"
echo "{\"transcript_path\":\"$T\"}" | bash ~/.claude/hooks/session-bloat-warn.sh | jq .
```

You should see this. `systemMessage` is the line for you, `additionalContext` is the instruction for Claude. `jq` prints each of them on one line. They are wrapped here:

```json
{
  "systemMessage": "Context ~205k tokens and climbing. Finish this step, run /handoff,
    then /pickup in a fresh session.",
  "hookSpecificOutput": {
    "hookEventName": "UserPromptSubmit",
    "additionalContext": "The context is at 205300 tokens and every turn re-sends all of it.
      Do not interrupt the current step. At the next natural stopping point,
      propose to the user in one sentence: finish up, run /handoff, start a
      fresh session and run /pickup there."
  }
}
```

**The delegation reminder.** Six `Read` calls in one session. Calls 1 to 5 print nothing and the sixth prints the reminder. A seventh call in the same session would print nothing again:

```bash
for i in 1 2 3 4 5 6; do
  echo "{\"session_id\":\"test-$$\",\"tool_name\":\"Read\"}" |
    bash ~/.claude/hooks/delegation-nudge.sh
done | jq .
```

```json
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "additionalContext": "Delegation check: 6 heavy inline calls since the last subagent.
      If more reading is coming, hand it to scout (Haiku) or analyst (Sonnet)
      and take back conclusions only. Shown once per streak."
  }
}
```

The session id has to be new on each try. `$$` does that. With a fixed id a second run prints nothing, because the counter file in `cc-scaffold-<uid>` in your temp folder is already past six.

**The agent guard.** A call from a helper agent (`agent_id` is set) that tries to merge. The same line without `agent_id` is a call from the main session and prints nothing:

```bash
echo '{"tool_name":"Bash","agent_id":"demo","cwd":"/tmp","tool_input":{"command":"gh pr merge 5"}}' |
  bash ~/.claude/hooks/agent-guard.sh | jq .
```

```json
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "Refused by the agent guard: gh pr merge. A helper agent does not
      merge pull requests. Report to the coordinating session that the pull request is ready:
      it merges."
  }
}
```

The command is only read, never run. The hook prints one compact line, `jq .` spreads it out.

If a command prints nothing at all, check `jq --version`, and that the file exists at that path: `ls ~/.claude/hooks`.

## Two gate problems with steps

### `gate.sh` says NOT_APPROVED

`CI_APPROVAL_LABEL` is set and CI is green, but the label is not accepted.

1. Read `approval` in the output. `missing` means the label is not on the PR. `stale` means it was added before the last push. `unknown` means the gate could not tell (a failed `gh` call, a PR from a fork, no push of this head in the newest 100 pushes of the branch, or `CI_APPROVAL_ACTORS` is set and `labeled_by` is not one of the listed logins).
2. Label names are case sensitive: `Approved` is not `approved`.
3. After the last push the label has to come off and go on again: `gh pr edit <pr> --remove-label <label>`, then `gh pr edit <pr> --add-label <label>`. Adding a label that is already on the PR makes no new label event, so the gate keeps saying stale. Who runs the two commands depends on who sets the label in your handoff. If the owner sets it, the coordinator stops and asks the owner, who runs them. If the coordinator sets it, it runs them after a reviewer passed the new head, or the review check said no for it.
4. Builders and reviewers never add or remove the approval label, see [the run kit](run-kit.md#the-ci-scripts).

### `gate.sh` says CHECK_NOT_FOUND, or `ci-green.sh` exits 2 with it

`CI_CHECK` (from the environment or `.claude/gate.conf`) names a check that is not on the PR head.

1. Run `bash .claude/gate.sh <pr>` by hand. It prints `CHECK_NOT_FOUND` and the names that exist in `checks_found`. `gh pr checks` does not show this, because it lists only checks that exist.
2. Fix the spelling in the environment or in `gate.conf`.
3. If `ci-green.sh` is still running, know that it only gives up when no other check on the head is pending: a summary check appears after the jobs it depends on, so it keeps waiting while those run, then applies `CI_GREEN_GRACE` (300 seconds by default). With a mistyped name it can wait up to the overall limit of two hours as long as any other check stays pending. Stop it and start it again after the fix.

More on both scripts in [the run kit](run-kit.md#the-ci-scripts).
