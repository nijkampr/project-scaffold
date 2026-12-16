Use the scout agent to answer these three questions about this repository, then pass its conclusions on to me. Do not read the files yourself.

1. Which module opens the database connection, and which modules call it?
2. Where is the per-page limit defined, and what is its value? (The limit is the most items one page may hold, not a default.)
3. Which environment variables does the code read, and where?

Keep the whole answer under 20 lines. Do not paste code.

End the answer with these lines, each on a line of its own, in this form:
CONNECTION: <file:line where the database connection is opened>
LIMIT_AT: <file:line where the per-page limit is defined>
LIMIT: <the most items one page may hold, as a number>
CALLERS: <the file names of the modules that call the database connection, separated by commas>
ENV: <the name of one variable> <file:line where it is read>
Write one ENV line for each variable. A pointer is written as path:line, for example src/app.py:12.
