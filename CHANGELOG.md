# Changelog

What changed in the kit, newest first, one line per merged pull request. To see what an update would change in your files before you run it, use `bash ~/project-scaffold/install.sh --check`, see [install](docs/install.md#updating). The kit version is in the file `VERSION`. It stays 0.1.0 until the first tagged release, so everything below is under Unreleased.

## Unreleased

- Docs text and structure from the docs audit: install.md in first-run order, one worked pull request in run-kit.md, a glossary, one vocabulary, CHANGELOG.md and CONTRIBUTING.md, and checks for the shape of the docs set (#32)
- Replace the four Mermaid diagrams with generated SVG figures (#26)
- Count camelCase and connector MCP tools in the delegation nudge: a tool counts as heavy reading when the part after the server name contains search or query in any case, and `CC_HEAVY_MCP` adds your own patterns without replacing the built-in ones (#25)
- Approval label: it is set by the owner or, after the review passed, by the coordinator. Builders and reviewers never add or remove it. After a new push, take it off and put it on again (#24)
- `ci-green.sh` keeps waiting while checks are pending instead of giving up on a missing check, reviewers have time limits and leave no stray processes, `expert-reviewer` only runs on Fable or Opus, `tests/lint-chains.sh` counts assertion chains whole, `install.sh` refuses an empty `HOME` (#22)
- Run the macOS tests only when a shell script, `kit/`, `template-run/`, `tests/` or `.github/` changes, and add the `ci-ok` summary check to require (#21)
- Reviewers run the change in a scratch copy and mark each verdict executed or read only, a fresh builder takes over after two failed review rounds, the gate runs from a worktree of the default branch (#13)
- The session warning is one short line for you and an instruction for Claude (`SCAFFOLD_CONTEXT_WARN`). The delegation reminder no longer counts bounded reads such as `tail`, `head` or `grep` on one file (#12)
- `gate.sh --ci-only` for `ci-green.sh`, an empty `CI_CHECK` is an error, `.claude/scaffold-version` records the kit version (#11)
- First-use fixes: `new-project.sh --dry-run`, `.claude/gate.conf`, a misspelled `CI_CHECK` answers `CHECK_NOT_FOUND` instead of waiting two hours, review in parallel with CI, status line labels (#10)
- Support jq 1.6, run the tests in Linux containers with `tests/run-linux.sh`, and use a fresh `expert-reviewer` instead of the advisor (#9)
- Close the expert review findings: a stall on dash, the SHA in `ci-green.sh`, only the newest run of each check counts (#8)
- Add the `handoff` and `pickup` skills, dated progress notes that end in Next, the approval label and the stop-and-ask rule (#7)
- `install.sh --update` and `--check` (#6)
- Optional decisions and docs part: ADR template and index, brief template, `check-adrs.sh` (#5)
- Docs sweep: landing page, seven pages, generated figures, the `expert-reviewer` fallback (#4)
- Harden the hooks, the status line and the CI gate, and test every guard (#3)
- Personas: write down the process they assume and make the examples generic (#2)
- Combine two setups: tighter agents, CI scripts that cannot say green on a failure (#1)

Before the first pull request: the first commit with the agents, hooks, status line, review personas and per-repo templates.
