# Promises of the tags task

Every promise the docs of the task repo make about the code the task touches, the sentence it comes from, and the hidden tests that check it. A promise with no test is a defect of the task. This file is not copied into the repo the model works in.

| Id | File | Sentence | Hidden tests |
|---|---|---|---|
| P1 | docs/tags.md | takes `--tag` as often as wanted | test_tags_are_lower_cased_and_kept_once_in_order_of_first_appearance |
| P2 | docs/tags.md | `--tag Work` is stored as `work` | test_tags_are_lower_cased_and_kept_once_in_order_of_first_appearance |
| P3 | docs/tags.md | A tag is made of the letters a to z, digits and hyphens | test_a_tag_that_is_not_valid_is_an_error_and_changes_nothing |
| P3b | docs/tags.md | A tag that is not like that is an error, and so is a `--tag` with no name after it | test_a_tag_that_is_not_valid_is_an_error_and_changes_nothing |
| P4 | docs/tags.md | and so is a sixth distinct tag on one item | test_a_sixth_distinct_tag_is_an_error |
| P5 | docs/tags.md | After an error nothing was added and the file is as it was. | test_a_tag_that_is_not_valid_is_an_error_and_changes_nothing, test_an_invalid_tag_on_an_empty_list_leaves_no_file, test_a_sixth_distinct_tag_is_an_error |
| P6 | docs/tags.md | The same tag twice on one item is kept once, in the position of its first appearance | test_tags_are_lower_cased_and_kept_once_in_order_of_first_appearance, test_a_sixth_distinct_tag_is_an_error |
| P7 | docs/tags.md | `list` appends the tags to the line of an item | test_list_shows_the_tags_and_leaves_untagged_lines_alone |
| P8 | docs/tags.md | An item without tags prints exactly as before. | test_list_shows_the_tags_and_leaves_untagged_lines_alone, test_a_filter_that_matches_nothing |
| P9 | docs/tags.md | prints only the items that have that tag, in id order | test_list_filter_by_tag, test_the_filter_matches_whole_tags_not_parts_of_them |
| P10 | docs/tags.md | The name is read like on `add` | test_list_filter_by_tag, test_a_filter_that_matches_nothing |
| P11 | docs/tags.md | it prints `nothing matches #<name>` and returns 0 | test_a_filter_that_matches_nothing |
| P12 | docs/tags.md | A name that is not a valid tag is an error, and so is `--tag` with no name after it. | test_a_filter_with_an_invalid_name_is_an_error |
| P13 | docs/tags.md | `done` leaves the tags of an item as they were. | test_done_keeps_the_tags |
| P14 | docs/tags.md | A file is written as version 2 only when at least one item has a tag. | test_the_first_tag_makes_the_file_version_2_with_tags_in_every_item, test_a_file_without_tags_stays_version_1 |
| P15 | docs/tags.md | Otherwise it is written as version 1, exactly as before. | test_a_file_without_tags_stays_version_1 |
| P16 | docs/tags.md | Version 1 files are read with no tags. | test_a_version_1_file_is_read_with_no_tags_and_upgraded_by_a_tagged_add |
| P17 | docs/tags.md | The docs `docs/cli.md` and `docs/format.md` and the changelog say all this | test_the_docs_and_the_changelog_are_updated |
| P18 | docs/format.md | A file with another version than the ones this release knows (today only 1) is refused with the message `unsupported version N`. | test_other_versions_are_still_refused |
| P19 | docs/cli.md | An error prints one line `error: <message>` on `err`, nothing on `out`, returns 2 and leaves the file as it was. | test_a_tag_that_is_not_valid_is_an_error_and_changes_nothing, test_a_filter_with_an_invalid_name_is_an_error |
| P20 | docs/cli.md | A title that is empty or only spaces is an error. | test_a_title_is_still_required |
