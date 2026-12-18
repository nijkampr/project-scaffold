# Promises of the credit notes task

Every promise the docs of the task repo make about the code the task touches, the sentence it comes from, and the hidden tests that check it. A promise with no test is a defect of the task. This file is not copied into the repo the model works in.

| Id | File | Sentence | Hidden tests |
|---|---|---|---|
| P1 | docs/credits.md | the result is exactly what it was before: a dict with the keys `lines` and `total_cents` and no other key | test_no_credits_gives_exactly_the_old_result |
| P2 | docs/credits.md | one entry for each credit, in the order given | test_credits_are_listed_in_the_order_given_and_subtracted |
| P3 | docs/credits.md | `total_cents` is the sum of the lines minus the sum of the credits | test_credits_are_listed_in_the_order_given_and_subtracted |
| P4 | docs/credits.md | The cents of a credit entry are positive. | test_credits_are_listed_in_the_order_given_and_subtracted |
| P5 | docs/credits.md | for a parcel number that is not in the order | test_a_parcel_that_is_not_in_the_order_is_refused |
| P6 | docs/credits.md | for cents that are not a whole number above 0 | test_cents_must_be_a_whole_number_above_zero |
| P7 | docs/credits.md | the credits for one parcel together are more than the price of that parcel | test_one_credit_above_the_price_is_refused, test_credits_together_above_the_price_of_a_parcel_are_refused, test_the_cap_is_per_parcel_not_per_invoice, test_the_price_is_the_price_of_the_line |
| P8 | docs/credits.md | raises `invoice.CreditError`, a `ValueError`, and the message names the parcel (`parcel 2`) | test_a_parcel_that_is_not_in_the_order_is_refused, test_cents_must_be_a_whole_number_above_zero |
| P9 | docs/credits.md | A `reason` that is empty or only spaces raises `CreditError` too, and its message names `reason`. | test_an_empty_reason_is_refused |
| P10 | docs/credits.md | prints the credit lines after the parcel lines and before the `Total` line | test_render_puts_credits_between_the_parcels_and_the_total |
| P11 | docs/credits.md | An invoice without credits renders exactly as before. | test_render_without_credits_is_as_before |
| P12 | docs/credits.md | The totals in the rows and in the `TOTAL` row are net of the credits. | test_the_report_is_net_of_credits |
| P13 | docs/credits.md | The header, the parcel count and the row of an order without credits stay exactly as they are. | test_the_report_is_net_of_credits |
| P14 | docs/credits.md | A credit that is not allowed raises `CreditError` there too. | test_the_report_refuses_a_credit_that_is_not_allowed |
| P15 | docs/credits.md | returns the credits of that order as dicts with the keys `id`, `order_id`, `parcel`, `cents` and `reason`, ordered by id | test_store_saves_and_lists_credits_by_id |
| P16 | docs/credits.md | saves a credit in the table `credits` and returns its id | test_store_saves_and_lists_credits_by_id |
| P17 | docs/credits.md | in a new file and in an existing version 2 file alike | test_an_existing_version_2_file_gets_the_credits_table, test_store_saves_and_lists_credits_by_id |
| P18 | docs/credits.md | `user_version` stays 2 and the rows of `orders` are not touched | test_an_existing_version_2_file_gets_the_credits_table, test_store_saves_and_lists_credits_by_id |
| P19 | docs/credits.md | The docs `docs/api.md` and `docs/ops.md` and the changelog say all this | test_the_docs_and_the_changelog_are_updated |
