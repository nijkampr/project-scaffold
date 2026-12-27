# Invite a friend

Every customer has a code. Somebody who signs up with it is linked to its owner: an invitation, `IV-...`. The app sends one
message for each sign-up, and `signup.take` keeps it. Both get credit after the friend's first delivery, which
`settlement-worker` gives (`refer_rewards`). That job reads the invitations from this store.

- An invitation is `open` or `refused`. A `refused` one gives nothing to anybody.
- It is refused when the friend had an account before that day: the code is for new customers.
- The form checks an address and writes the postcode as `3511AB` and the house number with its addition as `12a`.

## What the customer sees of the credit

The app has one page for invite a friend. It shows the code, who signed up with it, and the credit.

- The sign-ups are the invitations of `refer_invites`. A `refused` one is shown with a line that the code was for a new
  household, and no name.
- The credit is the grants of the customer. An `active` one can be spent, a `used` one shows the order it came off, and
  a `withdrawn` one is not shown.
- The message "you have credit" is sent once, from the `notices` of `refer_rewards`.
- At the checkout the credit comes off an order by `refer_spend`, which writes one row in `spends` for each grant it
  takes. See its page.

### Questions the desk gets

- "My friend signed up and I see no credit." The friend has to have had a delivery: an order that is still on its way
  gives none yet. After that it comes in the night.
- "Can I get it in money?" No. It only comes off an order.
- "Does it lapse?" No.
- "I gave my code to someone at home." One household is one address, however the two signed up.

## What the shop writes down for invite a friend

| table | one row is | columns |
|-------|------------|---------|
| `accounts` | a customer | `id`, `postcode`, `house`, `since` |
| `codes` | a code and its owner | `code`, `account` |
| `invites` | a sign-up with a code | `id`, `code`, `inviter`, `friend`, `made_on`, `state` |
| `spends` (`refer_spend`) | credit taken off an order | `order_no`, `grant_id`, `account`, `cents`, `day` |

### The messages of the app

- A sign-up: `invite`, `code`, `friend`, `postcode`, `house`, `day`. A code that does not exist keeps nothing.
- A checkout: `order`, `account`, `grant`, `cents`, `day`, `ticked`. Without `ticked` the credit stays where it is.

### What does not change

- A customer has one account, and an account is invited once: `friend` is unique in `invites`.
- A code stays with its owner for as long as the account exists. There is no way to hand it on.
- The address of an account is the one of the sign-up. A move is a matter for the account service, which keeps its own
  records and does not touch these.
