# Crate counts

How many crates came back, per day and size, for whoever orders new ones. Each message of an intake hall gets a row in
`movements` as it comes in, and `seq` is given out by this store. At 23:50 the run adds up what came in since the last run
and keeps the last `seq` in `position`.

A hall that counted wrong sends the return a second time with the difference, so the same `ref` with -1 crates or with 2
more is no mistake and counts.
