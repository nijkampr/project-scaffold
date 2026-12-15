# Reference

What gets installed and how each piece behaves. Back to the [README](../README.md).

## What gets installed

| What | Where | Details |
|---|---|---|
| Six helper agents | `~/.claude/agents/` | [below](#the-six-agents) |
| Two skills | `~/.claude/skills/<name>/SKILL.md` | [below](#the-two-skills) |
| Two warning hooks | `~/.claude/hooks/` | [below](#the-two-hooks) |
| One output style (off until you switch it on) | `~/.claude/output-styles/direct.md` | [below](#the-output-style) |
| Status line | `~/.claude/statusline-command.sh` and `~/.claude/lib/statusline-cost.sh` | [below](#the-status-line) |
| Settings | `~/.claude/settings.json` or `settings.scaffold.json` | [below](#settings-line-by-line) |

`install.sh --update` keeps your replaced files in `~/.claude/backups/scaffold-<date>-<time>/`, one folder per run, under the same paths they had in `~/.claude`. The kit never deletes that folder.

Per project, `new-project.sh` adds the files described in [install](install.md#add-the-kit-to-a-repository).

## The six agents

Claude picks an agent by its description, or you name it ("use scout to ..."). Opus, Sonnet and Haiku are Claude's model sizes: Opus is the most capable and the most expensive, Haiku the cheapest. The source is in [kit/agents/](../kit/agents/).

| Agent | Model, effort | Can write files | What it does |
|---|---|---|---|
| `scout` | Haiku, low | No | Reads many files, searches, pulls logs, looks things up. Returns conclusions with `file:line` pointers, never the raw text. |
| `analyst` | Sonnet, low | Yes | Reading that needs judgment: triage, comparing two configs, drafting a mechanical change. |
| `implementer` | Sonnet, medium | Yes | Builds one ticket in its own worktree, tests first, stops at "pushed, PR open". Does not merge and does not post on the ticket. |
| `reviewer` | Sonnet, medium | No | Reviews a finished change as one or more personas. Always started fresh, so it has no bias from the build. For a change in behaviour it runs the tests and odd inputs in a scratch copy of the tree and marks each verdict `executed` or `read only`. |
| `expert-reviewer` | Fable, high. Opus where Fable is missing | No | Only where a mistake is expensive: money, security, deleting data, a migration you cannot undo. Costs more. The first line of its report names the model it ran on, and it refuses to review on Sonnet or Haiku. See [When the strongest model is not on your account](#when-the-strongest-model-is-not-on-your-account). |
| `finding-verifier` | Sonnet, high | One verdict file | When someone (or something) produced a list of suspected bugs, it tries to disprove each one independently before you act on it. |

"Can write files" means the agent has Edit, Write or NotebookEdit in its tool list. Every agent has Bash, see the next section.

You edit an agent by editing its file in `~/.claude/agents/`. An open session picks the change up within seconds. If an agent still behaves like its old version, start a new session.

`CLAUDE_CODE_SUBAGENT_MODEL=haiku` in the settings only applies to agents that do not name a model. All six here name one, so it matters for the agents Claude Code brings itself and for spawns without a model. It is a safety net, not a requirement. Remove it and those spawns run on the model of the main session. That works and costs more, which matters most when you pay per token.

### When the strongest model is not on your account

`expert-reviewer` asks for Fable. An organisation can block a model, and a plan can leave it out. **Here's the catch:** Claude Code does not stop when that happens. It runs the agent on another model without an error, in this order:

1. The newest permitted model of the same family.
2. `CLAUDE_CODE_SUBAGENT_MODEL`, which the kit's settings set to Haiku.
3. The model of the main session.

An interactive session shows a warning with both model names, which is easy to miss in a long build. A deep review from Haiku looks like the real thing and is worth little, so the agent checks the model itself:

- **On any model other than Fable or Opus** it stops with one line, and Claude starts it again on Opus, at effort `xhigh` (a spawn takes an effort from Claude Code v2.1.292). The check is an allow list, so a new top model needs its name added to the agent file.
- **On Fable or Opus** it reviews, and the first line of its report names the model. You always know whether a review came from Fable or from the Opus fallback.

With the kit's settings a blocked Fable lands on Haiku first, so every review costs one wasted start of a few hundred tokens. Without `CLAUDE_CODE_SUBAGENT_MODEL` it lands on the model of your main session, and on Opus the review runs at once.

**No Fable for good?** Set `model: opus` and `effort: xhigh` in `~/.claude/agents/expert-reviewer.md`. The comments at the top of that file explain the same thing, and they cost nothing: Claude Code does not send the front matter to the model.

The `fallbackModel` setting is a different thing. It covers a model that is overloaded or down, for the whole session, and from v2.1.247 for subagents too. The kit does not set it.

## The two skills

A skill is a folder with a `SKILL.md`: a few lines of front matter (`name`, `description`), then the instructions. Claude Code lists the name and description of every skill and loads the rest only when your request matches the description, so an unused skill costs a few lines: its description, which is always listed. You can also call one by name, `/handoff` or `/pickup`. Personal skills live in `~/.claude/skills/<name>/SKILL.md`. The format is described in the [Claude Code documentation](https://code.claude.com/docs/en/skills).

| Skill | Use it | What it does |
|---|---|---|
| `handoff` | Before you clear, quit or leave, or when the context is large | Updates the progress log (state table, a dated note ending in "Next"), says what is uncommitted or unpushed and asks, checks a run handoff file against reality, and tells you what to type in the next session. |
| `pickup` | At the start of a session | Reads the log, takes the newest "Next", checks git and open pull requests, reports where they disagree and proposes the first step before anything is built. |

The source is in [kit/skills/](../kit/skills/). Edit your copy in `~/.claude/skills/` like an agent file. A new skill folder needs a new session to show up.

## Tool limits, and why

Each agent file lists the tools it may use in its `tools:` line. Without that line an agent inherits everything your main session has, including connected mail, chat or home devices. The list is a real limit, with one catch: every agent here has Bash, so "read-only" for a shell command is an instruction, not a lock. The reviewers are told to run a change only in a scratch copy of the tree, never in the checkout they were given. **The scratch copy protects the checkout, nothing else:** code from a PR still runs with your home folder and your `gh` login. So they also point `HOME` and `TMPDIR` into the scratch folder, run no install step that writes outside it, run nothing that needs the network or credentials, and review read only when the change looks hostile or the author is not trusted. That last call is an instruction in the agent file, not a lock: for a PR from someone you do not trust, tell the reviewer not to run it.

Next to Bash every agent lists `Monitor` and `TaskStop`. Claude Code tells an agent to watch a long command (a test run, a CI wait) with Monitor and to stop it with TaskStop. An agent whose list lacks them tries anyway, gets "No such tool available: Monitor" and loses a turn. Monitor runs a shell command, as Bash does, and TaskStop only stops a running task, so neither lets an agent change anything it could not already change with Bash. A name your Claude Code version does not know is ignored.

Narrow tool lists are the part of the design that enforces a boundary. A rule about method ("read the tests first") is something Claude can usually decide itself.

## Connect your own MCP servers

An MCP server (Model Context Protocol) is an outside tool connection such as an issue tracker, a wiki or your logs. To let an agent use one, add it to the `tools:` line in your copy in `~/.claude/agents/`. `/mcp` in Claude Code shows the names.

```yaml
tools: Read, Grep, Glob, Bash, Monitor, TaskStop, ToolSearch, mcp__<server>__*
disallowedTools: mcp__<server>__<tool that writes>
```

`mcp__<server>__*` gives the whole server. For `scout`, `analyst` and the reviewers, list the tools that write under `disallowedTools`, or name only the reading tools under `tools`.

The kit's agents list `ToolSearch`, and the settings turn tool search on. We have not tested the agents without it, so keep it in the list.

If you also use `mcp__...` tools for heavy reading, list them in `CC_HEAVY_MCP` so they count towards the reminder (see below).

Keep names of your company, projects and servers in your own copy, not in the kit.

## The two hooks

Hooks are small scripts Claude Code runs at set moments. Both live in [kit/hooks/](../kit/hooks/), both need jq and do nothing without it, and neither ever blocks a prompt or a tool call.

### session-bloat-warn.sh

Runs when you submit a prompt (`UserPromptSubmit`). It reads the size of the live context from the session transcript and warns in two cases. The advice is the same in both: finish the current step, run `/handoff`, start a fresh session and run `/pickup` there. The progress log carries the state across.

- **The conversation is large.** It sums the input, cache read and cache creation tokens of the last assistant usage record, which is what the next turn will re-send. It warns in four steps, each firmer in its wording: 150k, 200k, 250k and 300k tokens. For example: `Context ~200k tokens and climbing. Finish this step, run /handoff, then /pickup in a fresh session.`
- **You come back after a pause.** If the context is at least 100k and the last assistant message is 60 minutes old or more, it says the cache expired: `Idle 2h: cache expired, ~200k tokens re-sent. Run /handoff, then /pickup in a fresh session.` With `CC_PRICE_PER_MTOK` set it adds a dollar figure. This message replaces the size message.

The line for you is one line, under 110 characters, so it reads well on a phone.

**How often.** The idle warning comes on every prompt that meets its conditions, but after it the cache is warm again, so it does not repeat. The size warning comes once when the context passes 150k, and again after the context has grown by another 50k tokens since the last warning. When the context is smaller than at the last warning (after `/compact` or `/clear`) the count starts again. The count is a small file per session in your temp folder, named after the session id. If the input has no session id, there is nothing to key the file on and the hook warns on every prompt.

**Who sees it.** The warning goes to you (`systemMessage`), to the model (`hookSpecificOutput` with `hookEventName` `UserPromptSubmit` and `additionalContext`), or both. The model gets a short instruction: the context is at N tokens, do not interrupt the current step, and at the next natural stopping point propose the handoff route to the user in one sentence. That lets a coordinating session act on the warning, which a message for the user alone does not allow. The format is the one in the [Claude Code hooks reference](https://code.claude.com/docs/en/hooks).

| `SCAFFOLD_CONTEXT_WARN` | You | The model |
|---|---|---|
| `both` (default) | Yes | Yes |
| `user` | Yes | No |
| `model` | No | Yes |
| `off` | No | No |

Any other value, including an empty one, acts as `both`. Write the values in lowercase.

After a `/compact` the transcript has a line for the compaction (it carries `compactMetadata`) and no usage record, so the last usage record still shows the size from before. When that line is newer than the last usage record, the hook takes the size from its `postTokens` and skips the idle message for that prompt. If `postTokens` is not a number, it says nothing.

| Variable | Default | Does |
|---|---|---|
| `CC_BLOAT_WARN_AT` | 150000 | First, gentle warning |
| `CC_BLOAT_TIER2_AT` | 200000 | Firmer |
| `CC_BLOAT_TIER3_AT` | 250000 | Loud |
| `CC_BLOAT_NAG_AT` | 300000 | Very large |
| `CC_IDLE_WARN_MIN` | 60 | Minutes of pause before the idle warning |
| `CC_PRICE_PER_MTOK` | unset | Your cache-write price in dollars per million tokens. Adds a dollar figure to the idle warning. |

A value that is not a plain number falls back to the default. The 60-minute default matches the one-hour cache of a subscription. On an API key or a cloud provider the main conversation is cached for 5 minutes, see [cost and context](cost-and-context.md#cache-lifetime), so set `CC_IDLE_WARN_MIN=5` there.

**What the hook depends on.** It reads `.message.usage` and `.timestamp` from the last line of the transcript file that mentions "usage". Anthropic does not document that file layout. If a Claude Code update changes it, the hook fails silent: it prints nothing and exits 0, so the warnings stop without an error. If the warnings never show, check this first.

### delegation-nudge.sh

Runs before every tool call (`PreToolUse`, matcher `*`). It counts **heavy inline calls** in the main session since the last agent spawn:

- `Read`, `Grep`, `Glob`, `WebFetch`, `WebSearch`
- MCP tools whose name, after the `mcp__<server>__` prefix, contains `search` or `query` in any case (`searchJiraIssues`, `slack_search_public`, `run_query`), and `get_file_contents`. A server whose own name contains `search` does not count by that. Other tools, such as `getJiraIssue`, count only when you list them in `CC_HEAVY_MCP`
- Bash commands that start with or pipe through `cat`, and commands with `kubectl logs`, `curl`, `gh api`, `jq`, `grep -r`, `rg` or `find` anywhere in them

`tail`, `head`, `sed -n` and `grep` on one named file (without `-r`) do not count. They are bounded reads, such as following a test log or reading a status, and the reminder was firing after those.

At the sixth, it adds one reminder: if more reading is coming, hand it to `scout` or `analyst` and take back conclusions only. It fires **once per streak**. The streak resets on the next agent spawn or the next prompt you type. Calls made inside helper agents are ignored, since that is where the reading belongs.

It also checks spawns, because a helper on the same expensive model as the main session only moves the spend. It warns when:

- a spawn passes a top-tier model as its model parameter (see `CC_TOP_MODELS`). Not for an agent whose own file names a top-tier model, such as a restart of `expert-reviewer` on Opus: you chose that cost;
- a spawn has no model and no agent type, or is `general-purpose`, so it runs on the model of the main session. With `CLAUDE_CODE_SUBAGENT_MODEL` set, that model is used instead, and the hook only warns when the variable itself names a top-tier model;
- a spawn names an agent whose file says `inherit`, or has no `model:` line while `CLAUDE_CODE_SUBAGENT_MODEL` is not set. The kit's own agents all name a model, so they never trigger it;
- a spawn is a fork: a subagent that inherits the whole context on the parent's model.

The check follows the order in which Claude Code picks a helper's model: the model parameter of the spawn, the `model:` line of the agent file, `CLAUDE_CODE_SUBAGENT_MODEL`, the main session. It looks for the agent file in the project's `.claude/agents/` first, then in `~/.claude/agents/`. It stays quiet for an agent whose file it cannot find and for plugin agents (a colon in the name), because it cannot tell which model they use.

| Variable | Default | Does |
|---|---|---|
| `CC_DELEGATE_AT` | 6 | Heavy calls before the reminder |
| `CC_DELEGATE_OFF` | 0 | Set to 1 to turn it off |
| `CC_HEAVY_MCP` | empty | Extra MCP tools that count as heavy, added to the built-in ones (it never replaces them). Glob patterns separated by spaces or commas, for example `getConfluencePage get*`. |
| `CC_TOP_MODELS` | `opus\|fable\|mythos` | Which model names count as top-tier: a regular expression, matched ignoring case. The status line uses the same variable. |

`CC_HEAVY_MCP` patterns are matched ignoring case against the tool part only, the text after `mcp__<server>__`. Write `getConfluencePage`, not `mcp__wiki__getConfluencePage`, and a pattern never matches a server name. `*`, `?` and `[...]` work as in a shell glob, and `get*` counts every tool that starts with `get`, so use it when you accept that volume. Spaces, tabs and commas separate patterns, so an empty value, stray separators or a pattern that matches nothing change nothing, and the built-in rules stay on. Tabs and newlines separate patterns too. The tool part starts after the first `__` that follows `mcp__`, so a server name that itself contains `__` shifts it. The built-in `search` rule matches anywhere in the tool part, so names such as `research_notes` count too. Set `CC_HEAVY_MCP` like the other `CC_` variables, in the `env` block of `settings.json` or in the shell that starts Claude Code. The value is only used as a pattern: it is never run as a command and never matched against file names.

A value that is not a plain number falls back to the default. The hook keeps a small counter file per session in your temp folder. It has no lock: when Claude Code runs tool calls in parallel a count can be lost, so the reminder can come a call late or, rarely, twice. Code Mode is a Claude Code mode in which the main session calls its tools from scripts. The hook still sees each call there under its own name and counts it.

## The output style

An output style is a Markdown file that changes how Claude writes its answers for a whole session. [kit/output-styles/direct.md](../kit/output-styles/direct.md) is the kit's one style, named `Direct`. The format is described in the [Claude Code documentation](https://code.claude.com/docs/en/output-styles).

**It is installed, not switched on.** `install.sh` puts the file in `~/.claude/output-styles/` through the same paths as the agents: never overwritten, listed by `--check`, backed up by `--update`, removed by `--uninstall` when unchanged. The kit's `settings.example.json` does not set `outputStyle`, so nothing changes until you choose it.

| What `Direct` asks for | |
|---|---|
| Answer first | The first sentence is the answer, the result or the decision. No lead-in and no restating the question. |
| No praise, no service phrases | No "Great question", "Happy to" or "Let me know if". |
| No recap | Finished work is reported in a line or two. |
| Say it plainly | When something is wrong, say so and show why: file and line, command output, a number. Say it as plainly when Claude was wrong. |
| Numbers next to claims | "1.8 s at p95, up from 0.4 s", not "slow". |
| One recommendation | No list of options unless you ask for one. |
| Plain punctuation, no persona | No em or en dashes, no jokes, no swearing. |

It keeps Claude Code's software engineering instructions (`keep-coding-instructions: true`), so it only changes the tone and the shape of the answers, not how Claude codes.

**Switch it on.** Any one of these:

- Run `/output-style direct`, or `/config` and pick **Output style**. Both save the choice to `.claude/settings.local.json` of the current project.
- Set `"outputStyle": "Direct"` in `~/.claude/settings.json` for every project. The value is case sensitive. A project's own settings take precedence.

The new style applies from your next message. A style file you add or edit is read when Claude Code starts, so restart it after `install.sh --update`.

**Switch it off.** Run `/output-style default`, or remove the `outputStyle` line from the settings file that holds it.

**What it does not do.** A style is an instruction, not a rule in code: Claude follows it, nothing enforces it. It applies to the main conversation (and to a fork), not to helper agents, which run their own prompt. So `scout` and the reviewers keep their own short-answer rules. The `keep-coding-instructions` field only has an effect on the full system prompt: if a custom style seems to drop the coding instructions, set `CLAUDE_CODE_SIMPLE_SYSTEM_PROMPT` to `0`. The style's text is sent with every request, a few hundred tokens that the prompt cache covers after the first one. If you do not like the tone, edit your copy in `~/.claude/output-styles/`.

## The status line

[kit/lib/statusline-command.sh](../kit/lib/statusline-command.sh) prints two lines under the prompt and reads the JSON that Claude Code passes it.

Example, as the script prints it (colours left out):

```text
Opus 5.5 medium · sonostune · +288 -21 lines · session 13m
ctx ▰▱▱▱▱▱▱▱ 12%/1000k · 5h ▰▰▰▱▱▱▱▱ 38% resets in 3h21m · week 54% resets in 1d20h · cache 92% hit, 58m left
```

**Line 1** says who is working, where and what changed. Fields that Claude Code does not send are left out.

| Field | Example | Meaning |
|---|---|---|
| Model, effort | `Opus 5.5 medium` | The model and its effort level. `fast` follows when fast mode is on. |
| Agent | `reviewer` | The agent name, only when the session runs as a named agent. |
| Folder | `sonostune` | The last part of the session's folder. |
| Branch | `pr238*` | The git branch of that folder. `*` means uncommitted changes, `↑2` two commits to push, `↓1` one to pull. A detached head shows the short commit. |
| PR | `PR #12 approved` | The pull request of the branch and its review state, when Claude Code reports one. |
| Changed lines | `+288 -21 lines` | Lines added (green) and removed (red) in this session. |
| Session time | `session 13m` | How long the session has run. |
| Vim mode, kubectl context | `NORMAL`, `k8s:dev` | Only when vim mode is on, or with `CC_STATUS_KUBE=1`. |

The folder and branch are those of the folder the session runs in. When the work happens in a git worktree, they can differ from where the work is.

**Line 2** says what is left. Each part is separated by a dot.

| Field | Example | Meaning |
|---|---|---|
| Context | `ctx ▰▱▱▱▱▱▱▱ 12%/1000k` | How full the context window is, then the size of the window in thousands of tokens. The bar has eight cells. Green below 50%, yellow from 50%, red from 80%. |
| 5-hour limit | `5h ▰▰▰▱▱▱▱▱ 38% resets in 3h21m` | Pro and Max: the share of the 5-hour limit used, and the time until it resets. |
| Weekly limit | `week 54% resets in 1d20h` | The same for the weekly limit. |
| Prompt cache | `cache 92% hit, 58m left` | The share of the input that was read from the prompt cache, and the time until the cache expires. After that, the next turn sends everything again at full price. `cache cold` means there is no warm cache. `cache warm` alone means Claude Code sent neither figure. |

Times show as `7m`, `1h12m` or `3d4h`.

**What "usage" shows depends on how you pay**, so it follows what Claude Code reports:

| You use | You see |
|---|---|
| Pro or Max | How much of the 5-hour and weekly limit is used, and when they reset |
| A Claude apps gateway with a spend limit | How much of that limit is used, as a percentage and, if reported, in dollars |
| API key, or Enterprise with pay per use | Dollars for this session. With ccusage also today, per hour, the share on top models and, if you set a budget, the month |

Dollar amounts are estimates at list price, not your bill. On Pro and Max you do not pay them, so they stay hidden. Before the first answer of a session there is nothing to show yet, so usage appears after Claude's first reply. Fields that Claude Code does not send are left out.

**Minimum Claude Code versions.** The spend limit only exists behind a Claude apps gateway: the percentage needs v2.1.251, the dollar amounts v2.1.284. The prompt cache fields need v2.1.251. On older versions those parts are simply missing.

| Variable | Does |
|---|---|
| `CC_STATUS_USAGE` | `auto` (default, as in the table), `limits`, `cost`, `both` or `off`. `limits` shows nothing on an Enterprise account: Enterprise sends no `rate_limits` in the payload, so there is nothing to show. Use `auto`, `cost` or `both` there. |
| `CC_MONTH_BUDGET` | A number of dollars, for example `300`. Shows the month to date against it. Needs ccusage and only works where dollars are shown. |
| `CC_STATUS_KUBE` | `1` adds your current kubectl context |
| `CC_STATUS_GIT` | `0` leaves out the branch part (name, changes, ahead and behind). For very large repositories, where `git status` is slow. |
| `CC_TOP_MODELS` | Which models count as top-tier for "on top models", as a regular expression. Default `opus\|fable\|mythos`. Change it when your most expensive models are called something else. |

[kit/lib/statusline-cost.sh](../kit/lib/statusline-cost.sh) reads ccusage and caches its answer for 30 seconds. A stale cache is shown at once and refreshed in the background, which never holds up the status line, under dash (`sh` on Debian and Ubuntu) too. A refresh that fails is remembered for 60 seconds in `~/.claude/.cache/.refresh-failed`: until then no new refresh is started, so a broken ccusage is not run on every render. Without ccusage or jq it prints nothing and the cost fields are left out. It was written against the ccusage 20.0.x JSON shape. Before you upgrade ccusage, check `ccusage daily --json | jq '.daily[-1]'`.

**The figures.** `docs/assets/session.svg` and `docs/assets/statusline.svg` in the README are generated from the real output of the status line script by `docs/assets/make-figures.py`. The same script draws the four diagrams: `docs/assets/daily-flow.svg`, `docs/assets/run-kit-review.svg`, `docs/assets/adr-lifecycle.svg` and `kit/personas/process.svg` (it travels with the personas, because `new-project.sh --personas` copies that folder). The diagrams are laid out by hand in the script, so to change one you edit the script. Run `python3 docs/assets/make-figures.py` and commit the figures it rewrites. `tests/check-docs.sh` runs the script with `--check` and fails when a figure is out of date. It also fails on a Mermaid block or an image that points at a missing file.

## Settings, line by line

[kit/settings.example.json](../kit/settings.example.json):

| Line | What it does |
|---|---|
| `env.CLAUDE_CODE_AUTO_COMPACT_WINDOW` = `1000000` | Tells Claude Code to treat the window as 1M tokens when it decides when to summarise. |
| `env.CLAUDE_AUTOCOMPACT_PCT_OVERRIDE` = `30` | Summarise at 30% of that window, about 300k tokens. Models with a 1M window default to about 400k. The kit sets 30% on purpose, see [cost and context](cost-and-context.md#when-long-sessions-get-summarised). |
| `env.CLAUDE_CODE_SUBAGENT_MODEL` = `haiku` | The model for subagent spawns that do not name one. All kit agents name one. Optional: without it those spawns run on the model of the main session. |
| `env.ENABLE_TOOL_SEARCH` = `true` | Turns on tool search, so tool definitions from MCP servers load on demand instead of all up front. |
| `hooks.UserPromptSubmit` | Runs `session-bloat-warn.sh` when you submit a prompt. Timeout 10 seconds. |
| `hooks.PreToolUse`, matcher `*` | Runs `delegation-nudge.sh` before every tool call. Timeout 5 seconds. `*` is the documented form of "match everything". |
| `statusLine` | Runs `statusline-command.sh` for the status line. |
| `attribution` | See below. |
| `model` = `opus` | Default model. |
| `effortLevel` = `medium` | Default effort. |

**`attribution`.** `{"commit": "", "pr": "", "sessionUrl": false}` tells Claude Code not to add its own sign-off lines to commit messages and PR descriptions, and no session link. The CLAUDE.md template and `builder-rules.md` both say "no attribution trailer", and this block makes Claude Code agree with them. **Delete the block and Claude Code's default lines come back.** If your team wants them, delete the block and also change the line in `CLAUDE.md` and `builder-rules.md`, or leave all three alone.

Everything in the file is a default to change. Open `~/.claude/settings.json` and edit what does not fit you.

## CI_CHECK and CI_APPROVAL_LABEL

Both are settings for `gate.sh` in the run kit, read from the environment or from `.claude/gate.conf`. Details in [the run kit](run-kit.md#the-ci-scripts). The arguments of `gate.sh`, including `--ci-only`, are described there too.

| Variable | Does |
|---|---|
| `CI_CHECK` | Name of the one check that decides, for example `all-checks`. Without it every check counts. Set but empty is an error (exit 2). |
| `CI_APPROVAL_LABEL` | Name of the label that stands for an approval, for example `approved`. The owner sets it, or the coordinator sets it after the review passed on the current head, as the project decides. A green PR without that label, or with a label added before the last push, gets the verdict `NOT_APPROVED` (exit 1). `ci-green.sh` ignores it. |

**`.claude/gate.conf`** holds the per-repo defaults, so a forgotten `export` does not leave the gate open. It sits next to `gate.sh`, and `ci-green.sh` reads it through `gate.sh`. One `CI_CHECK=name` or `CI_APPROVAL_LABEL=name` per line, blank lines and lines that start with `#`. The file is parsed as text and never run. A variable that is set in the environment wins over the file, but one that is set and empty (`CI_CHECK` or `CI_APPROVAL_LABEL`) fails with exit 2 and a message. An unknown key, a line that does not parse, an empty value or a key given twice stops the gate with exit 2 and a message. `new-project.sh --run` copies the file with both lines commented out.

**Run the gate from a detached worktree of the default branch, not from the PR's branch.** `gate.sh` and `gate.conf` are read from the checkout the script runs in, so a PR that changes either would be judged by its own version, and the main checkout may sit on a branch without the kit files. Keep a small detached worktree of the default branch for the gate and run `.claude/ci-green.sh` and `.claude/gate.sh` from there. Waiting with `ci-green.sh` from the PR's worktree is fine for convenience, but the gate call that decides the merge runs from the default branch's copy. The commands are in [run-kit](run-kit.md#the-gate-worktree).

**Verdicts and exit codes.** `CHECK_NOT_FOUND` (`gate.sh` exit 3) means `CI_CHECK` is set, the head has checks and none has that name, as after a typo. `checks_found` lists the names that exist. `ci-green.sh` keeps waiting while any other check on the head is still pending (a summary check registers after the jobs it needs), then waits `CI_GREEN_GRACE` seconds more (default 300, the check can register late) and exits 2. No checks at all stays `NO_CHECKS` and keeps waiting. With an expected sha that the PR never shows, `ci-green.sh` stops after the same grace with exit 1 (`HEAD_MOVED`); a sha that is not 7 to 40 hex characters is refused at once with exit 2.

## check-adrs.sh

`.claude/check-adrs.sh [adr-dir]` comes with `new-project.sh --docs`. It checks the ADR folder (default `docs/adr`): file names, numbers, title and Status and Date lines, and the index in `README.md`. It prints one line per problem as `<file>: <problem>` and exits 0 when clean (also with no ADRs), 1 with problems, 2 on a usage error or a missing folder. It needs no jq. Put it in your test command or CI. [Decisions and docs](decisions-and-docs.md#the-check) lists every check.

## Which kit version a file came from

`VERSION` at the kit root holds the version. `new-project.sh` writes one line to `.claude/scaffold-version` in the repo: the version, plus the short git SHA when the kit folder is a git checkout (for example `0.1.0 ce38662`). The first line is never replaced, so it names the kit the first files came from. The note is not a kit file: `new-project.sh` does not compare it with the kit copy or count it as same or differs. On a re-run with another kit version it prints one line with the version the repo was set up with and the version running now. When that run added files, it also adds a second line, `updated with <version> on <date>`, and a later update replaces that second line. `install.sh` writes the same line to `~/.claude/scaffold-version` on a first install if it is missing, `--update` rewrites it, `--check` prints it next to the kit's version and `--uninstall` removes it. Without git, or without a `VERSION` file, nothing fails: the SHA is left out, and the version reads `unknown`. The scripts carry no version lines themselves, so a release does not make every file differ.

## CI of this repo

`.github/workflows/test.yml` runs the tests on ubuntu-22.04 (jq 1.6), ubuntu-latest (jq 1.7) and macOS (bash 3.2).

| Event | Jobs |
|---|---|
| Push to main | All three |
| Pull request that changes a `.sh` file, `kit/`, `template-run/`, `tests/` or `.github/` | All three |
| Pull request with no matching path (docs, `template/`, README, `VERSION`) | The two Ubuntu jobs |

A renamed file counts under its old and its new path, so moving a file out of `kit/` runs macOS. A control character (a newline, a tab) in any changed file name also runs macOS.

On a private repo macOS minutes are billed at ten times the Linux rate, which is why macOS is left out when nothing it tests has changed. The rule lives in `.github/ci-logic.sh`.

**`ci-ok` is the one check to require.** It needs the `changes` and `test` jobs, fails when either failed, was cancelled or was skipped, and passes when macOS was left out on purpose. A job that does not run is invisible to `gate.sh` without `CI_CHECK`, so with branch protection or the gate on this repo use `ci-ok`, for example `CI_CHECK=ci-ok`. `ci-ok` runs from the PR's own checkout, so a PR can change its own check: branch protection or CODEOWNERS on `.github/` is the real guard against that.

## File tree

The kit:

```text
install.sh             once per machine (--update, --check, --uninstall)
VERSION                the kit version, one line
new-project.sh         per repo: [--dry-run] [--run] [--docs | --no-docs] [--personas] [--golden] <repo>
docs/                  these pages
template/              CLAUDE.md, .claude/PROGRESS.md (state table, decisions, blocked, notes)
template-run/          .claude/handoff.md, builder-rules.md, ci-green.sh, gate.sh, gate.conf
template-docs/         docs/adr/ (README.md index, 000-template.md), docs/brief-template.md, .claude/check-adrs.sh
template-golden/       .claude/golden/ (README.md, run.sh, cases/example-readonly-question/)
kit/agents/            the six helper agents
kit/skills/            the two skills (handoff, pickup)
kit/hooks/             the two warnings
kit/output-styles/     the Direct output style (off until you switch it on)
kit/lib/               status line
kit/personas/          reviewers (engineering, product) and planners (planning)
kit/settings.example.json
.github/               the CI workflow and ci-logic.sh (which jobs run, what ci-ok accepts)
tests/run-tests.sh     checks the CI scripts, the status line and both golden runners (against a fake claude)
tests/check-docs.sh    checks these docs: links, counts, banned words
tests/golden/          the kit's golden cases: run-golden.sh, fixture/, cases/ (spends real tokens, never run in CI)
tests/run-linux.sh    runs both in Ubuntu containers (jq 1.6 and 1.7), for checking Linux from a Mac
```

On your machine after install:

```text
~/.claude/agents/              six agents
~/.claude/skills/              handoff/SKILL.md, pickup/SKILL.md
~/.claude/hooks/               session-bloat-warn.sh, delegation-nudge.sh
~/.claude/output-styles/       direct.md
~/.claude/lib/                 statusline-cost.sh
~/.claude/statusline-command.sh
~/.claude/settings.json        or settings.scaffold.json next to yours
~/.claude/scaffold-version     kit version, see below
```
