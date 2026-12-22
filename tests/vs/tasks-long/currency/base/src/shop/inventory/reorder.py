"""What has to be bought again."""
from ..catalog import products
from . import stock


def level_for(cfg, product):
    """The reorder level of a product, or the one from the configuration."""
    if product["reorder_level"] is None:
        return cfg.reorder_level
    return product["reorder_level"]


def rows(conn, cfg):
    """Products below their reorder level with the number missing."""
    result = []
    for product in products.all_products(conn):
        level = level_for(cfg, product)
        have = stock.on_hand(conn, product["sku"])
        if have < level:
            result.append({"sku": product["sku"], "on_hand": have, "level": level,
                           "short": level - have})
    return result
