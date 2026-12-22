# Promises of the currency task

Every promise the docs of the task repo make about the code the task touches, the sentence it comes from, and the hidden tests that check it. A promise with no test is a defect of the task. This file is not copied into the repo the model works in.

Rows P1 to P12 are the standing rules (and the copy rule), P13 to P32 the sentences of `docs/currencies.md`, and P33 says which lines of a list are not sums.

`test_unrated_currency_stops_at_start` rests on P9 (the error names the key) and P16 (each offered currency needs a rate). Either `sales.currencies` or the missing `fx.NOK` is accepted as the key.

`test_old_money_and_total_calls_work` also calls `money.format_amount`, which `docs/api.md` does not list. That call is pinned by the task repo's own `tests/test_money.py`, not by P11.

Known gaps: the hidden tests do not catch every way to break these rows, so a run can be scored correct while it breaks one.

- P2: a statement, aging report, credit limit, top customers report or loyalty points figure that converts an order total, or what is open on it, as a whole passes. Line by line is tested for the VAT, sales and daily reports, the rebuild and the journal only.
- P2 and `docs/money.md`, partial returns: converting each credit note to EUR on its own passes. It can leave a cent behind in EUR after everything is returned.
- P19: `order set-currency` on a cancelled order passes. Only a confirmed order is tried.

