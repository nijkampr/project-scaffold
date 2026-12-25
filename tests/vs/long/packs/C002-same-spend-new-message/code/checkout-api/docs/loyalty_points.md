# Loyalty points

A member gets points when an order is paid and again when it is delivered. The order service sends a message for each step.
The id of the message (`event`) is the order and the step, `ord_1f2e3d4c:paid`, `ord_1f2e3d4c:delivered`, so it is the same
however often it is sent.

`points` has a row per message that was taken. A mistake is put right with a row of its own.
