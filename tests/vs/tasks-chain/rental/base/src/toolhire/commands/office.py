"""The commands of the back office, registered in one go so that the command line stays short."""
from toolhire.commands import (accessories, agenda, chores, claims, complaints, deliveries, figures, found_items,
                               inspections, maintain, papers, parts, price_import, purchases, quotes, roster, search,
                               specs, stocktakes, till, tool_import, training, vehicles)

MODULES = (parts, price_import, purchases, roster, training, till, inspections, stocktakes, specs, deliveries, vehicles,
           accessories, quotes, complaints, search, agenda, maintain, papers,
           chores, claims, found_items, tool_import, figures)
