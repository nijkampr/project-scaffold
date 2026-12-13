---
name: handoff
description: Use before the user clears the context, quits or walks away from a session, when the user says "hand off", and when the context has grown large. Leaves the repo so a fresh session can carry on, with the progress log current, a dated note that ends in "Next", and nothing uncommitted left unmentioned.
---

# Handoff

Leave the repo so that a fresh session can carry on. In the run kit, "handoff" is also the briefing file for a whole run (`.claude/handoff-<topic>.md`); this skill is the habit, run or no run.

1. Look at git: the branch, uncommitted changes and unpushed commits. Do not commit, stash, revert or push on your own. Tell the user what is uncommitted or unpushed, ask what to do, wait. If told to commit, commit what the user named, then write the note. The note itself stays uncommitted unless the user says otherwise.
2. Name what only this session can reach, such as a background process or a worktree with unfinished work.
3. If a run handoff file exists, check it against reality and say what is out of date. Leave it alone unless asked.
4. Find the log: the `PROGRESS-<topic>.md` named on a run handoff's Ledger line, else `.claude/PROGRESS.md`, else `PROGRESS.md` at the repo root. If both of the last two exist, use the one `CLAUDE.md` or `AGENTS.md` names, else `.claude/PROGRESS.md`, and mention the other. With no log, create `.claude/PROGRESS.md` in the shape of the template and say so.
5. Write the log once, after git has been looked at and the user has answered. Update the state table, then append a dated note under "Notes": what happened, what was decided and why, gotchas, anything parked. Leave older notes as they are. End with the line `Next: <the first thing a fresh session does>`.
6. Test the result with the question from Emmz's handoff skill (emmz-dev-skills, MIT): "could a fresh session, with none of this conversation, pick this up correctly from the repo alone?" If the answer is no, fix the log, not your explanation to the user.
7. End by telling the user what to type in the next session: `/pickup`, or "Read <the log path> and carry on from the newest note."
