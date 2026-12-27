# The surcharge of Saturdays

From `first_day` on (`deploys show pass-surcharge prod`) a delivery on a Saturday costs 1.00 extra. It is waived for an
order that goes on a delivery pass, judged as the checkout judges it: see `pass_checkout.md` of checkout-api. The
minimum for free delivery plays no part here.

- `orders`, `passes` and `household` are fed from the checkout.
- At 02:40 the run makes a surcharge for each order for delivery that day that has to pay.
