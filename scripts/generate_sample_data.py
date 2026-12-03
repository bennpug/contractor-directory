"""Generate data/sample_contractors.xlsx: 100 fictional New York renovation contractors.

All names, phone numbers (555 exchange) and websites (.example) are made up.
Run: python scripts/generate_sample_data.py
"""
import random
from pathlib import Path

from openpyxl import Workbook

random.seed(2029)

CATEGORIES = {
    "Roofing": ["roof replacement", "storm damage repair", "gutter installation", "skylights"],
    "Kitchen Remodeling": ["custom cabinetry", "countertop installation", "full kitchen remodels", "backsplashes"],
    "Bathroom Remodeling": ["walk-in showers", "tile work", "vanity installation", "accessible bathrooms"],
    "Electrical": ["panel upgrades", "EV charger installation", "rewiring older homes", "lighting design"],
    "Plumbing": ["water heater replacement", "repiping", "leak detection", "fixture installation"],
    "HVAC": ["heat pump installation", "ductless mini-splits", "furnace replacement", "AC tune-ups"],
    "Flooring": ["hardwood refinishing", "luxury vinyl plank", "tile flooring", "carpet installation"],
    "Painting": ["interior painting", "exterior painting", "cabinet refinishing", "deck staining"],
    "Masonry": ["brick repointing", "stone patios", "chimney repair", "retaining walls"],
    "Landscaping": ["hardscaping", "lawn installation", "outdoor lighting", "irrigation systems"],
    "General Contracting": ["home additions", "basement finishing", "whole-house renovations", "dormers"],
    "Windows & Doors": ["window replacement", "entry doors", "sliding patio doors", "storm windows"],
}

REGIONS = {
    "Long Island": (["Suffolk", "Nassau"], ["Hauppauge", "Commack", "Smithtown", "Huntington", "Babylon",
                                            "Patchogue", "Garden City", "Mineola", "Massapequa", "Hicksville"], "631"),
    "NYC": (["Kings", "Queens", "New York", "Bronx", "Richmond"], ["Brooklyn", "Astoria", "Flushing",
                                                                   "Bronx", "Staten Island", "Manhattan"], "718"),
    "Hudson Valley": (["Westchester", "Rockland", "Orange", "Dutchess", "Putnam"], ["White Plains", "Yonkers",
                                                                                   "New City", "Newburgh",
                                                                                   "Poughkeepsie", "Carmel"], "914"),
    "Capital Region": (["Albany", "Saratoga", "Schenectady", "Rensselaer"], ["Albany", "Saratoga Springs",
                                                                            "Schenectady", "Troy"], "518"),
}

FIRST = ["North Shore", "Harbor", "Empire", "Hudson", "Keystone", "Bayview", "Summit", "Ironwood", "Maple Ridge",
         "Brightline", "Granite State", "Silverleaf", "Lighthouse", "Riverbend", "Oak Hollow", "Stonegate",
         "Pinecrest", "Bluewater", "Redbrick", "Cornerstone", "Evergreen", "Fairway", "Highland", "Liberty",
         "Main Street", "Old Country", "Parkside", "Seaside", "Tri-County", "Westbury"]
SUFFIX = {
    "Roofing": ["Roofing", "Roof Pros", "Roofing Co."], "Kitchen Remodeling": ["Kitchens", "Kitchen & Bath",
                                                                               "Kitchen Design"],
    "Bathroom Remodeling": ["Bath Remodeling", "Baths", "Tile & Bath"], "Electrical": ["Electric",
                                                                                     "Electrical Services"],
    "Plumbing": ["Plumbing", "Plumbing & Heating"], "HVAC": ["Heating & Cooling", "HVAC", "Comfort Systems"],
    "Flooring": ["Flooring", "Floors"], "Painting": ["Painting", "Painters"], "Masonry": ["Masonry",
                                                                                      "Stoneworks"],
    "Landscaping": ["Landscaping", "Outdoor Living"], "General Contracting": ["Builders", "Construction",
                                                                             "Contracting"],
    "Windows & Doors": ["Windows & Doors", "Window Co."],
}
STREETS = ["Main St", "Jericho Tpke", "Veterans Memorial Hwy", "Route 25A", "Broadway", "Central Ave",
           "Park Ave", "Northern Blvd", "Sunrise Hwy", "Washington Ave", "Union Ave", "Maple Ave"]


def make_rows(n=100):
    rows, used = [], set()
    while len(rows) < n:
        category = random.choice(list(CATEGORIES))
        region = random.choice(list(REGIONS))
        counties, towns, area = REGIONS[region]
        name = f"{random.choice(FIRST)} {random.choice(SUFFIX[category])}"
        if name in used:
            continue
        used.add(name)
        slug = "".join(ch for ch in name.lower() if ch.isalnum())
        services = random.sample(CATEGORIES[category], 2)
        years = random.randint(5, 40)
        served = random.sample(counties, random.randint(1, len(counties)))
        if region == "Long Island" and random.random() < 0.3:
            served.append("Queens")
        rows.append([
            name,
            f"{slug}.example",
            f"({area}) 555-{random.randint(100, 199):04d}",
            f"{random.randint(10, 2999)} {random.choice(STREETS)}, {random.choice(towns)}, NY",
            f"{region} {category.lower()} specialists for {years} years, focusing on "
            f"{services[0]} and {services[1]}.",
            ", ".join(served),
            category,
        ])
    return rows


def main():
    wb = Workbook()
    ws = wb.active
    ws.title = "Contractors"
    ws.append(["Name", "Website", "Phone", "Address", "Description", "Counties Served", "Category"])
    for row in make_rows():
        ws.append(row)
    out = Path(__file__).resolve().parent.parent / "data" / "sample_contractors.xlsx"
    out.parent.mkdir(exist_ok=True)
    wb.save(out)
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
