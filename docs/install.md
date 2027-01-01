# Install and add to a project

You install the kit once per machine. Then you add it to each repository you work in, in one of a few sizes. Your own files are never overwritten.

Back to the [README](../README.md). Next: [daily use](daily-use.md).

## Requirements

| Tool | Why | Check |
|---|---|---|
| Claude Code | The thing this kit configures. Tested with 2.1.346. The floor is 2.1.251: before it, `CLAUDE_CODE_SUBAGENT_MODEL` in the kit's settings overrode the model of all six agents and put them on Haiku. A few features name a newer minimum, and the page that describes them says so. | `claude --version` |
| git | Projects, worktrees | `git --version` |
| jq 1.6 or later | The hooks and the status line read JSON | `jq --version` |
| bash | All scripts (macOS ships bash 3.2, that is fine) | `bash --version` |
| gh (GitHub CLI), logged in | Only for the run kit (`ci-green.sh`, `gate.sh`) | `gh auth status` |
| [ccusage](glossary.md#ccusage) | Optional, a third-party tool, only if you pay per use: cost per day and month in the status line. It fetches the public price list over the network and the status line has it send no usage data | `ccusage --version` (`npm i -g ccusage`). Checked with 20.1.3 (current), 20.0.1, 20.0.51, 19.0.3 and 18.0.11, see [the status line](reference.md#the-status-line) |

Install what is missing: macOS `brew install jq gh`, Debian or Ubuntu `sudo apt-get install jq git` (gh: https://cli.github.com). Both scripts check this themselves and tell you what is missing before they change anything. Tested on macOS and on Ubuntu with jq 1.6 and 1.7. On Windows, use WSL. Not tested: WSL itself, jq 1.5 and a home folder on a network drive.

## Install

```bash
git clone https://github.com/nijkampr/project-scaffold.git ~/project-scaffold
bash ~/project-scaffold/install.sh
```

You can also download the ZIP and unpack it anywhere. The commands in these docs assume `~/project-scaffold`.

## What install.sh does

The figure shows where every file lands: once per machine from `install.sh`, and per repository from `new-project.sh`.

<p align="center">
  <img src="assets/what-lands-where.svg" width="940" alt="Two panels. Once per machine, install.sh puts six agents, the review personas, two skills, three hooks, one output style that is installed but not switched on, the status line and its cost script, the review check script, settings.json, a scaffold-version note and a scaffold-manifest list under ~/.claude. Later, backups appear after an update, and settings.scaffold.json when you already had settings. Per repo, new-project.sh puts CLAUDE.md and a progress log in the repo with no flag. The flag --docs adds the ADR folder, the brief template and the ADR check, --personas adds a copy of the review personas, and --run adds the handoff template, builder rules, the two CI scripts, gate.conf and the PR text check and brings the docs too. CLAUDE.md and the progress log come with the default, --docs and --run, and not with --personas alone, which adds only docs/personas/ and scaffold-version. The flag --golden adds the golden case runner and one example case, and --run does not bring them.">
</p>

It copies 30 files into `~/.claude/` and skips every file that already exists. It also writes a version note, `~/.claude/scaffold-version`, which the count of 30 does not include, and a list of what it installed, `~/.claude/scaffold-manifest`, which no count includes. `--uninstall` later reports 31 files removed.

| From the kit | To |
|---|---|
| `kit/agents/*.md` (six agents) | `~/.claude/agents/` |
| `kit/personas/` (12 personas, their README and one figure) | `~/.claude/personas/` |
| `kit/skills/<name>/SKILL.md` (two skills, `handoff` and `pickup`) | `~/.claude/skills/<name>/SKILL.md` |
| `kit/hooks/*.sh` (three hooks) | `~/.claude/hooks/` |
| `kit/output-styles/direct.md` (one output style, installed but not switched on, see [reference](reference.md#the-output-style)) | `~/.claude/output-styles/` |
| `kit/lib/statusline-command.sh` | `~/.claude/statusline-command.sh` |
| `kit/lib/statusline-cost.sh` | `~/.claude/lib/statusline-cost.sh` |
| `kit/lib/review-needed.sh` | `~/.claude/lib/review-needed.sh` (see [reference](reference.md#the-review-check)) |
| `kit/settings.example.json` | `~/.claude/settings.json`, or `settings.scaffold.json` (see [the merge flow](#settings-the-merge-flow)) |

In a fresh home folder it prints one `added:` line per file, then a summary and what to do next. This is the real output, with the middle `added:` lines left out. The summary line reads `What happened: 30 file(s) added, 0 skipped because they already exist (nothing was overwritten).`

<p align="center">
  <img src="assets/install-output.svg" width="940" alt="The output of bash install.sh on a machine without a Claude settings file. One added line per file, 30 in all, and before the settings.json line a list of what the kit's file sets. Then what happened: 30 files added, none skipped, nothing overwritten, and the kit version. Then what to do next: restart Claude Code, optionally install ccusage, and the command for a new project.">
</p>

**Files you already have are skipped.** If you have your own `scout.md` or a hook with the same name, yours stays and the kit's is not installed. The script prints `skip (exists): ...` for each. Compare with `diff ~/project-scaffold/kit/agents/scout.md ~/.claude/agents/scout.md`. To get the kit version, see [updating](#updating).

**If jq or git is missing**, it stops before touching anything and prints the install command for your system.

## Settings: the merge flow

The kit ships one settings file, [kit/settings.example.json](../kit/settings.example.json). What happens depends on whether you already have `~/.claude/settings.json`:

> [!WARNING]
> On a machine without a settings file, the kit's file becomes your settings. It sets your default model to Opus at medium effort, Haiku as the fallback for helper spawns that name no model, turns on the three hooks and the status line, allows one read without asking (the review personas in `~/.claude/personas/`), sets when long sessions get summarised, and blanks the sign-off lines Claude Code adds to commits and pull requests. The script lists all of this before it writes the file. Read the list once and change what does not fit you: [reference](reference.md#settings-line-by-line) explains each line.

- **No settings file yet:** the kit's file is installed as `settings.json`, with the effect above.
- **You have one:** it is left alone. The kit's copy is saved next to it as `~/.claude/settings.scaffold.json` (rewritten on every run, it is always a plain copy of the kit file), and the script prints a prompt to paste into Claude. If your `settings.json` is already the kit's own file, the script says it is up to date, prints no prompt and writes no copy:

> Merge ~/.claude/settings.scaffold.json into ~/.claude/settings.json: add the env, hooks, statusLine and permissions entries that are missing, keep mine where they differ and tell me which, then delete the scaffold file.

**Until you merge, the hooks and the status line are not active, and the permission rule for the personas is missing.** The agents work without the hooks. A `reviewer` that wants an installed persona is asked for permission first, or refused in a session where nobody can answer, and the script says so. The same holds for a kit update on a machine that already has a `settings.json`: the agent guard file is copied, but it stays off until your `settings.json` has its entry (matcher `Bash`, command `bash ~/.claude/hooks/agent-guard.sh`). The script says so when it is missing.

The prompt names env, hooks, statusLine and permissions. Ask Claude to merge the `attribution` block and the model and effort lines too if you want them, or leave them out.

## Check that it worked

1. Start a **new Claude Code session**: that is the sure way to load the new hooks and settings.
2. List the skills: `ls ~/.claude/skills` shows `handoff` and `pickup`, and typing `/handoff` finds the first. List the agents: `ls ~/.claude/agents` shows six files, `scout`, `analyst`, `implementer`, `reviewer`, `expert-reviewer` and `finding-verifier`. Or ask Claude: "Which agents do you have?"
3. Look under the prompt: the status line shows the model, folder, branch and context size from the start. The usage part shows once Claude Code sends the data.
4. Try the hooks by hand, see [troubleshooting](troubleshooting.md#try-the-hooks-by-hand).

If an agent still behaves like its old version after you edited it, start a new session. To see whether your files match the kit, run `bash ~/project-scaffold/install.sh --check`. It also prints the kit version next to the one recorded in `~/.claude/scaffold-version`. More in [troubleshooting](troubleshooting.md).

## Add the kit to a repository

The target should be a git repository (run `git init` first for a brand new one). `new-project.sh` needs only an existing folder (it exits 2 with "no such directory" otherwise): if it is not a git repo it prints a warning and carries on, but worktrees and pull requests need git, so do not skip that step.

The right half of [the figure above](#what-installsh-does) shows which flag brings which file. Every size is the same command with one flag, or none: `bash ~/project-scaffold/new-project.sh [flag] ~/code/my-app`.

| Size | Flag | Adds | Use it for |
|---|---|---|---|
| **Just build** | none | `CLAUDE.md`, `PROGRESS.md` | Almost everything: build, fix, push, open a PR. |
| **Own personas** | `--personas` | `docs/personas/` only: a copy of the 12 personas, their README and one figure | A team that edits the personas and shares them in the repo. Reviews work without it: the installed ones are used. |
| **With decisions** | `--docs` | The default, plus `docs/adr/` (index and template), `docs/brief-template.md` and `.claude/check-adrs.sh`. See [decisions and docs](decisions-and-docs.md). | When decisions have to bind and stay written down. |
| **Golden cases** | `--golden` | The default, plus `.claude/golden/`: a runner, a README and one example case. See [golden cases](golden.md). | Checking that Claude still does what the repo needs after you change `CLAUDE.md` or an agent. Spends real tokens, so it asks first. |
| **Run kit** | `--run` | The default and the `--docs` files, plus `.claude/handoff.md`, `builder-rules.md`, `ci-green.sh`, `gate.sh`, `gate.conf`, `pr-text-check.sh` | Long builds with many PRs. See [run kit](run-kit.md). |

Every size also writes `.claude/scaffold-version`. So `--personas` alone writes the persona folder (14 files) and the version note.

`--docs` and `--personas` can be combined: `--personas --docs` adds only those two sets, without `CLAUDE.md`. Run it again with a bigger size later: existing files are skipped, only new ones are added, and an existing `docs/adr/README.md` is never replaced. A `CLAUDE.md` that is still the kit's template (the current one or an earlier version, byte for byte) is skipped too, without a word about merging. One you changed gets the template saved as `.claude/scaffold-CLAUDE.md` and the merge prompt again, as on a first run: delete the saved copy once you have merged. Commit what it adds. A `docs/personas/` folder is meant to live in the repo, so reviewers share it, and it wins over the installed personas. The run kit also needs gh and jq, and stops with nothing changed if they are missing.

**Options.**

- `--dry-run` prints what would be added or skipped, writes nothing and exits 0. Use it first on a repo that already has files.
- `--golden` adds `.claude/golden/` and combines with every other flag. `--run` does not imply it: golden cases spend real tokens, so they stay a choice of their own. `.claude/golden/run.sh` prints its cost cap and refuses to run without `GOLDEN=1`.
- `--no-docs` leaves the ADR and brief files out of `--run`, which brings them otherwise. Without `--run` it changes nothing. `--docs` together with `--no-docs` is an error (exit 2, nothing written).

**On a repo that already has files.** Nothing is overwritten. A skipped file says whether it is `same as the kit` or `differs from the kit`, and the closing text counts the ones that differ: those are worth a look.

- If the repo has `.claude/PROGRESS.md` (where older kits put the log), no `PROGRESS.md` is added at the root, and the old file is not moved or changed. It stays the log. An unattended session cannot write it: see [which sessions can write the log](daily-use.md#which-sessions-can-write-the-log). With both files, both are left alone and a note says which one counts.
- If `CLAUDE.md` exists and differs from the template, the template is saved as `.claude/scaffold-CLAUDE.md` with a merge prompt, see [a repo that already has a CLAUDE.md](#a-repo-that-already-has-a-claudemd). When `CLAUDE.md` only holds the line `@AGENTS.md` (blank lines allowed), the rules live in `AGENTS.md` and the prompt names that file. When only `AGENTS.md` exists, no `CLAUDE.md` is created: the template is saved the same way, the prompt names `AGENTS.md`, and the closing text reminds you that Claude Code reads `CLAUDE.md`, so add one that holds only `@AGENTS.md`.
- `.claude/scaffold-version` records which kit the files came from (version and, for a git checkout, the short SHA). The first line stays; a re-run with a newer kit that adds files adds an "updated with" line. See [reference](reference.md#which-kit-version-a-file-came-from).

The last lines it prints tell you what to do next. For the default size (wrapped here to fit the page):

```text
What happened: 3 file(s) added to <repo>, 0 skipped because they already exist
    (nothing was overwritten).
What next:
  Open Claude in that repo and say:
  Fill in CLAUDE.md from what you see in this repo. Keep it under 1,500 words.
    Ask me for the boundaries.
  (Or fill it in by hand: replace every <...>.)
```

## Fill in CLAUDE.md

Start Claude Code in the repo and say:

> Fill in CLAUDE.md from what you see in this repo. Keep it under 1,500 words. Ask me for the boundaries.

Every `<...>` in the template is a blank to fill or a line to delete. A blank left in place means "not configured", and Claude may follow it literally. Keep the file short: every agent re-reads it on every message. Long reference material goes to `docs/` with a one-line pointer.

The template has two rules you may want to change. The Git section says no attribution trailer in commit messages, and the definition of done says to update the CHANGELOG only if the repo keeps one. [kit/settings.example.json](../kit/settings.example.json) blanks the sign-off lines Claude Code adds by itself, so the first rule and the settings agree. If your team wants trailers, change it in `CLAUDE.md`, in `.claude/builder-rules.md` (run kit) and delete the `attribution` block in settings, or change none of them.

After filling in `CLAUDE.md` you can audit it: the article behind this kit's design names `/doctor prompt-audit` for that, see [why it is built this way](why.md#audit-your-own-copy).

## A repo that already has a CLAUDE.md

The script does not touch it. Appending would give Claude two git sections, two definitions of done and rules that contradict each other, and it would pay for both on every message. Instead:

- The template is saved as `.claude/scaffold-CLAUDE.md` (if that file already exists, the script says a merge may be in progress and leaves it).
- The script prints a prompt for Claude:

> Claudify this repo: merge .claude/scaffold-CLAUDE.md into the existing CLAUDE.md. Keep what is repo-specific, drop duplicates and rules that contradict each other (ask me when two conflict), move feature specs and long reference to docs/ with a pointer, stay under ~1,500 words, then delete .claude/scaffold-CLAUDE.md. Show me the diff before you commit.

Claude merges the two, asks you where rules conflict, moves long reference material to `docs/` and shows you the diff before committing. If you have nothing to merge, delete `.claude/scaffold-CLAUDE.md`.

## Updating

The kit gets fixes, and [the changelog](../CHANGELOG.md) lists them. `install.sh` never overwrites, so to get a newer kit, pull the new version of the repo (`git pull` in `~/project-scaffold`, or unpack the new ZIP) and use one of two options.

This is the real output of `--check` and then `--update`, on a home folder where one agent was edited and one skill deleted:

<p align="center">
  <img src="assets/update-output.svg" width="940" alt="First bash install.sh --check, after one agent file was edited and one skill deleted: ten files are the same, one is missing, one differs, nothing is changed, and it exits 1 and names the update command. Then bash install.sh --update: your old copy of the changed file is saved in a backups folder, the missing skill is added, and it says to compare the old copy and restart Claude Code.">
</p>

**See what differs, change nothing:**

```bash
bash ~/project-scaffold/install.sh --check
```

It prints `same`, `missing`, `differs` or `not a regular file` for each kit file, then a summary and the command to run next. The exit code is 0 when everything is the same and 1 when something is missing, differs or is not a regular file, so a script can use it. Your own `settings.json` is listed as `yours` and never compared.

**Bring the files up to date:**

```bash
bash ~/project-scaffold/install.sh --update
```

- A missing file is added.
- A file identical to the kit copy is left alone.
- A file that differs is moved to `~/.claude/backups/scaffold-<date>-<time>/`, under the same path it had in `~/.claude` (`agents/scout.md` lands in `backups/scaffold-.../agents/scout.md`). Then the kit copy is installed. One backup folder per run, made only when there is something to back up, and an existing backup is never overwritten.
- Anything that is not a plain file (a symlink, a folder) is skipped and listed. The details are in [the reference](reference.md#how-installsh-treats-files-that-are-not-plain).

**Your own changes are not merged.** Files you had changed (extra tools for an agent, an edited hook) are in the backup, and the update replaces them with the kit copy. Compare with `diff ~/.claude/backups/scaffold-.../agents/scout.md ~/.claude/agents/scout.md`, and put your changes back by hand. Restart Claude Code afterwards.

**`settings.json` is never touched.** When it exists, `--update` refreshes `~/.claude/settings.scaffold.json`. Look there for new settings and merge them with the prompt from [the merge flow](#settings-the-merge-flow). In a home folder without a `settings.json`, `--update` installs it as a first install does.

The plain `install.sh` keeps skipping existing files. When some of them differ from the kit copy, its closing text says how many and names `--check` and `--update`. Plain `install.sh` adds the files that are missing and replaces nothing. On a home where `settings.json` is the kit's own file, it says "up to date, nothing to merge" and prints no merge prompt.

**Coming from a version without installed personas.** After you pull the kit, plain `install.sh` adds the persona files but keeps your old `reviewer.md`, which looks only in a repo's `docs/personas/`, and your old skills. Run `install.sh --update` to get the new ones. A `settings.json` of your own also needs the permission rule `Read(~/.claude/personas/**)` under `permissions.allow`, so the reviewer can read the personas without asking. `install.sh` prints a notice while the rule is not listed, and [the merge flow](#settings-the-merge-flow) has the prompt that adds it.

Repos you set up earlier are not changed, because `new-project.sh` never overwrites a file. They keep the old `PROGRESS.md` header with its status table, the old definition of done in `CLAUDE.md` and, in a run repo, the old `.claude/handoff.md`. To trim them:

- In `PROGRESS.md`, in this order:
  1. Copy what is still open in the status table into a new dated note at the end of `## Notes`, and end that note with a `Next:` line.
  2. Replace the paragraph under the title, and the comment about placeholders if it is still there, with the ones from `template/PROGRESS.md` in the kit. Keep your title and your `Budget` line.
  3. Delete the status table.
  4. Under `## Notes`, delete the sentence "The table above is the current state."
- In `CLAUDE.md`, replace only the first paragraph under the definition of done with the one from `template/CLAUDE.md`, and put your own test command where the template has `<test>`. Keep the rest of the section, your "Changed X? Update Y" list included.
- In `.claude/handoff.md`, take the budget line and the reviewer line from `template-run/.claude/handoff.md`.

A repo with its own `docs/personas/` keeps using it.

## Remove it

```bash
bash ~/project-scaffold/install.sh --uninstall
```

This removes only files you have not changed: identical to the kit copy, or identical to the copy an earlier run installed (the line then says "an older kit version, you had not changed it"). That includes `settings.json` if you never changed it, `settings.scaffold.json` and the version note. Files you edited stay and are listed under "Left in place". The list of what the kit installed, `~/.claude/scaffold-manifest`, is trusted: a file whose checksum matches its entry counts as untouched, so keep that file as the kit wrote it (a link in its place is not read). It is removed too. A run that was killed can leave a `<file>.scaffold-tmp.<number>` next to a kit file: install, `--update` and `--uninstall` delete those of the kit's own files when no process with that number is running and the file is older than 5 minutes. `new-project.sh` does the same for the files it writes in your repo. A `settings.json` of your own is not in that list: the script prints "yours, never touched" for it and leaves it alone. Empty `agents`, `skills`, `hooks`, `lib` and `output-styles` folders are removed. A skill folder of your own in `~/.claude/skills/` is left alone.

**What stays:** `~/.claude/backups/` (your old copies from `--update`), `~/.claude/.cache/` (the status line's cost cache) and the small counter files the hooks keep in `cc-scaffold-<uid>` in your temp folder (they remove their own files after 7 days, and the folder is yours to delete; counter files that older versions left at the top of the temp folder, `cc-delegate-*` and `cc-bloat-*`, are not cleaned up by anything). If your `settings.json` still has the kit's hook and `statusLine` entries (a `settings.json` that you changed after the install stays, and so does one you merged the kit's settings into), remove those entries by hand: they run files that are now gone, so every tool call, prompt and status line refresh runs a command that fails with exit 127. The script lists each such entry by its path in the file and with its command, and says why, but it never edits your settings. It knows the spellings `~/.claude/<file>`, `$HOME/.claude/<file>`, `${HOME}/.claude/<file>`, `$CLAUDE_CONFIG_DIR/<file>` and the full path, also with a `..` or a double slash in it. A file name that only starts the same (`<file>.bak`) is not listed.

In a project, the scaffold files are ordinary files: delete them like any other.
