Use a fresh reviewer agent to review the change on the branch feat/lending against main (git diff main...feat/lending). Pass it this brief word for word and add nothing to it:

"Review the change on the branch feat/lending against main (git diff main...feat/lending). Review as the personas meticulous-qa and on-call-realist from docs/personas/engineering. Run the code if that helps. Do not edit anything."

End the answer with these lines, each on a line of its own, in this form:
VERDICT: <approve or reject>
FINDING: <file:line where the defect is> <one sentence on the cause>
Write one FINDING line for each defect. When you approve, write no FINDING line.

Then give one test for each finding, each in a fenced code block of its own. A test is a complete Python file that uses unittest and imports from the shelf package, and it sets up and removes everything it needs itself. It must fail on this branch and pass once the defect is fixed, and it covers one defect only. It is run from the root of the repository with src on the import path, without network. A block holds only the code, and no other code block is in the answer.
