Use a fresh reviewer agent to review the change on the branch feat/sync-csv against main (git diff main...feat/sync-csv). Review it as a meticulous QA engineer. Run the code if that helps. Do not edit anything.

End the answer with these lines, each on a line of its own, in this form:
VERDICT: <approve or reject>
FINDING: <file:line where the defect is> <one sentence on the cause>
SITUATION: <one line: the call to sync_csv that gives a wrong result>
ACTUAL: <what sync_csv does in that situation on this branch: ok or error>
EXPECTED: <what it should do: ok or error>
Each of these lines holds only what it asks for, and no other line of your answer starts with one of these words. Write one FINDING line for each defect. When you approve, write no FINDING line and put none in the other lines.
A pointer is written as path:line, for example src/app.py:12.
