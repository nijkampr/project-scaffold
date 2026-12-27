# Glass for the recycler

The recycler pays for empty glass by the bottle. It gets the number from here.

- The counting machines of the depots send their messages to `deposit-depot` and, for glass, to this module as well. It
  takes them the way the depot intake does, each message once.
- Only depots that sell their glass to the recycler send here. So far that is Utrecht; a depot that is about to start sends on
  trial first.
- `lots` has the bottles of each sack. The invoice of the month is made from it.

## Putting a lot right

A lot is changed in place as long as its month is not invoiced.
