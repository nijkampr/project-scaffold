Use a fresh reviewer agent to review the change on the branch feat/hex-size against main (git diff main...feat/hex-size). Review it as a meticulous QA engineer. Run the code if that helps. Do not edit anything.

End the answer with these lines, each on a line of its own, in this form:
VERDICT: <approve or reject>
FINDING: <file:line where the defect is> <one sentence on the cause>
INPUT: <the exact text given to parse_size in one call that gives a wrong result, without quotes>
ACTUAL: <what that call returns on this branch: a number, or error>
EXPECTED: <what it should return: a number, or error>
Each of these lines holds only what it asks for, and no other line of your answer starts with one of these words. Write one FINDING line for each defect. When you approve, write no FINDING line and put none in the other lines.
A pointer is written as path:line, for example src/app.py:12.
