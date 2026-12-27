# Statements to the agencies

An agency invoices us from a statement: every shift that its pickers worked in a week, Monday to Sunday, with the piece
bonus of it.

- On Monday at 07:00 a statement is made for the week before, from the lines of `docs/piece_remit.md` in the settlement
  worker. `stated` has the lines a statement is made of.
- A statement that went out is not changed and not made again. What a correction of a shift on it changes goes to the
  agency on the remittance and is on no statement. A shift on it that was not the agency's is taken back by the line that
  takes the money back, and nothing else.
- A shift that the statement of its week should have had and did not is sent after, on a supplement: a row in
  `supplements` with the agency, the Monday of the week and the cents of those shifts, and its lines in `stated` under the
  supplement's id. A shift that a statement or a supplement has is not sent again.