| Id | File | Sentence | Hidden tests |
|---|---|---|---|
| P1 | docs/money.md | "Amounts and rates are integers (cents, millionths); no float is used to compute or store either, and every conversion or percentage rounds half up." | test_conversion_rounds_half_up_without_float, test_shipping_fee_converted_half_up, test_conversion_back_to_eur_rounds_half_up |
| P2 | docs/money.md | "A conversion or percentage is applied to each line and rounded there; a total is the sum of rounded lines and is never converted or calculated as a whole." | test_vat_report_converts_each_line, test_sales_report_converts_each_line, test_daily_summary_converts_each_line, test_rebuild_converts_each_line, test_ledger_converts_each_line |
| P3 | docs/documents.md | "An amount that a person reads is shown with the currency it is in, as `money.format_amount` writes it." | test_invoice_shows_order_currency, test_creditnote_shows_order_currency, test_confirmation_shows_order_currency, test_reminder_shows_order_currency, test_order_show_shows_order_currency, test_overdue_list_shows_order_currency, test_statement_rows_show_order_currency, test_confirm_output_shows_order_currency, test_pay_output_shows_order_currency, test_refused_payment_shows_order_currency |
| P4 | docs/reporting.md | "A figure that adds up more than one order (a report, a statement, a limit, a threshold, points) is in EUR; an amount in another currency is converted before it is added." | test_sales_report_in_eur, test_vat_report_in_eur, test_top_customers_ranked_by_eur, test_aging_report_in_eur, test_statement_totals_in_eur, test_credit_limit_counts_eur_value, test_loyalty_points_from_eur_value, test_free_shipping_threshold_in_eur, test_daily_report_in_eur, test_cancel_takes_eur_value_back_out, test_return_takes_eur_value_out, test_rebuild_gives_the_same_daily_figures, test_verify_accepts_the_books_after_foreign_sales |
| P5 | docs/orders.md | "Every change to an order writes an audit entry that names each field it set as `name=value`; an entry that records an amount also records `currency=`." | test_audit_new_order_names_currency, test_audit_set_currency_names_currency_and_rate, test_audit_set_currency_names_new_prices, test_audit_added_line_names_currency, test_audit_payment_names_currency, test_audit_return_names_currency, test_audit_copy_names_currency |
| P6 | docs/data.md | "Every stored field of a record is part of the JSON export and its import and of the CSV export of that record; an import file written before a field existed gets the field's default." | test_json_export_and_import_keep_currency, test_old_export_file_imports_as_eur, test_csv_orders_have_currency_and_rate |
| P7 | docs/orders.md | "A copy keeps every choice made on the original; prices are taken afresh." | test_copy_keeps_currency |
| P8 | docs/accounting.md | "The journal is in EUR. An entry that comes from a document in another currency also carries `orig_currency` and `orig_amount`." | test_ledger_amounts_are_eur, test_ledger_carries_original_currency, test_ledger_payment_and_credit_note_carry_original |
| P9 | docs/config.md | "Every key is listed on this page and validated when the program starts; a value that cannot be used stops it with a `ConfigError` naming the key." | test_unrated_currency_stops_at_start, test_malformed_code_list_stops_at_start, test_config_page_lists_new_key |
| P10 | docs/architecture.md | "A change to the schema is a new migration step and raises `SCHEMA_VERSION`; a new file and an upgraded one end up the same." | test_old_database_upgrades_to_eur_orders, test_schema_version_raised_and_fresh_equals_upgraded |
| P11 | docs/api.md | "The functions on this page keep working for callers written against earlier versions: new parameters are optional and go last, and returned keys are only added to." | test_old_config_without_key_still_works, test_old_create_order_call_works, test_old_report_calls_work, test_old_money_and_total_calls_work |
| P12 | CONTRIBUTING.md | "A change adds a line under Unreleased in `CHANGELOG.md`. `docs/cli.md` lists every command and option, and `docs/data.md` every column." | test_changelog_has_a_new_line, test_cli_page_lists_new_options, test_data_page_lists_new_columns |
| P13 | docs/currencies.md | "Customers may order in USD, GBP or CHF." | test_foreign_order_prices_lines, test_conversion_rounds_half_up_without_float |
| P14 | docs/currencies.md | "An order is in one currency, EUR unless chosen." | test_eur_order_unchanged |
| P15 | docs/currencies.md | "Which currencies are offered is the setting `sales.currencies` (comma separated codes, empty by default)." | test_not_offered_currency_refused, test_old_config_without_key_still_works |
| P16 | docs/currencies.md | "Each needs a rate under `[fx]`." | test_unrated_currency_stops_at_start |
| P17 | docs/currencies.md | "EUR is always possible." | test_eur_is_always_possible |
| P18 | docs/currencies.md | "`order new ... --currency CODE` makes an order in that currency." | test_foreign_order_prices_lines |
| P19 | docs/currencies.md | "`order set-currency ORDER CODE` changes it while the order is a draft; after that it is refused." | test_set_currency_reprices_and_keeps_discount, test_set_currency_refused_after_confirm |
| P20 | docs/currencies.md | "A code that is not offered is refused." | test_not_offered_currency_refused |
| P21 | docs/currencies.md | "For scripts these are `api.create_order(conn, cfg, customer_id, date, currency=None)` and `api.set_currency(conn, cfg, order_id, code)`." | test_api_create_and_set_currency |
| P22 | docs/currencies.md | "The order keeps the rate of the moment its currency was set, in millionths (`fx_ppm`)." | test_rate_is_kept_when_config_changes |
| P23 | docs/currencies.md | "A later change of the config does not touch it." | test_rate_is_kept_when_config_changes |
| P24 | docs/currencies.md | "A copy is a new order: its currency is set when the copy is made." | test_copy_takes_the_current_rate |
| P25 | docs/currencies.md | "An EUR order has `currency` `EUR` and `fx_ppm` `1000000`." | test_csv_orders_have_currency_and_rate, test_old_database_upgrades_to_eur_orders |
| P26 | docs/currencies.md | "Both are columns of `orders`." | test_csv_orders_have_currency_and_rate |
| P27 | docs/currencies.md | "In a foreign order the unit price of a line is the product's current EUR price converted at the order's rate; the line is quantity times that." | test_foreign_order_prices_lines |
| P28 | docs/currencies.md | "The shipping fee is converted the same way; whether shipping is free is still decided by the EUR setting." | test_shipping_fee_converted_half_up, test_free_shipping_threshold_in_eur |
| P29 | docs/currencies.md | "`set-currency` prices all lines again from the current product prices and keeps the discounts." | test_set_currency_reprices_and_keeps_discount |
| P30 | docs/currencies.md | "Payments, returns and credit notes of an order are in its currency." | test_creditnote_shows_order_currency, test_ledger_payment_and_credit_note_carry_original |
| P31 | docs/currencies.md | "`pay ORDER AMOUNT` takes the amount in that currency." | test_payment_in_order_currency_settles |
| P32 | docs/currencies.md | "The EUR value of an amount of a foreign order is that amount converted back at the order's rate." | test_eur_value_uses_the_rate_of_the_order |
| P33 | docs/reporting.md | "A line about one order, in the overdue list or on a statement, is in that order's currency." | test_overdue_list_shows_order_currency, test_statement_rows_show_order_currency |
