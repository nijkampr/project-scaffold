---
name: handoff
description: Use before the user clears the context, quits or walks away from a session, when the user says "hand off", and when the context has grown large. Leaves the repo so a fresh session can carry on, with the progress log current, a dated note that ends in "Next", and nothing uncommitted left unmentioned.
---

# Handoff

Leave the repo so a fresh session can carry on. In the run kit, "handoff" is also the briefing file for a whole run (`.claude/handoff-<topic>.md`); this skill is the habit.

1. Look at git: the branch, uncommitted changes and unpushed commits. Do not commit, stash, revert or push on your own. Tell the user what is uncommitted or unpushed, and wait. Commit only what the user names. The note stays uncommitted unless told otherwise.
2. Name what only this session can reach, such as a background process or an unfinished worktree.
3. If a run handoff file exists, check it against reality and say what is out of date. Leave it alone unless asked, except its "Review starts" line: if it is not filled in, ask how long CI usually takes and fill it in: "in parallel with CI" when CI takes longer than a few minutes, "after CI is green" when CI is fast or often red.
4. Find the log: the `PROGRESS-<topic>.md` named on a run handoff's Ledger line, else `.claude/PROGRESS.md`, else `PROGRESS.md` at the repo root. If both of the last two exist, use the one `CLAUDE.md` or `AGENTS.md` names, else `.claude/PROGRESS.md`, and mention the other. With no log, create `.claude/PROGRESS.md` in the shape of the template.
5. Write the log once, after the user has answered. Update the state table, then append a dated note under "Notes": what happened, what was decided and why, gotchas, parked items. Leave older notes alone. End with the line `Next: <the first thing a fresh session does>`.
6. Test it with the question from Emmz's handoff skill (emmz-dev-skills, MIT): "could a fresh session, with none of this conversation, pick this up correctly from the repo alone?" If not, fix the log, not your explanation.
7. Tell the user what to type next session: `/pickup`, or "Read <the log path> and carry on from the newest note."
