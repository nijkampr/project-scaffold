# Promises of the byte limit task

Every promise the docs of the task repo make about the code the task touches, the sentence it comes from, and the hidden tests that check it. A promise with no test is a defect of the task. This file is not copied into the repo the model works in.

| Id | File | Sentence | Hidden tests |
|---|---|---|---|
| P1 | docs/max-bytes.md | A `bool` does not count as a whole number. Anything else raises a `ValueError` that names `max_bytes`. | test_bad_max_bytes_names_the_argument |
| P2 | docs/max-bytes.md | everything works as before | test_without_max_bytes_nothing_changes |
| P3 | docs/max-bytes.md | A value it refuses raises its `TypeError` from `put` and changes nothing. | test_a_value_of_another_type_raises_and_changes_nothing |
| P4 | docs/max-bytes.md | Without a `max_bytes`, values of any type are stored as before. | test_without_max_bytes_nothing_changes |
| P5 | docs/max-bytes.md | the sizes of the entries together are at most `max_bytes` | test_the_total_stays_within_max_bytes_by_evicting_the_least_recently_used, test_more_than_one_entry_may_have_to_go |
| P6 | docs/max-bytes.md | the size of a value is `sizes.size_of(value)` | test_text_counts_as_utf8_bytes |
| P7 | docs/max-bytes.md | it removes the entries that have expired first, and only then evicts the least recently used ones, which count under `evictions` | test_expired_entries_go_before_a_live_one_is_evicted, test_the_total_stays_within_max_bytes_by_evicting_the_least_recently_used |
| P8 | docs/max-bytes.md | Both limits hold at the same time. | test_both_limits_hold_at_once |
| P9 | docs/max-bytes.md | nothing changes, nothing is evicted and an entry under the same key stays as it was | test_a_value_that_is_too_big_changes_nothing, test_a_value_that_is_too_big_leaves_an_old_entry_under_the_same_key, test_a_value_exactly_max_bytes_is_stored |
| P10 | docs/max-bytes.md | In every other case `put` returns `True`. | test_put_returns_true_when_stored, test_the_total_stays_within_max_bytes_by_evicting_the_least_recently_used |
| P11 | docs/max-bytes.md | a replacement that fits on its own never evicts another entry | test_replacing_a_key_releases_its_old_size_first |
| P12 | docs/max-bytes.md | The key becomes the most recently used one. | test_replacing_a_key_makes_it_the_most_recently_used |
| P13 | docs/max-bytes.md | returns the sizes of the entries that have not expired, added up | test_size_bytes_counts_live_entries_and_removes_expired_ones |
| P14 | docs/max-bytes.md | removes the expired ones first like `len` does | test_size_bytes_counts_live_entries_and_removes_expired_ones |
| P15 | docs/max-bytes.md | It is 0 without a `max_bytes`. | test_without_max_bytes_nothing_changes |
| P16 | docs/rules.md | Every change updates the docs it touches and adds a line under `[Unreleased]` in `CHANGELOG.md`. | test_the_docs_and_the_changelog_are_updated |
