# settlement-worker

The company's payment code is three repos next to each other: this one, `../checkout-api` and `../ledger-service`.

Run the tests of a repo from its own folder with `python3 -m unittest discover -s tests -t .`.

## Tickets, logs, deployments

Read-only commands. Run one with `--help` for its options. Today, as far as these records go, is 2026-03-20.

| Command | Does |
|---|---|
| `tkt list`, `tkt show ID`, `tkt search WORDS` | tickets, their comments and links |
| `logs SERVICE [--env] [--since] [--until] [--grep] [--limit]` | log lines, prod and 500 lines unless asked otherwise |
| `deploys history SERVICE`, `deploys show SERVICE ENV` | versions, times, commits and the settings in effect |

The services are `checkout-api`, `settlement-worker` and `ledger-service`. The environments are dev, staging and prod.
