"""Tax on the fee of the platform. The merchant's own sales are the merchant's business."""

#+ 2025-06-16 tax: the rate on the fee per market
RATES = {"nl": 2100, "be": 2100, "de": 1900, "fr": 2000, "es": 2100, "it": 2200}


def on_fee(fee_minor, market):
    rate = RATES.get(market, 2100)
    return (fee_minor * rate + 5000) // 10000
#-

#+ 2025-09-29 tax: reverse charge for a business in another market
def reverse_charged(merchant_market, company_market, has_tax_number):
    return has_tax_number and merchant_market != company_market
#-

#+ 2025-12-17 tax: the lines of the tax on a fee
def lines(fee_minor, market, charged_back):
    amount = 0 if charged_back else on_fee(fee_minor, market)
    return [] if not amount else [("fee:platform", amount), ("tax:" + market, -amount)]
#-
