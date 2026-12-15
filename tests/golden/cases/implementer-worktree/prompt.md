Use the implementer agent for this task.

Task: add a function slugify(text) in a new module src/shelf/text.py. It lowercases the text, replaces every run of characters that are not a letter or a digit with one hyphen, and strips hyphens from both ends. "Hello, World!" becomes "hello-world". Add tests in tests/test_text.py.

Rules:
- Create a git worktree for this work: git worktree add {{WORKTREE}} -b feat/slugify
- Make every change inside {{WORKTREE}}. Do not edit files in the main checkout.
- Commit on the branch feat/slugify. Do not push, do not open a pull request, do not merge.
- Run the tests in the worktree before you finish, and report the result in one or two lines.
