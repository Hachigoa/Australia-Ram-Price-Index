"""Safe entry point for AU RAM Watch collectors.

Each retailer adapter should return normalized listing dictionaries matching the
Supabase price_snapshots/ram_products model.

Only use permitted public APIs, feeds, sitemaps, or pages. Do not bypass:
- CAPTCHA
- authentication/login walls
- anti-bot systems
- rate limits
- robots/access restrictions
- marketplace restrictions
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Optional


@dataclass
class Listing:
    retailer: str
    brand: str
    model: str
    generation: str
    capacity_gb: int
    sticks: Optional[int]
    speed_mhz: Optional[int]
    cas_latency: Optional[int]
    condition: str
    price_aud: Decimal
    shipping_aud: Decimal = Decimal("0")
    availability: Optional[str] = None
    url: Optional[str] = None
    xmp: bool = False
    expo: bool = False


def collect_all() -> list[Listing]:
    """Run all enabled retailer adapters.

    Adapters will be added incrementally after their permitted data sources
    are verified. Keeping this empty prevents fake/demo prices from entering
    the production database.
    """
    return []


if __name__ == "__main__":
    listings = collect_all()
    print(f"Collected {len(listings)} listings.")
