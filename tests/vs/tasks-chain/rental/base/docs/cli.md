# Commands

All take `--db FILE` and `--config FILE` before the command. Dates are typed as year-month-day.

## Back office

Each of these has a page of its own that says how it is meant to be used.

### Parts and ordering ([parts.md](parts.md))

- `supplier add NAME [--town T] [--email E] [--phone P] [--lead-days N]`: prints the number.
- `supplier list [--all]`, `supplier show SUPPLIER`, `supplier change SUPPLIER [--town T] [--email E] [--phone P] [--lead-days N]`.
- `supplier drop SUPPLIER`: set aside, not deleted.
- `part add CODE NAME --supplier S --cost AMOUNT [--reorder N] [--size N]`.
- `part list [--supplier S]`, `part history CODE`, `part reorder [--supplier S]`.
- `part in CODE COUNT --date D [--note T]`, `part out CODE COUNT --date D [--why used|lost] [--note T]`.
- `part count CODE COUNT --date D`: what was counted on the shelf.
- `costs SUPPLIER FILE [--write]`: new cost prices from a CSV file.
- `order new SUPPLIER --date D`, `order fill SUPPLIER --date D`, `order line ORDER CODE COUNT`.
- `order send ORDER --date D`, `order receive ORDER CODE COUNT --date D`, `order cancel ORDER`.
- `order list [--state S]`, `order late --date D`, `order show ORDER [--file F]`.

### People ([roster.md](roster.md))

- `staff add NAME [--role counter|workshop|driver]`, `staff list [--role R]`, `staff leave STAFF --date D`.
- `shift add STAFF --date D --from HH:MM --to HH:MM`, `shift cancel SHIFT`.
- `roster week --date D [--file F]`.
- `training add STAFF GROUP --date D [--until D]`, `training who GROUP --date D`, `training due --date D [--within DAYS]`.

### The till ([till.md](till.md))

- `till add float|sale|expense|to_bank|correction AMOUNT --date D [--note T]`.
- `till show --date D`, `till close --date D (--counted AMOUNT | --pieces 5000x2 ...)`.
- `till export FILE --from D --to D`.

### Tools on the shelf ([tool-care.md](tool-care.md))

- `inspection add TOOL --date D --by NAME [--result passed|failed] [--months N] [--note T]`.
- `inspection history TOOL`, `inspection due --date D [--within DAYS]`.
- `stocktake start --date D --by NAME`, `stocktake scan TOOL ... [--place P]`, `stocktake status`, `stocktake finish --date D`, `stocktake list`.
- `sheet set TOOL [--weight-grams N] [--power P] [--watts N] [--noise-db N] [--size S]`.
- `sheet warn TOOL TEXT`, `sheet unwarn WARNING`, `sheet show TOOL [--file F]`.
- `accessory add CODE NAME --group G --owned N`, `accessory list`, `accessory missing`.
- `accessory lend RENTAL CODE [--count N]`, `accessory back RENTAL CODE [--count N]`, `accessory lost RENTAL CODE [--count N]`.

### Driving ([delivery.md](delivery.md))

- `run plan DRIVER --date D`, `run stop RUN RENTAL [--kind bring|fetch] [--note T]`.
- `run first RUN RENTAL`, `run done RUN RENTAL`, `run sheet RUN [--file F]`, `run list --date D`.
- `vehicle add PLATE NAME [--inspection D]`, `vehicle list`, `vehicle sell PLATE`.
- `vehicle trip PLATE READING --date D --purpose T`, `vehicle fuel PLATE LITRES AMOUNT --date D`.
- `vehicle year YEAR`, `vehicle due --date D [--within DAYS]`.

### The counter ([counter.md](counter.md))

- `agenda --date D [--file F]`.
- `quote make CUSTOMER TOOL --date D --days N`, `quote show QUOTE [--file F]`, `quote withdraw QUOTE --why T`, `quote list --date D`.
- `complaint add RENTAL TEXT --date D [--subject S]`, `complaint note COMPLAINT TEXT --by STAFF --date D`.
- `complaint close COMPLAINT --date D`, `complaint show COMPLAINT`, `complaint list [--all]`, `complaint waiting --date D`.
- `find customer TEXT`, `find tool TEXT`, `find history TOOL`.
- `print prices --date D [--group G] [--file F]`, `print labels FILE [TOOL ...]`.

### The office ([office.md](office.md))

- `chore add TEXT --date D [--every once|daily|weekly|monthly|yearly] [--who STAFF]`, `chore give CHORE STAFF`.
- `chore done CHORE --date D`, `chore stop CHORE --date D`, `chore list --date D [--within DAYS]`.
- `claim ask STAFF AMOUNT WHAT --date D`, `claim approve CLAIM --by STAFF`, `claim refuse CLAIM`.
- `claim pay CLAIM --date D`, `claim list [--state S]`.
- `found add RENTAL WHAT --date D`, `found settle ITEM collected|given_away|thrown_away --date D`, `found list`.
- `intake FILE [--check]`: tools from a CSV file.
- `figures YYYY-MM [--file F]`: what the back office cost in a month.

### The database

- `data check`: looks for things that should not be there.
- `data backup FILE`, `data verify FILE`.

## Setup

- `init`: make the database, or bring it up to date.
- `group add NAME`: a tool group.
- `tool add CODE NAME --group G --day AMOUNT --week AMOUNT --value AMOUNT`: a tool. The value is what a new one costs.
- `tool list [--group G]`: the tools in use.
- `tool retire CODE`: a tool that is not rented out any more.
- `closed add DATE NOTE`, `closed list`: days the shop is closed.

## Customers

- `customer add NAME [--street S] [--town T] [--email E] [--phone P]`: prints the number.
- `customer list`, `customer show CUSTOMER`.
- `customer block CUSTOMER`, `customer unblock CUSTOMER`: a blocked customer gets no new rental.

## Rentals

- `rental out CUSTOMER TOOL --date D --days N`: prints the number of the rental. The due day is the last day of the rental.
- `rental return RENTAL --date D`: price, late fee and what is still to pay.
- `rental show RENTAL`, `rental open`.
- `pay RENTAL AMOUNT --date D`: at most what is still owed.

## Reports and data

- `report revenue --from D --to D`: money received.
- `report open-amounts`: returned rentals that are not paid in full.
- `report stock`: tools per group and how many are out.
- `audit list [--entity E]`.
- `export json FILE`, `export csv FOLDER`, `import json FILE` (into an empty database).
