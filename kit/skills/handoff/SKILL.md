---
name: handoff
description: Use before the user clears the context, quits or walks away from a session, when the user says "hand off", and when the context has grown large. Leaves the repo so a fresh session can carry on, with the progress log current, a dated note that ends in "Next", and nothing uncommitted left unmentioned.
---

# Handoff

Leave the repo so that a session with none of this conversation can carry on. In the run kit, "handoff" is also the briefing file for a whole run (`.claude/handoff-<topic>.md`). This skill is the habit of leaving the repo resumable, run or no run.

1. Look at git: the branch, uncommitted changes and unpushed commits. Do not commit, stash, revert or push anything on your own. Tell the user what is uncommitted or unpushed, ask what to do with it and wait. If the answer is "commit it", you commit what the user named, then write the note. The note is one more uncommitted change, unless the user wants it committed too.
2. Name what only this session can reach, such as a background process or a worktree with unfinished work.
3. If a run handoff file exists, check it against reality: open work, who may merge, the rules it lists. Say what is out of date. Leave the file alone unless asked.
4. Write the log once, now that git has been looked at and the user has answered. Update the progress log, `.claude/PROGRESS.md`, or the `PROGRESS-<topic>.md` that a run handoff names on its Ledger line. Bring the state table up to date. Then append a dated note under "Notes": what happened, what was decided and why, what the user answered, gotchas, anything parked. Leave older notes as they are. End the note with the line `Next: <the first thing a fresh session does>`.
5. Test the result with the question from Emmz's handoff skill (emmz-dev-skills, MIT): "could a fresh session, with none of this conversation, pick this up correctly from the repo alone?" If the answer is no, fix the log, not your explanation to the user.
6. End by telling the user what to type in the next session: `/pickup`, or "Read .claude/PROGRESS.md and carry on from the newest note."
