"""Deterministic demo dataset for ICE TRACK.

Pure stdlib: no database, no Flask. ``build_plan()`` returns every row the
demo seed needs, keyed by table name, so the writer in ``seed_demo.py`` stays
a thin persistence layer and the offline test suite can check the data
without a Postgres.

The dataset tells one story: Cookies & Cream Creamery runs three branch
organizations (Seattle, Denver, Boston) on a shared global product catalogue,
with per-location shipping prices and roughly six months of orders, stock
movements, shipments, payments and trouble tickets. Everything is generated
from one fixed seed and anchored on ``today``, so a rerun produces the same
numbers and the same UUIDs.

Time conventions follow the app: business timestamps are UTC, dates are
calendar dates, and money is Decimal rounded half-up to cents.
"""

from __future__ import annotations

import hashlib
import random
import uuid
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP

# 182 days = a full quarter either side of "today", enough for the 90-day
# dashboard window plus its comparison window.
HISTORY_DAYS = 182
DEFAULT_SEED = 20261203

DEMO_NAMESPACE = uuid.UUID("8f1c2a7e-4b19-4f6d-9a3c-2d5e7b0c1a44")

ADMIN_PASSWORD_KEY = "admin"
MEMBER_PASSWORD_KEY = "member"

_CENTS = Decimal("0.01")


def _uid(kind: str, key: str) -> str:
    """A stable UUID for a natural key, so reseeding is byte-for-byte equal."""
    return str(uuid.uuid5(DEMO_NAMESPACE, f"ice-track/{kind}/{key}"))


def _money(value) -> Decimal:
    return Decimal(str(value)).quantize(_CENTS, rounding=ROUND_HALF_UP)


def _weighted(rng: random.Random, options):
    values = [option[0] for option in options]
    weights = [option[1] for option in options]
    return rng.choices(values, weights=weights, k=1)[0]


def _utc(day: date, hour: int = 9, minute: int = 0) -> datetime:
    return datetime.combine(day, time(hour, minute), tzinfo=timezone.utc)


def _slug(value: str) -> str:
    return "".join(character.lower() for character in value if character.isalnum())


# ---------------------------------------------------------------------------
# Organizations and people
# ---------------------------------------------------------------------------

ORGANIZATIONS = (
    {
        "key": "seattle",
        "name": "Cookies & Cream Creamery",
        "city": "Seattle",
        "rate_multiplier": Decimal("1.00"),
        "orders": 230,
        "ticket_count": 42,
    },
    {
        "key": "denver",
        "name": "Cookies & Cream Mountain West",
        "city": "Denver",
        "rate_multiplier": Decimal("0.94"),
        "orders": 64,
        "ticket_count": 11,
    },
    {
        "key": "boston",
        "name": "Cookies & Cream New England",
        "city": "Boston",
        "rate_multiplier": Decimal("1.07"),
        "orders": 76,
        "ticket_count": 14,
    },
)

# (email, full name, role, password key, org key, active, days ago)
STAFF = (
    ("admin@dev.local", "Dana Whitfield", "admin", ADMIN_PASSWORD_KEY, "seattle", True, 420),
    ("marcus.bell@cookiesandcream.example", "Marcus Bell", "admin", ADMIN_PASSWORD_KEY, "seattle", True, 380),
    ("member@dev.local", "Priya Raman", "member", MEMBER_PASSWORD_KEY, "seattle", True, 310),
    ("tomas.ortega@cookiesandcream.example", "Tomas Ortega", "member", MEMBER_PASSWORD_KEY, "seattle", True, 265),
    ("sofia.alvarez@cookiesandcream.example", "Sofia Alvarez", "member", MEMBER_PASSWORD_KEY, "seattle", True, 190),
    ("jordan.lee@cookiesandcream.example", "Jordan Lee", "member", MEMBER_PASSWORD_KEY, "seattle", False, 240),
    ("west.admin@cookiesandcream.example", "Elena Marsh", "admin", ADMIN_PASSWORD_KEY, "denver", True, 330),
    ("caleb.ortiz@cookiesandcream.example", "Caleb Ortiz", "member", MEMBER_PASSWORD_KEY, "denver", True, 210),
    ("nadia.ferris@cookiesandcream.example", "Nadia Ferris", "member", MEMBER_PASSWORD_KEY, "denver", True, 140),
    ("east.admin@cookiesandcream.example", "Gregory Shaw", "admin", ADMIN_PASSWORD_KEY, "boston", True, 350),
    ("maya.tran@cookiesandcream.example", "Maya Tran", "member", MEMBER_PASSWORD_KEY, "boston", True, 230),
    ("liam.donovan@cookiesandcream.example", "Liam Donovan", "member", MEMBER_PASSWORD_KEY, "boston", True, 165),
)


# ---------------------------------------------------------------------------
# Geography and shipping catalogue
# ---------------------------------------------------------------------------

REGIONS = (
    ("pacific-northwest", "Pacific Northwest", "WA / OR / Northern CA", 0, ("WA", "OR", "CA")),
    ("southwest", "Southwest", "AZ / NV / Southern CA", 1, ("AZ", "NV", "CA", "NM")),
    ("mountain", "Mountain West", "CO / UT / ID / MT", 2, ("CO", "UT", "ID", "MT", "WY")),
    ("midwest", "Midwest", "IL / IN / OH / MI / MO / MN", 3, ("IL", "IN", "OH", "MI", "MO", "MN")),
    ("northeast", "Northeast", "MA / NY / PA / NJ / New England", 4, ("MA", "NY", "PA", "NJ", "VT", "RI", "MD", "ME", "CT", "NH")),
    ("southeast", "Southeast", "GA / NC / SC / TN / FL / KY", 5, ("GA", "NC", "SC", "TN", "FL", "KY", "VA")),
)

REGION_NAMES = {key: name for key, name, *_ in REGIONS}

# Base freight for a full pallet, before the branch multiplier and vendor
# premium. Deliberately uneven so per-location comparisons are obvious.
REGION_BASE_RATE = {
    "pacific-northwest": Decimal("42.50"),
    "southwest": Decimal("49.75"),
    "mountain": Decimal("38.90"),
    "midwest": Decimal("55.40"),
    "northeast": Decimal("61.80"),
    "southeast": Decimal("58.25"),
}

SHIPPING_TYPES = (
    ("frozen", "Frozen LTL", "Palletized frozen freight"),
    ("refrigerated", "Refrigerated LTL", "Temperature-controlled freight"),
    ("parcel", "Parcel", "Small-parcel delivery"),
)

SHIPPING_TYPE_NAMES = {key: name for key, name, _desc in SHIPPING_TYPES}

VENDORS = (
    ("Polar Parcel", "frozen", "preferred", Decimal("1.08"), Decimal("6.00")),
    ("Blue Ice Logistics", "frozen", "ok", Decimal("1.00"), Decimal("0.00")),
    ("FreshRoute Refrigerated", "refrigerated", "ok", Decimal("1.18"), Decimal("10.00")),
    ("Summit Saver Parcel", "parcel", "poor", Decimal("0.72"), Decimal("-4.00")),
)


# ---------------------------------------------------------------------------
# Catalogue
# ---------------------------------------------------------------------------

FLAVORS = (
    ("Classic Vanilla",
     "Smooth, creamy, and versatile. A dependable core flavor suitable for "
     "customers of all ages and an ideal base for toppings or mix-ins.",
     "classic-vanilla.jpg", 0, Decimal("5.0")),
    ("Rich Chocolate",
     "A rich, indulgent chocolate flavor with a deep cocoa profile and a "
     "smooth, dense texture. A strong choice for customers seeking a "
     "traditional premium dessert.",
     "rich-chocolate.png", 1, Decimal("4.5")),
    ("Strawberry Cream",
     "A bright, refreshing strawberry flavor with a soft pink appearance "
     "and a sweet fruit-forward finish. Works well as a seasonal or "
     "family-friendly offering.",
     "strawberry-cream.jpg", 2, Decimal("3.5")),
    ("Mint Chocolate Chip",
     "Cool mint ice cream combined with rich chocolate chips for a "
     "refreshing flavor with contrasting textures. Its green color also "
     "adds visual variety to a product catalog.",
     "mint-chocolate-chip.webp", 3, Decimal("3.0")),
    ("Cookies & Cream",
     "Creamy vanilla ice cream packed with dark chocolate cookie pieces. "
     "It offers a familiar flavor profile with a visually distinctive "
     "mix-in texture.",
     "cookies-n-cream.png", 4, Decimal("4.5")),
    ("Salted Caramel",
     "Buttery caramel flavor balanced by a light touch of salt. It has a "
     "premium, indulgent positioning that would work well as a "
     "higher-margin specialty item.",
     "salted-caramel.jpg", 5, Decimal("2.5")),
)

SIZES = (
    ("Pint", "PT", 0, Decimal("26.00"), 40, Decimal("3.0")),
    ("Quart", "QT", 1, Decimal("48.00"), 30, Decimal("4.0")),
    ("Half Gallon", "HG", 2, Decimal("78.00"), 20, Decimal("3.0")),
    ("Gallon", "GL", 3, Decimal("128.00"), 12, Decimal("2.0")),
)

FLAVOR_PREMIUM = {
    "Classic Vanilla": Decimal("0.00"),
    "Rich Chocolate": Decimal("4.00"),
    "Strawberry Cream": Decimal("2.00"),
    "Mint Chocolate Chip": Decimal("6.00"),
    "Cookies & Cream": Decimal("8.00"),
    "Salted Caramel": Decimal("10.00"),
}

FLAVOR_SKU_CODES = {
    "Classic Vanilla": "VAN",
    "Rich Chocolate": "CHO",
    "Strawberry Cream": "STR",
    "Mint Chocolate Chip": "MNT",
    "Cookies & Cream": "CNC",
    "Salted Caramel": "SLT",
}

# (days before today, multiplier). The current inventory price is the latest
# revision; historical order lines keep the price effective on their date.
PRICE_REVISIONS = (
    (120, Decimal("1.000")),
    (40, Decimal("1.035")),
    (0, Decimal("1.070")),
)


# ---------------------------------------------------------------------------
# Customers
# ---------------------------------------------------------------------------

# (name, contact, street, city, state, postal code, region key)
CUSTOMERS = (
    ("Frost & Flour Bakehouse", "Nora Lindqvist", "1420 NW Market St", "Seattle", "WA", "98107", "pacific-northwest"),
    ("The Daily Scoop", "Eli Mercer", "338 SE Division St", "Portland", "OR", "97202", "pacific-northwest"),
    ("Northgate Food Co-op", "Rowan Pierce", "10501 5th Ave NE", "Seattle", "WA", "98125", "pacific-northwest"),
    ("Cascadia Hotels Group", "Sasha Kimura", "600 Bellevue Way NE", "Bellevue", "WA", "98004", "pacific-northwest"),
    ("Pike Street Creamery", "Jonah Fields", "1901 Pike Pl", "Seattle", "WA", "98101", "pacific-northwest"),
    ("Willamette Valley Grocers", "Tessa Boone", "845 Willamette St", "Eugene", "OR", "97401", "pacific-northwest"),
    ("Rainier Event Catering", "Priya Natarajan", "2712 N Pearl St", "Tacoma", "WA", "98407", "pacific-northwest"),
    ("Spokane Sweet Shop", "Grant Holloway", "808 W Main Ave", "Spokane", "WA", "99201", "pacific-northwest"),
    ("Golden Gate Gelato", "Bianca Moretti", "1451 Valencia St", "San Francisco", "CA", "94110", "pacific-northwest"),
    ("Puget Sound Provisions", "Owen Barnes", "221 Capitol Way S", "Olympia", "WA", "98501", "pacific-northwest"),
    ("Rose City Events", "Maren Voss", "515 SW Broadway", "Portland", "OR", "97205", "pacific-northwest"),
    ("Bayview Grocers", "Luis Ferreira", "3221 Grand Ave", "Oakland", "CA", "94610", "pacific-northwest"),
    ("Willamette Wholesale", "Hana Kobayashi", "410 Commercial St SE", "Salem", "OR", "97301", "pacific-northwest"),
    ("Desert Bloom Desserts", "Camila Reyes", "4702 N Central Ave", "Phoenix", "AZ", "85012", "southwest"),
    ("Sun Valley Markets", "Owen Nakamura", "5951 E Broadway Blvd", "Tucson", "AZ", "85711", "southwest"),
    ("Neon Scoop Parlor", "Jade Sullivan", "3663 S Las Vegas Blvd", "Las Vegas", "NV", "89109", "southwest"),
    ("Harborview Resorts", "Marco Delgado", "1550 Harbor Dr", "San Diego", "CA", "92101", "southwest"),
    ("Cactus & Cream", "Harper Quinn", "7014 E Camelback Rd", "Scottsdale", "AZ", "85251", "southwest"),
    ("Rio Grande Catering Co.", "Lena Ortiz", "1134 4th St NW", "Albuquerque", "NM", "87102", "southwest"),
    ("Pacific Mesa Hotels", "Danielle Foster", "500 Harbor Island Dr", "San Diego", "CA", "92101", "southwest"),
    ("Sierra Vista Markets", "Evan Takahashi", "4870 S Virginia St", "Reno", "NV", "89502", "southwest"),
    ("Sandia Scoop Shop", "Rosa Maez", "101 W Marcy St", "Santa Fe", "NM", "87501", "southwest"),
    ("High Desert Grocers", "Cole Whitmer", "120 N Leroux St", "Flagstaff", "AZ", "86001", "southwest"),
    ("Canyon Creamery", "Isabel Trujillo", "45 Schnebly Hill Rd", "Sedona", "AZ", "86336", "southwest"),
    ("Alpine Scoop Co.", "Ingrid Halvorsen", "1550 Platte St", "Denver", "CO", "80202", "mountain"),
    ("Mile High Markets", "Caleb Foster", "201 University Blvd", "Denver", "CO", "80206", "mountain"),
    ("Rocky Mountain Resorts", "Naomi Stein", "225 Wall St", "Vail", "CO", "81657", "mountain"),
    ("Salt Lake Sweet Co.", "Hyrum Young", "350 S Main St", "Salt Lake City", "UT", "84101", "mountain"),
    ("Treasure Valley Grocers", "Grace Abbott", "810 W Idaho St", "Boise", "ID", "83702", "mountain"),
    ("Boulder Creek Creamery", "Wes Carter", "1710 Pearl St", "Boulder", "CO", "80302", "mountain"),
    ("Front Range Foodservice", "Rosa Medina", "118 W Mountain Ave", "Fort Collins", "CO", "80524", "mountain"),
    ("Big Sky Catering", "Josie Lindstrom", "200 N Higgins Ave", "Missoula", "MT", "59802", "mountain"),
    ("Great Plains Markets", "Aaron Bishop", "4800 Main St", "Kansas City", "MO", "64112", "midwest"),
    ("Twin Cities Creamery", "Greta Solberg", "920 Nicollet Mall", "Minneapolis", "MN", "55402", "midwest"),
    ("Front Range Events", "Derek Vaughn", "401 Main St", "Longmont", "CO", "80501", "mountain"),
    ("Wasatch Wholesale", "Talia Bennion", "111 W Center St", "Provo", "UT", "84601", "mountain"),
    ("Red Rock Resorts", "Mateo Sandoval", "1500 E Red Hills Pkwy", "St. George", "UT", "84770", "mountain"),
    ("Copper Kettle Creamery", "Alice Brennan", "59 E Gay St", "Columbus", "OH", "43215", "midwest"),
    ("Heartland Foodservice", "Rob Ellison", "110 W Washington St", "Indianapolis", "IN", "46204", "midwest"),
    ("Motor City Desserts", "Yvette Hammond", "1420 Woodward Ave", "Detroit", "MI", "48226", "midwest"),
    ("Lakefront Events", "Neil Kowalski", "750 N Water St", "Milwaukee", "WI", "53202", "midwest"),
    ("Prairie Table Restaurant Group", "Meera Shah", "1750 W Division St", "Chicago", "IL", "60622", "midwest"),
    ("Buckeye Corner Stores", "Theo Brandt", "1014 Vine St", "Cincinnati", "OH", "45202", "midwest"),
    ("Great Lakes Grocers", "Sam Whitaker", "400 N Michigan Ave", "Chicago", "IL", "60611", "midwest"),
    ("Windy City Wholesale", "Nia Coleman", "2350 N Elston Ave", "Chicago", "IL", "60614", "midwest"),
    ("Hoosier Hospitality Group", "Peter Wozniak", "212 S Walnut St", "Bloomington", "IN", "47404", "midwest"),
    ("Beacon Hill Provisions", "Clara Whitfield", "67 Charles St", "Boston", "MA", "02114", "northeast"),
    ("Hudson Street Scoop", "Amir Haddad", "284 Hudson St", "New York", "NY", "10013", "northeast"),
    ("Liberty Bell Catering", "Molly Chen", "121 Market St", "Philadelphia", "PA", "19106", "northeast"),
    ("Atlantic Wharf Hotels", "Desmond Clarke", "280 Congress St", "Boston", "MA", "02210", "northeast"),
    ("Green Mountain Grocers", "Fiona Gallagher", "76 Church St", "Burlington", "VT", "05401", "northeast"),
    ("Cape Cod Creamery", "Peter Almeida", "541 Main St", "Hyannis", "MA", "02601", "northeast"),
    ("Metroline Foodservice", "Renee Duval", "744 Broad St", "Newark", "NJ", "07102", "northeast"),
    ("Narragansett Sweets", "Kate Sullivan", "161 Westminster St", "Providence", "RI", "02903", "northeast"),
    ("Empire State Catering", "Victor Hale", "12 State St", "Albany", "NY", "12207", "northeast"),
    ("Fenway Frozen Treats", "Grace Lin", "1400 Boylston St", "Boston", "MA", "02215", "northeast"),
    ("Garden State Grocers", "Marco Bianchi", "23 W State St", "Trenton", "NJ", "08608", "northeast"),
    ("Chesapeake Creamery", "Deidre Owens", "400 E Pratt St", "Baltimore", "MD", "21202", "northeast"),
    ("Mohawk Valley Sweets", "Patrick Duffy", "250 S Clinton St", "Syracuse", "NY", "13202", "northeast"),
    ("Pine Tree Provisions", "Elise Thibodeau", "92 Exchange St", "Portland", "ME", "04101", "northeast"),
    ("Magnolia Table", "Isaiah Brooks", "1180 Peachtree St NE", "Atlanta", "GA", "30309", "southeast"),
    ("Queen City Scoops", "Hannah Wells", "400 S Tryon St", "Charlotte", "NC", "28202", "southeast"),
    ("Blue Ridge Grocers", "Diego Morales", "35 Biltmore Ave", "Asheville", "NC", "28801", "southeast"),
    ("Gulf Coast Resorts", "Savannah Price", "600 N Ashley Dr", "Tampa", "FL", "33602", "southeast"),
    ("Music City Creamery", "Lucas Bennett", "501 Broadway", "Nashville", "TN", "37203", "southeast"),
    ("Lowcountry Catering", "Amina Okafor", "375 King St", "Charleston", "SC", "29401", "southeast"),
    ("Palmetto Foodservice", "Brett Hawkins", "1201 Main St", "Columbia", "SC", "29201", "southeast"),
    ("Peach State Provisions", "Tanya Whitfield", "214 W Congress St", "Savannah", "GA", "31401", "southeast"),
    ("Sunshine Coast Hotels", "Rafael Cruz", "1100 Biscayne Blvd", "Miami", "FL", "33132", "southeast"),
    ("Smoky Mountain Scoops", "Erin Callahan", "550 S Gay St", "Knoxville", "TN", "37902", "southeast"),
    ("Bluegrass Desserts", "Marcus Alden", "316 W Main St", "Louisville", "KY", "40202", "southeast"),
    ("Coastal Carolina Markets", "Sloane Whitaker", "12 N Front St", "Wilmington", "NC", "28401", "southeast"),
)

# The west-coast book of business, then Mountain West, then New England and
# the Southeast — so each branch's customers match its shipping lanes.
CUSTOMER_ORG_SPLIT = (32, 14)

AREA_CODES = {
    "WA": "206", "OR": "503", "CA": "415", "AZ": "602", "NV": "702",
    "NM": "505", "CO": "303", "UT": "801", "ID": "208", "MT": "406",
    "MO": "816", "MN": "612", "OH": "614", "IN": "317", "MI": "313",
    "WI": "414", "IL": "312", "MA": "617", "NY": "212", "PA": "215",
    "VT": "802", "NJ": "973", "RI": "401", "MD": "410", "ME": "207",
    "GA": "404", "NC": "704", "SC": "843", "FL": "813", "TN": "615",
    "KY": "502",
}


# ---------------------------------------------------------------------------
# Trouble ticket guides and templates
# ---------------------------------------------------------------------------

PROBLEM_GUIDE = (
    ("Melted on arrival",
     ("Photograph the pallet and pull the trailer temperature log",
      "File a carrier claim before the load is broken down",
      "Replace the affected cases on the next route")),
    ("Damaged packaging",
     ("Inspect the outer carton and note the damage on the delivery receipt",
      "Quarantine the affected cases away from saleable stock",
      "Schedule a reshipment for the damaged units")),
    ("Late delivery",
     ("Check the carrier's tracking status and last scan",
      "Call the dispatch desk for a revised arrival window",
      "Credit the freight charge when the delay is confirmed")),
    ("Wrong flavor shipped",
     ("Compare the order line with the pick ticket",
      "Arrange a pickup for the incorrect cases",
      "Send the correct flavor on the next outbound route")),
    ("Short shipment",
     ("Recount the pallet against the manifest",
      "Ship the missing units on the next route",
      "Adjust the invoice for the unshipped quantity")),
    ("Inventory shortage",
     ("Check available stock and planned receipts",
      "Offer the customer the expected replenishment date",
      "Raise a replenishment request with the warehouse")),
    ("Temperature excursion",
     ("Pull the reefer unit's temperature log",
      "Quarantine the load and notify quality assurance",
      "Hold the order until QA releases the pallet")),
    ("Billing discrepancy",
     ("Pull the invoice, payment history and signed rate sheet",
      "Compare the freight charge with the destination rate",
      "Issue a credit memo when the customer is owed a refund")),
    ("Lost shipment box",
     ("Open a trace with the carrier",
      "Confirm the missing carton count with the customer",
      "Reship the missing cartons once the trace closes")),
    ("Damaged shipment box",
     ("Photograph the damaged carton and carrier label",
      "File a damage claim with the vendor",
      "Reship the saleable replacement units")),
)

# (title, description template, problem, priority, customer-reported)
MANUAL_TICKETS = (
    ("Delivery arrived two days late",
     "{customer} turned the truck away because the receiving window had closed. The pallet was rebooked for {city} the following morning.",
     "Late delivery", "high", False),
    ("Melted pints on the morning route",
     "The driver reported soft pints on the {city} route. The trailer log shows a four-hour excursion above -10 F.",
     "Melted on arrival", "urgent", True),
    ("Case count short on the invoice",
     "{customer} counted two fewer cases than the manifest. The warehouse is checking the pick line and the dock camera.",
     "Short shipment", "medium", True),
    ("Wrong flavor on a standing order",
     "A standing order for Cookies & Cream arrived with half the pallet in Mint Chocolate Chip.",
     "Wrong flavor shipped", "high", True),
    ("Customer requests a freight credit",
     "The destination surcharge was higher than the signed rate sheet for {city}. Finance is reviewing the invoice.",
     "Billing discrepancy", "medium", True),
    ("Pallet wrap failed in transit",
     "Two cartons shifted and crushed the corner of the load. Photos were taken at the {city} dock.",
     "Damaged packaging", "high", False),
    ("Freezer alarm at the customer's store",
     "The customer's walk-in freezer tripped overnight. They are asking us to hold the next delivery until the unit is repaired.",
     "Temperature excursion", "urgent", True),
    ("Missing tracking scan",
     "The carrier shows no scan since the {city} hub. Dispatch is opening a trace and will keep the customer informed.",
     "Lost shipment box", "high", False),
    ("Invoice sent to the old billing address",
     "{customer} asked us to resend the last two invoices to their accounts-payable address.",
     "Billing discrepancy", "low", True),
    ("Delivery left at the wrong dock",
     "The carrier dropped the pallet at the neighboring tenant's dock. The customer recovered it, but the cartons need inspection.",
     "Damaged packaging", "medium", False),
    ("Seasonal order arrived early",
     "A spring promotion shipment arrived a week before the store's reset date. The customer is asking for storage guidance.",
     "Late delivery", "low", True),
    ("Repeated shortage on gallon cases",
     "Gallon cases have been short on three consecutive {city} orders. The warehouse is reviewing the pick faces.",
     "Short shipment", "high", False),
    ("Customer reports melted ice cream sandwiches",
     "The customer says the case temperature was above 10 F on arrival. QA is reviewing the reefer download.",
     "Melted on arrival", "urgent", True),
    ("Carrier missed the pickup window",
     "The scheduled pickup was missed, pushing the {city} delivery into the next day. Dispatch is rebooking.",
     "Late delivery", "medium", False),
    ("Duplicate invoice for one order",
     "Accounts payable received two invoices with the same PO number. Finance is voiding the duplicate.",
     "Billing discrepancy", "medium", True),
    ("Label mismatch on a case",
     "Three cartons show the Salted Caramel label but contain Classic Vanilla. The production lot is on hold.",
     "Wrong flavor shipped", "urgent", False),
    ("Driver could not reach the loading dock",
     "Road construction blocked the alley. The customer suggested using the north entrance for the next delivery.",
     "Late delivery", "low", False),
    ("Dented half-gallon cartons",
     "The customer rejected six half-gallon cartons with crushed corners and asked for replacements.",
     "Damaged packaging", "medium", True),
)


# ---------------------------------------------------------------------------
# Plan builder
# ---------------------------------------------------------------------------


def build_plan(
    *, seed: int = DEFAULT_SEED, today: date | None = None,
    now: datetime | None = None,
) -> dict:
    """Build the complete demo dataset.

    The return value maps table names to row lists, plus a ``meta`` block
    (anchor date, seed, credentials). Rows carry natural keys as deterministic
    UUIDs; identity columns (order and ticket numbers) are assigned by the
    database on insert.
    """
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    if today is None:
        today = now.date()
    start = today - timedelta(days=HISTORY_DAYS)
    rng = random.Random(seed)

    plan: dict[str, list] = {
        "organizations": [], "users": [], "profiles": [], "invitations": [],
        "regions": [], "product_flavors": [], "container_sizes": [],
        "inventory_items": [], "customers": [], "customer_addresses": [],
        "shipping_methods": [], "shipping_vendors": [], "shipping_rates": [],
        "ticket_typical_problems": [], "ticket_recommended_actions": [],
        "orders": [], "order_items": [], "inventory_reservations": [],
        "planned_receipts": [], "shipments": [], "shipment_boxes": [],
        "shipment_box_items": [], "shipment_events": [],
        "shipment_loss_damage": [], "order_payments": [],
        "inventory_movements": [], "trouble_tickets": [],
        "help_content": [], "value_list_items": [], "validation_settings": [],
    }

    # -- Organizations, users, profiles ------------------------------------
    orgs = {}
    for spec in ORGANIZATIONS:
        org = {
            "key": spec["key"],
            "id": _uid("org", spec["key"]),
            "name": spec["name"],
            "city": spec["city"],
            "rate_multiplier": spec["rate_multiplier"],
            "order_target": spec["orders"],
            "ticket_count": spec["ticket_count"],
            "created_at": _utc(start - timedelta(days=150)),
        }
        orgs[org["key"]] = org
        plan["organizations"].append({
            "id": org["id"], "name": org["name"],
            "created_at": org["created_at"], "updated_at": org["created_at"],
        })

    profiles_by_email = {}
    people = {key: {"admins": [], "members": []} for key in orgs}
    credentials = []
    for email, full_name, role, password_key, org_key, active, days_ago in STAFF:
        user_id = _uid("user", email)
        created_at = _utc(today - timedelta(days=days_ago), 10, 30)
        plan["users"].append({
            "id": user_id, "email": email,
            "password_key": password_key, "created_at": created_at,
        })
        profile = {
            "id": user_id, "org_id": orgs[org_key]["id"],
            "full_name": full_name, "role": role, "is_active": active,
            "created_at": created_at, "updated_at": created_at,
        }
        plan["profiles"].append(profile)
        profiles_by_email[email] = profile
        # A deactivated account stays in the database (so the demo can show
        # the refused sign-in) but never acts on business records.
        if active:
            people[org_key]["admins" if role == "admin" else "members"].append(profile)
        credentials.append({
            "email": email, "password_key": password_key, "role": role,
            "org": orgs[org_key]["name"], "full_name": full_name,
            "active": active,
        })

    # Pending, accepted and expired invitations. Only token hashes are stored,
    # exactly like the real invitation flow (DEC-003).
    invitation_specs = (
        ("seattle", "avery.lopez@cookiesandcream.example", "member", 3, None, None),
        ("seattle", "noah.singh@cookiesandcream.example", "admin", 12, None, None),
        ("seattle", "jordan.lee@cookiesandcream.example", "member", 30, 25, None),
        ("seattle", "casey.wong@cookiesandcream.example", "member", 70, None, 8),
        ("denver", "riley.fox@cookiesandcream.example", "member", 5, None, None),
        ("boston", "drew.matthews@cookiesandcream.example", "member", 2, None, None),
    )
    for org_key, email, role, created_days_ago, accepted_days_ago, expired_days_ago in invitation_specs:
        created_at = _utc(today - timedelta(days=created_days_ago), 9, 15)
        expires_at = created_at + timedelta(days=7)
        if expired_days_ago is not None:
            expires_at = _utc(today - timedelta(days=expired_days_ago), 9, 15)
        plan["invitations"].append({
            "id": _uid("invitation", f"{org_key}/{email}"),
            "org_id": orgs[org_key]["id"], "email": email, "role": role,
            "token_hash": hashlib.sha256(
                f"ice-track-demo-invite/{org_key}/{email}".encode()
            ).hexdigest(),
            "expires_at": expires_at,
            "accepted_at": (
                _utc(today - timedelta(days=accepted_days_ago), 11, 5)
                if accepted_days_ago is not None else None
            ),
            "invited_by": people[org_key]["admins"][0]["id"],
            "created_at": created_at,
        })

    # -- Global reference data ----------------------------------------------
    regions = {}
    for key, name, description, sort_order, states in REGIONS:
        region = {
            "key": key, "id": _uid("region", key),
            "name": name, "states": states,
        }
        regions[key] = region
        plan["regions"].append({
            "id": region["id"], "name": name, "description": description,
            "sort_order": sort_order, "is_active": True,
            "created_by": profiles_by_email["admin@dev.local"]["id"],
            "created_at": _utc(start - timedelta(days=120)),
            "updated_at": _utc(start - timedelta(days=120)),
        })

    flavors = {}
    for name, description, image_key, sort_order, weight in FLAVORS:
        flavor = {
            "id": _uid("flavor", name), "name": name,
            "sort_order": sort_order, "weight": weight,
        }
        flavors[name] = flavor
        plan["product_flavors"].append({
            "id": flavor["id"], "name": name, "description": description,
            "image_key": image_key, "sort_order": sort_order,
            "is_active": True,
            "created_by": profiles_by_email["admin@dev.local"]["id"],
            "created_at": _utc(start - timedelta(days=110)),
            "updated_at": _utc(start - timedelta(days=110)),
        })

    sizes = {}
    for name, code, sort_order, base_price, reorder_level, weight in SIZES:
        size = {
            "id": _uid("size", name), "name": name, "code": code,
            "sort_order": sort_order, "base_price": base_price,
            "reorder_level": reorder_level, "weight": weight,
        }
        sizes[name] = size
        plan["container_sizes"].append({
            "id": size["id"], "name": name,
            "description": f"{name} case pack", "sort_order": sort_order,
            "is_active": True,
            "created_by": profiles_by_email["admin@dev.local"]["id"],
            "created_at": _utc(start - timedelta(days=110)),
            "updated_at": _utc(start - timedelta(days=110)),
        })

    inventory = []
    for flavor_name, flavor in flavors.items():
        for size_name, size in sizes.items():
            sku = f"ICE-{FLAVOR_SKU_CODES[flavor_name]}-{size['code']}"
            item = {
                "id": _uid("inventory", sku), "sku": sku,
                "name": f"{flavor_name} {size_name} Case",
                "description": f"Case-packed {flavor_name.lower()} {size_name.lower()} packs",
                "category": "Frozen Dessert",
                "reorder_level": size["reorder_level"],
                "base_price": _money(size["base_price"] + FLAVOR_PREMIUM[flavor_name]),
                "flavor_id": flavor["id"], "container_size_id": size["id"],
                "flavor_name": flavor_name, "size_name": size_name,
                "flavor_weight": flavor["weight"], "size_weight": size["weight"],
                "created_by": profiles_by_email["admin@dev.local"]["id"],
                "created_at": _utc(start - timedelta(days=95)),
            }
            item["current_price"] = _price_at(item, today, today)
            inventory.append(item)
            plan["inventory_items"].append({
                "id": item["id"], "sku": sku, "name": item["name"],
                "description": item["description"], "category": item["category"],
                "quantity_on_hand": 0, "quantity_committed": 0,
                "reorder_level": item["reorder_level"],
                "unit_price": item["current_price"], "is_active": True,
                "flavor_id": item["flavor_id"],
                "container_size_id": item["container_size_id"],
                "created_by": item["created_by"],
                "created_at": item["created_at"],
                "updated_at": item["created_at"],
            })

    # -- Customers and addresses -------------------------------------------
    west_end = CUSTOMER_ORG_SPLIT[0]
    mountain_end = west_end + CUSTOMER_ORG_SPLIT[1]
    customer_org_keys = (
        ["seattle"] * west_end
        + ["denver"] * (mountain_end - west_end)
        + ["boston"] * (len(CUSTOMERS) - mountain_end)
    )
    assert len(customer_org_keys) == len(CUSTOMERS)

    customers_by_org = {key: [] for key in orgs}
    for index, (spec, org_key) in enumerate(zip(CUSTOMERS, customer_org_keys)):
        name, contact, street, city, state, postal, region_key = spec
        status = _weighted(rng, (("preferred", 0.22), ("ok", 0.58), ("shaky", 0.20)))
        created_at = _utc(
            start - timedelta(days=rng.randint(40, 260)),
            rng.randint(8, 17), rng.randint(0, 59),
        )
        customer = {
            "id": _uid("customer", f"{org_key}/{name}"),
            "org_key": org_key, "org_id": orgs[org_key]["id"],
            "name": name, "contact": contact,
            "email": f"orders@{_slug(name)}.example",
            "phone": f"({AREA_CODES[state]}) 555-{1000 + index:04d}",
            "status": status, "street": street, "city": city,
            "state": state, "postal": postal, "region_key": region_key,
            "region_id": regions[region_key]["id"],
            "created_at": created_at,
            "created_by": rng.choice(
                people[org_key]["admins"] + people[org_key]["members"]
            )["id"],
        }
        shipping_line_2 = f"Suite {rng.randint(100, 900)}" if rng.random() < 0.2 else None
        customer["shipping_address_line_2"] = shipping_line_2
        customers_by_org[org_key].append(customer)
        plan["customers"].append({
            "id": customer["id"], "org_id": customer["org_id"],
            "name": name, "email": customer["email"], "phone": customer["phone"],
            "notes": (
                rng.choice((
                    "Deliver to the back dock; ring the warehouse bell.",
                    "Call the manager 30 minutes before arrival.",
                    "Net-30 terms agreed with accounts payable.",
                    "No deliveries before 8:00 a.m.",
                ))
                if rng.random() < 0.3 else None
            ),
            "status": status, "created_by": customer["created_by"],
            "created_at": created_at, "updated_at": created_at,
        })
        for kind in ("shipping", "billing"):
            different_billing = kind == "billing" and rng.random() < 0.28
            plan["customer_addresses"].append({
                "id": _uid("address", f"{org_key}/{name}/{kind}"),
                "customer_id": customer["id"], "kind": kind,
                "address_line_1": "Accounts Payable Department" if different_billing else street,
                "address_line_2": (
                    f"Suite {rng.randint(100, 900)}"
                    if different_billing
                    else (shipping_line_2 if kind == "shipping" else None)
                ),
                "city": city, "state": state, "postal_code": postal,
                "region_id": customer["region_id"],
                "created_by": customer["created_by"],
                "created_at": created_at, "updated_at": created_at,
            })

    # -- Shipping catalogue ------------------------------------------------
    revision_start = start - timedelta(days=20)
    revision_new = today - timedelta(days=90)
    for org_key, org in orgs.items():
        admin = people[org_key]["admins"][0]
        for region_key, region in regions.items():
            base = REGION_BASE_RATE[region_key] * org["rate_multiplier"]
            methods = {}
            for type_key, type_name, type_desc in SHIPPING_TYPES:
                method_name = f"{type_name} - {region['name']}"
                method = {
                    "id": _uid("method", f"{org_key}/{method_name}"),
                    "name": method_name, "shipping_type": type_key,
                }
                methods[type_key] = method
                plan["shipping_methods"].append({
                    "id": method["id"], "org_id": org["id"],
                    "region_id": region["id"], "name": method_name,
                    "shipping_type": type_key, "description": type_desc,
                    "is_active": True, "created_by": admin["id"],
                    "created_at": _utc(start - timedelta(days=100)),
                    "updated_at": _utc(start - timedelta(days=100)),
                })
            for vendor_name, type_key, rating, multiplier, additive in VENDORS:
                name = f"{vendor_name} - {region['name']}"
                vendor_id = _uid("vendor", f"{org_key}/{name}")
                plan["shipping_vendors"].append({
                    "id": vendor_id, "org_id": org["id"],
                    "region_id": region["id"], "name": name,
                    "shipping_type": type_key, "rating": rating,
                    "is_active": True, "created_by": admin["id"],
                    "created_at": _utc(start - timedelta(days=100)),
                    "updated_at": _utc(start - timedelta(days=100)),
                })
                for effective_from, factor in (
                    (revision_start, Decimal("1.000")),
                    (revision_new, Decimal("1.045")),
                ):
                    rate = _money((base * multiplier + additive) * factor)
                    plan["shipping_rates"].append({
                        "id": _uid(
                            "rate",
                            f"{org_key}/{region_key}/{vendor_name}/"
                            f"{type_key}/{effective_from.isoformat()}",
                        ),
                        "org_id": org["id"], "shipping_vendor_id": vendor_id,
                        "shipping_method_id": methods[type_key]["id"],
                        "region_id": region["id"], "rate": rate,
                        "effective_from": effective_from, "is_active": True,
                        "created_by": admin["id"],
                        "created_at": _utc(effective_from),
                        "updated_at": _utc(effective_from),
                    })

    # -- Orders, shipments and payments ------------------------------------
    order_sequence = 0
    tracking_ref = [0]
    committed = {item["sku"]: 0 for item in inventory}
    outflow = {item["sku"]: 0 for item in inventory}
    orders_by_org = {key: [] for key in orgs}
    loss_ticket_specs = []

    def make_order(org_key: str, day: date) -> None:
        nonlocal order_sequence
        org = orgs[org_key]
        customer = rng.choices(
            customers_by_org[org_key],
            weights=[
                {"preferred": 1.8, "ok": 1.0, "shaky": 0.45}[c["status"]]
                for c in customers_by_org[org_key]
            ],
            k=1,
        )[0]
        actor = rng.choice(people[org_key]["admins"] + people[org_key]["members"])
        created_at = _created_at(day, rng, today, now)
        age_days = (today - day).days

        if customer["status"] == "shaky":
            line_count = rng.choices([1, 2], weights=[0.55, 0.45], k=1)[0]
            preferred = False
        elif customer["status"] == "preferred":
            line_count = rng.choices([2, 3, 4, 5], weights=[0.20, 0.35, 0.30, 0.15], k=1)[0]
            preferred = True
        else:
            line_count = rng.choices([1, 2, 3, 4], weights=[0.25, 0.35, 0.28, 0.12], k=1)[0]
            preferred = False

        lines = [
            {
                "inventory_item_id": item["id"], "sku": item["sku"],
                "quantity": _line_quantity(rng, item, preferred),
                "unit_price": _price_at(item, day, today),
            }
            for item in _pick_skus(rng, inventory, line_count, customer["status"])
        ]
        lines = _apply_customer_limit(lines, customer["status"])

        order_key = f"{org_key}/{order_sequence:05d}"
        order_sequence += 1
        oid = _uid("order", order_key)
        item_rows = [
            {
                "id": _uid("order-item", f"{order_key}/{line['sku']}"),
                "order_id": oid,
                "inventory_item_id": line["inventory_item_id"],
                "quantity": line["quantity"],
                "unit_price": line["unit_price"],
                "created_at": created_at, "updated_at": created_at,
                "sku": line["sku"],
            }
            for line in lines
        ]
        subtotal = _money(sum(
            row["unit_price"] * row["quantity"] for row in item_rows
        ))
        order = {
            "id": oid, "key": order_key, "org_key": org_key,
            "org_id": org["id"], "customer": customer,
            "customer_id": customer["id"], "created_at": created_at,
            "updated_at": created_at, "created_by": actor["id"],
            "age_days": age_days, "subtotal": subtotal, "items": item_rows,
            "shipments": [], "payments": [], "shortage": False,
            "notes": (
                rng.choice((
                    "Leave at the back dock if the office is closed.",
                    "Customer will confirm the delivery window by phone.",
                    "Include the promotional shelf talkers with this order.",
                    "Split the pallet by flavor for the store reset.",
                ))
                if rng.random() < 0.22 else None
            ),
            "requested_shipping_type": rng.choice(
                ("Frozen LTL", "Frozen LTL", "Frozen LTL", "Refrigerated LTL", "Parcel")
            ),
            "requested_receipt_date": day + timedelta(days=rng.randint(2, 14)),
            "expected_ship_date": day + timedelta(days=rng.randint(1, 7)),
            "cancel_at": None,
        }

        outcome = _choose_outcome(age_days, rng)
        if outcome == "cancelled":
            order["shortage"] = rng.random() < 0.30
            order["cancel_at"] = min(
                now - timedelta(minutes=15),
                created_at + timedelta(hours=rng.randint(2, 60)),
            )
            if age_days > 25 and rng.random() < 0.12:
                _add_shipment(rng, order, "partial", now, tracking_ref, today)
                if order["shipments"]:
                    latest = max(
                        shipment["row"]["shipped_at"] or shipment["row"]["created_at"]
                        for shipment in order["shipments"]
                    )
                    order["cancel_at"] = min(
                        now - timedelta(minutes=15),
                        max(order["cancel_at"], latest + timedelta(days=rng.randint(1, 4))),
                    )
        elif outcome in {"delivered", "shipped", "partial", "ready"}:
            if outcome == "ready" and rng.random() < 0.45:
                pass  # ready to ship, not yet packed
            elif outcome == "delivered" and age_days >= 10 and rng.random() < 0.20:
                _add_split_delivery(rng, order, now, tracking_ref, today)
            else:
                _add_shipment(rng, order, outcome, now, tracking_ref, today)

        # Stored status. The API derives the display status from shipment
        # quantities, but the stored value drives dashboard counts.
        shipped_total = sum(
            item["quantity"]
            for shipment in order["shipments"]
            for item in shipment["box_items"]
        )
        ordered_total = sum(row["quantity"] for row in item_rows)
        all_delivered = bool(order["shipments"]) and all(
            shipment["row"]["status"] == "delivered" for shipment in order["shipments"]
        )
        any_shipped = any(
            shipment["row"]["shipped_at"] is not None for shipment in order["shipments"]
        )
        if order["cancel_at"] is not None:
            stored = "cancelled"
        elif shipped_total >= ordered_total and all_delivered:
            stored = "delivered"
        elif any_shipped:
            stored = "shipped"
        elif order["shipments"]:
            stored = "ready_to_ship"
        elif outcome == "pending":
            stored = "pending"
        elif outcome == "ready":
            stored = "ready_to_ship"
        else:
            stored = "processing"

        shipping_cost = _money(sum(
            box["row"]["shipping_cost"]
            for shipment in order["shipments"] for box in shipment["boxes"]
        ))
        if stored == "cancelled":
            total = shipping_cost if order["shipments"] else _money(0)
            billed = shipping_cost if order["shipments"] else _money(0)
            adjustment = shipping_cost if order["shipments"] else _money(0)
        else:
            total = _money(subtotal + shipping_cost)
            billed = shipping_cost if stored == "delivered" else _money(0)
            adjustment = _money(0)
        order.update({
            "status": stored, "shipping_cost": shipping_cost,
            "billed_shipping_amount": billed,
            "shipping_adjustment_amount": adjustment,
            "total_amount": total, "payment_received_at": None,
            "reservations": [],
        })
        if order["cancel_at"] is not None:
            order["updated_at"] = max(order["updated_at"], order["cancel_at"])

        # Reservations and the committed counter.
        for row in item_rows:
            shipped = sum(
                box_item["quantity"]
                for shipment in order["shipments"]
                for box_item in shipment["box_items"]
                if box_item["order_item_id"] == row["id"]
            )
            shipped = min(shipped, row["quantity"])
            if stored == "cancelled":
                status = "released"
                consumed = shipped
                released_at = min(
                    now - timedelta(minutes=30),
                    order["cancel_at"] or (created_at + timedelta(days=1)),
                )
            elif shipped >= row["quantity"]:
                status, consumed, released_at = "consumed", row["quantity"], None
            else:
                status, consumed, released_at = "active", shipped, None
            order["reservations"].append({
                "id": _uid("reservation", row["id"]),
                "order_id": oid, "order_item_id": row["id"],
                "inventory_item_id": row["inventory_item_id"],
                "quantity": row["quantity"], "consumed_quantity": consumed,
                "status": status, "released_at": released_at,
                "created_at": created_at, "updated_at": released_at or created_at,
            })
            if status == "active":
                committed[row["sku"]] += row["quantity"] - consumed

        orders_by_org[org_key].append(order)

    for org_key, org in orgs.items():
        days = [start + timedelta(days=offset) for offset in range(HISTORY_DAYS + 1)]
        chosen_days = sorted(rng.choices(days, weights=_day_weights(days), k=org["order_target"]))
        for day in chosen_days:
            make_order(org_key, day)

    # Serialize orders and their lines.
    for org_key in orgs:
        for order in orders_by_org[org_key]:
            plan["orders"].append({
                "id": order["id"], "org_id": order["org_id"],
                "customer_id": order["customer_id"], "status": order["status"],
                "notes": order["notes"],
                "requested_shipping_type": order["requested_shipping_type"],
                "requested_receipt_date": order["requested_receipt_date"],
                "expected_ship_date": order["expected_ship_date"],
                "subtotal_amount": order["subtotal"],
                "shipping_cost": order["shipping_cost"],
                "billed_shipping_amount": order["billed_shipping_amount"],
                "shipping_adjustment_amount": order["shipping_adjustment_amount"],
                "total_amount": order["total_amount"],
                "payment_received_at": None,
                "created_by": order["created_by"],
                "created_at": order["created_at"],
                "updated_at": order["updated_at"],
            })
            for row in order["items"]:
                plan["order_items"].append({
                    "id": row["id"], "order_id": row["order_id"],
                    "inventory_item_id": row["inventory_item_id"],
                    "quantity": row["quantity"], "unit_price": row["unit_price"],
                    "created_at": row["created_at"], "updated_at": row["updated_at"],
                })
            plan["inventory_reservations"].extend(order["reservations"])

    # Payments.
    for org_key in orgs:
        admin = people[org_key]["admins"][0]
        for order in orders_by_org[org_key]:
            if order["total_amount"] <= 0:
                continue
            state = _payment_state(order, rng)
            if state == "unpaid":
                continue
            total = order["total_amount"]
            if state == "full":
                amounts = [total]
                if rng.random() < 0.25 and total > 200:
                    first = _money(total * Decimal(str(rng.uniform(0.3, 0.5))))
                    amounts = [first, _money(total - first)]
            else:
                amounts = [_money(total * Decimal(str(rng.uniform(0.25, 0.65))))]
            anchor = _payment_anchor(order)
            for index, amount in enumerate(amounts):
                received_on = anchor + timedelta(days=rng.randint(1, 18) + index * 6)
                received_on = min(today, max(order["created_at"].date(), received_on))
                plan["order_payments"].append({
                    "id": _uid("payment", f"{order['key']}/{index}"),
                    "order_id": order["id"], "amount": amount,
                    "received_on": received_on,
                    "notes": None if index == 0 else "Balance payment",
                    "recorded_by": admin["id"],
                    "created_at": _utc(received_on, 10, 0),
                })
                order["payments"].append(received_on)
            latest = max(order["payments"])
            payment_dt = _utc(latest, 0, 0)
            order["payment_received_at"] = payment_dt
            for shipment in order["shipments"]:
                shipment["row"]["payment_received_at"] = payment_dt
            for row in plan["orders"]:
                if row["id"] == order["id"]:
                    row["payment_received_at"] = payment_dt
                    break

    # Serialize shipments, boxes, contents and activity history.
    for org_key in orgs:
        for order in orders_by_org[org_key]:
            for shipment in order["shipments"]:
                plan["shipments"].append(shipment["row"])
                plan["shipment_boxes"].extend(box["row"] for box in shipment["boxes"])
                plan["shipment_box_items"].extend(shipment["box_items"])
                plan["shipment_events"].extend(shipment["events"])
                for sku, quantity in shipment["outflow"].items():
                    outflow[sku] += quantity

    # Lost/damaged boxes with linked tickets, and one reshipment.
    delivered_shipments = [
        shipment
        for order in _iter_orders(orders_by_org)
        for shipment in order["shipments"]
        if shipment["row"]["status"] == "delivered"
    ]
    # The primary branch always gets two incidents (one with a reshipment) so
    # the guided demo, signed in as the Seattle admin, can show the whole
    # lost/damaged flow. The third lands in another branch.
    primary_org_id = orgs["seattle"]["id"]
    primary_incidents = [
        shipment for shipment in delivered_shipments
        if shipment["row"]["org_id"] == primary_org_id
    ]
    other_incidents = [
        shipment for shipment in delivered_shipments
        if shipment["row"]["org_id"] != primary_org_id
    ]
    rng.shuffle(primary_incidents)
    rng.shuffle(other_incidents)
    loss_shipments = primary_incidents[:2] + other_incidents[:1]
    for index, shipment in enumerate(loss_shipments):
        order = next(
            candidate for candidate in _iter_orders(orders_by_org)
            if any(candidate_shipment is shipment for candidate_shipment in candidate["shipments"])
        )
        box = shipment["boxes"][0]
        problem = "damaged" if index != 1 else "lost"
        reported_at = (shipment["row"]["delivered_at"] or shipment["row"]["created_at"]) + timedelta(
            days=rng.randint(1, 4)
        )
        reported_at = min(reported_at, now - timedelta(hours=2))
        loss_id = _uid("loss", shipment["row"]["id"])
        ticket_id = _uid("ticket", f"loss/{loss_id}")
        description = (
            "The carrier delivered the pallet with a crushed corner; three "
            "cartons were rejected by the customer."
            if problem == "damaged"
            else "The carrier traced the carton to a missorted trailer; it "
                 "was never delivered to the customer."
        )
        plan["shipment_loss_damage"].append({
            "id": loss_id, "shipment_id": shipment["row"]["id"],
            "shipment_box_id": box["row"]["id"], "problem_type": problem,
            "description": description,
            "shipping_vendor_id": box["row"]["shipping_vendor_id"],
            "cost": _money(rng.randint(80, 420)),
            "ticket_id": ticket_id, "reported_by": order["created_by"],
            "reported_at": reported_at, "created_at": reported_at,
            "updated_at": reported_at,
        })
        loss_ticket_specs.append({
            "key": f"loss/{loss_id}", "org_key": order["org_key"],
            "order": order, "shipment": shipment,
            "problem": "Damaged shipment box" if problem == "damaged" else "Lost shipment box",
            "reported_at": reported_at, "description": description,
            "created_by": order["created_by"],
        })
        if index == 0:
            replacement = _replacement_shipment(rng, order, shipment, now, tracking_ref, today)
            if replacement is not None:
                plan["shipments"].append(replacement["row"])
                plan["shipment_boxes"].extend(b["row"] for b in replacement["boxes"])
                plan["shipment_box_items"].extend(replacement["box_items"])
                plan["shipment_events"].extend(replacement["events"])
                for sku, quantity in replacement["outflow"].items():
                    outflow[sku] += quantity
                # The replacement freight is part of what the order incurred.
                extra = replacement["row"]["shipping_cost"]
                order["shipping_cost"] = _money(order["shipping_cost"] + extra)
                order["total_amount"] = _money(order["total_amount"] + extra)
                for row in plan["orders"]:
                    if row["id"] == order["id"]:
                        row["shipping_cost"] = order["shipping_cost"]
                        row["total_amount"] = order["total_amount"]
                        break

    # Every shipped unit gets a ledger row (one per shipment and item), so the
    # stock counter and the movement history can never disagree.
    shipment_movements = []
    for order in _iter_orders(orders_by_org):
        for shipment in order["shipments"]:
            for sku, quantity in shipment["outflow"].items():
                item = next(row for row in inventory if row["sku"] == sku)
                shipment_movements.append({
                    "key": f"shipment/{shipment['row']['id']}/{sku}",
                    "inventory_item_id": item["id"], "sku": sku,
                    "movement_type": "shipment",
                    "quantity_delta": -quantity,
                    "disposition": "shipped",
                    "created_by": order["created_by"],
                    "order_id": order["id"], "planned_receipt_id": None,
                    "notes": "Shipment created",
                    "occurred_at": shipment["row"]["created_at"],
                })

    # Inventory receipts, adjustments and opening stock.
    inventory_plan = _build_inventory_plan(
        rng, inventory, outflow, committed, shipment_movements,
        start, today, now, profiles_by_email["admin@dev.local"]["id"],
    )
    plan["planned_receipts"] = inventory_plan["planned_receipts"]
    plan["inventory_movements"] = inventory_plan["movements"]
    for row, item in zip(plan["inventory_items"], inventory):
        row["quantity_committed"] = item.get("quantity_committed", 0)
        row["expected_on_hand"] = item.get("expected_on_hand")

    # Trouble tickets: shortage, manual, then the loss/damage reports.
    tickets, problem_by_name = _build_tickets(
        rng, plan, orgs, people, customers_by_org, orders_by_org, today, now,
    )
    for spec in loss_ticket_specs:
        reported_on = spec["reported_at"].date()
        status = _ticket_status((today - reported_on).days, rng)
        resolved_on = (
            min(today, reported_on + timedelta(days=rng.randint(1, 10)))
            if status == "closed" else None
        )
        tickets.append(_ticket_row(
            orgs, people, rng, spec["org_key"],
            key=spec["key"],
            title=spec["problem"],
            description=spec["description"],
            problem=spec["problem"],
            priority="high",
            status=status,
            reported_on=reported_on,
            detected_on=reported_on,
            resolved_on=resolved_on,
            customer=spec["order"]["customer"],
            customer_reported=False,
            source_module="shipment_tracking",
            problem_by_name=problem_by_name,
            created_by=spec["created_by"],
            order_id=spec["order"]["id"],
            shipment_id=spec["shipment"]["row"]["id"],
            force_customer=True, now=now,
        ))
    plan["trouble_tickets"] = tickets

    # Contextual help, value lists and validation overrides.
    _build_settings(plan, orgs, people, today)

    plan["meta"] = {
        "seed": seed,
        "today": today.isoformat(),
        "history_days": HISTORY_DAYS,
        "start": start.isoformat(),
        "credentials": credentials,
    }
    return plan


# ---------------------------------------------------------------------------
# Orders
# ---------------------------------------------------------------------------


def _iter_orders(orders_by_org):
    for orders in orders_by_org.values():
        for order in orders:
            yield order


def _price_at(item: dict, when: date, today: date) -> Decimal:
    factor = PRICE_REVISIONS[0][1]
    for days_ago, candidate in PRICE_REVISIONS:
        if today - timedelta(days=days_ago) <= when:
            factor = candidate
    return _money(item["base_price"] * factor)


def _day_weights(days: list[date]) -> list[float]:
    weights = []
    span = max(1, len(days) - 1)
    for index, day in enumerate(days):
        weight = {0: 0.35, 1: 0.90, 2: 1.15, 3: 1.20, 4: 1.15, 5: 1.00, 6: 0.50}[day.weekday()]
        weight *= 0.80 + 0.45 * (index / span)  # gentle growth through the window
        if day.day <= 7:
            weight *= 1.18  # monthly wholesale promotion
        weights.append(weight)
    return weights


def _created_at(day: date, rng: random.Random, today: date, now: datetime) -> datetime:
    if day >= today:
        return now - timedelta(hours=rng.randint(1, 8), minutes=rng.randint(0, 59))
    return _utc(day, rng.randint(7, 17), rng.randint(0, 59))


def _pick_skus(rng, inventory, count, customer_status):
    pool = [
        item for item in inventory
        if not (customer_status == "shaky" and item["size_name"] == "Gallon")
    ]
    weights = [float(item["flavor_weight"] * item["size_weight"]) for item in pool]
    chosen = []
    while len(chosen) < count:
        candidate = rng.choices(pool, weights=weights, k=1)[0]
        if candidate not in chosen:
            chosen.append(candidate)
    return chosen


def _line_quantity(rng, item, preferred):
    low, high = {
        "Pint": (6, 30), "Quart": (4, 20),
        "Half Gallon": (3, 14), "Gallon": (2, 9),
    }[item["size_name"]]
    quantity = rng.randint(low, high)
    if preferred:
        quantity = int(quantity * 1.25)
    if rng.random() < 0.08:
        quantity = max(1, quantity // 2)
    return quantity


def _apply_customer_limit(lines, status):
    limit = {"shaky": Decimal("500.00"), "ok": Decimal("3000.00")}.get(status)
    if limit is None:
        return lines
    subtotal = sum(line["unit_price"] * line["quantity"] for line in lines)
    if subtotal <= limit:
        return lines
    factor = limit * Decimal("0.90") / subtotal
    for line in lines:
        line["quantity"] = max(1, int(line["quantity"] * factor))
    return lines


def _choose_outcome(age_days, rng):
    if age_days >= 45:
        table = (("delivered", 0.79), ("cancelled", 0.07), ("partial", 0.05),
                 ("shipped", 0.05), ("ready", 0.02), ("processing", 0.01),
                 ("pending", 0.01))
    elif age_days >= 20:
        table = (("delivered", 0.57), ("cancelled", 0.07), ("partial", 0.08),
                 ("shipped", 0.12), ("ready", 0.09), ("processing", 0.05),
                 ("pending", 0.02))
    elif age_days >= 8:
        table = (("delivered", 0.29), ("cancelled", 0.05), ("partial", 0.10),
                 ("shipped", 0.28), ("ready", 0.16), ("processing", 0.08),
                 ("pending", 0.04))
    elif age_days >= 3:
        table = (("delivered", 0.09), ("cancelled", 0.04), ("partial", 0.10),
                 ("shipped", 0.34), ("ready", 0.24), ("processing", 0.15),
                 ("pending", 0.04))
    else:
        table = (("shipped", 0.29), ("ready", 0.30), ("processing", 0.26),
                 ("pending", 0.11), ("cancelled", 0.04))
    return _weighted(rng, table)


def _add_shipment(rng, order, outcome, now, tracking_ref, today):
    if outcome == "delivered":
        target = "delivered"
        lines = [
            {"order_item_id": row["id"], "quantity": row["quantity"]}
            for row in order["items"]
        ]
    elif outcome in {"shipped", "partial", "partial_cancelled"}:
        target = "shipped"
        if outcome == "shipped":
            lines = [
                {"order_item_id": row["id"], "quantity": row["quantity"]}
                for row in order["items"]
            ]
        else:
            lines = []
            for row in order["items"]:
                if outcome == "partial_cancelled" and rng.random() >= 0.6:
                    continue
                quantity = max(1, int(row["quantity"] * rng.uniform(0.35, 0.8)))
                lines.append({"order_item_id": row["id"], "quantity": quantity})
            if not lines:
                return
    else:  # ready
        target = "packed"
        lines = [
            {"order_item_id": row["id"], "quantity": row["quantity"]}
            for row in order["items"]
        ]
    _shipment_payload(rng, order, lines, target, now, tracking_ref, today,
                      start_at=order["created_at"])


def _add_split_delivery(rng, order, now, tracking_ref, today):
    first_lines = []
    remaining = []
    for row in order["items"]:
        first = max(1, int(row["quantity"] * rng.uniform(0.55, 0.75)))
        first_lines.append({"order_item_id": row["id"], "quantity": first})
        if row["quantity"] - first > 0:
            remaining.append({
                "order_item_id": row["id"], "quantity": row["quantity"] - first,
            })
    first = _shipment_payload(rng, order, first_lines, "delivered", now,
                              tracking_ref, today, start_at=order["created_at"])
    if first is None or not remaining:
        return
    second_start = (first["row"]["shipped_at"] or first["row"]["created_at"]) + timedelta(
        days=rng.randint(1, 2)
    )
    _shipment_payload(rng, order, remaining, "delivered", now, tracking_ref,
                      today, start_at=second_start)


def _timeline(created, now, rng, target):
    """Packed / shipped / delivered times that never run past ``now``.

    A very recent order has no room to be in transit yet; in that case the
    caller is told to fall back to a packed shipment rather than inventing a
    future timestamp.
    """
    packed = created + timedelta(hours=rng.randint(4, 40))
    if packed >= now:
        packed = max(created + timedelta(minutes=30), now - timedelta(hours=2))
    if packed >= now:
        packed = now - timedelta(minutes=30)
    if target == "packed":
        return packed, None, None
    shipped = packed + timedelta(hours=rng.randint(6, 48))
    if shipped >= now:
        shipped = now - timedelta(minutes=30)
    if shipped <= packed:
        return packed, None, None
    if target == "delivered":
        delivered = shipped + timedelta(days=rng.randint(1, 4), hours=rng.randint(0, 8))
        if delivered >= now:
            delivered = now - timedelta(minutes=10)
        if delivered <= shipped:
            return packed, shipped, None
        return packed, shipped, delivered
    return packed, shipped, None


def _shipment_payload(rng, order, lines, target, now, tracking_ref, today, *, start_at):
    if start_at >= now:
        return None
    packed, shipped, delivered = _timeline(start_at, now, rng, target)
    if shipped is None:
        status = "packed"
    elif target == "delivered":
        status = "delivered" if delivered is not None else "in_transit"
    elif target == "shipped":
        status = rng.choice(("in_transit", "shipped", "in_transit", "delayed"))
    else:
        status = "packed"

    customer = order["customer"]
    shipment_key = f"{order['key']}/shipment-{len(order['shipments']) + 1}"
    shipment_id = _uid("shipment", shipment_key)
    boxes = _allocate_boxes(rng, lines)
    total_cost = Decimal("0.00")
    box_rows = []
    box_items = []
    outflow = {}
    for box_index, items in enumerate(boxes, start=1):
        option = _shipping_option(rng, order["org_key"], customer["region_key"],
                                  shipped or packed, items, today)
        cost = option["rate"]
        total_cost += cost
        box_id = _uid("box", f"{shipment_key}/{box_index}")
        box_rows.append({
            "id": box_id, "shipment_id": shipment_id, "box_number": box_index,
            "shipping_method_id": option["method_id"],
            "shipping_vendor_id": option["vendor_id"],
            "shipping_cost": cost, "notes": option["note"],
            "created_by": order["created_by"],
            "created_at": packed, "updated_at": packed,
            "carrier_name": option["carrier"],
        })
        for item in items:
            box_items.append({
                "id": _uid("box-item", f"{box_id}/{item['order_item_id']}"),
                "shipment_box_id": box_id,
                "order_item_id": item["order_item_id"],
                "quantity": item["quantity"],
                "created_at": packed, "updated_at": packed,
            })
            row = next(r for r in order["items"] if r["id"] == item["order_item_id"])
            outflow[row["sku"]] = outflow.get(row["sku"], 0) + item["quantity"]

    tracking_ref[0] += 1
    carrier = box_rows[0]["carrier_name"] if box_rows else "Ice Track Freight"
    code = "".join(word[0] for word in carrier.split()[:3]).upper()
    tracking_number = f"{code}{order['created_at'].year}{tracking_ref[0]:06d}"

    if status == "delivered":
        eta = delivered.date()
    elif status == "delayed":
        eta = max(packed.date(), today - timedelta(days=rng.randint(1, 4)))
    elif shipped:
        eta = shipped.date() + timedelta(days=rng.randint(2, 5))
    else:
        eta = packed.date() + timedelta(days=3)

    shipment_row = {
        "id": shipment_id, "org_id": order["org_id"], "order_id": order["id"],
        "carrier": carrier, "tracking_number": tracking_number, "status": status,
        "shipped_at": shipped, "estimated_delivery_date": eta,
        "delivered_at": delivered,
        "destination_address_id": _uid(
            "address", f"{order['org_key']}/{customer['name']}/shipping"
        ),
        "destination_address_line_1": customer["street"],
        "destination_address_line_2": customer["shipping_address_line_2"],
        "destination_city": customer["city"],
        "destination_state": customer["state"],
        "destination_postal_code": customer["postal"],
        "destination_region_id": customer["region_id"],
        "shipping_cost": _money(total_cost), "payment_received_at": None,
        "reshipment_of_shipment_id": None,
        "created_by": order["created_by"], "created_at": packed,
        "updated_at": delivered or shipped or packed,
    }
    shipment = {
        "row": shipment_row,
        "boxes": [{"row": row, "items": []} for row in box_rows],
        "box_items": box_items,
        "events": _shipment_events(rng, shipment_key, shipment_row, customer,
                                   packed, shipped, delivered, now),
        "outflow": outflow,
    }
    for box in shipment["boxes"]:
        box["items"] = [
            item for item in box_items if item["shipment_box_id"] == box["row"]["id"]
        ]
    order["shipments"].append(shipment)
    order["updated_at"] = max(order["updated_at"], delivered or shipped or packed)
    return shipment


def _allocate_boxes(rng, lines):
    total = sum(line["quantity"] for line in lines)
    if total <= 16:
        box_count = 1
    else:
        box_count = rng.choices([1, 2, 3], weights=[0.25, 0.50, 0.25], k=1)[0]
    box_count = min(box_count, max(1, total))
    chunks = [[] for _ in range(box_count)]
    for line in lines:
        per_box = [0] * box_count
        for index in range(line["quantity"]):
            per_box[index % box_count] += 1
        for box_index, quantity in enumerate(per_box):
            if quantity:
                chunks[box_index].append({
                    "order_item_id": line["order_item_id"], "quantity": quantity,
                })
    return [chunk for chunk in chunks if chunk] or [lines]


def _shipping_type_name(type_key):
    return SHIPPING_TYPE_NAMES[type_key]


def _shipping_option(rng, org_key, region_key, when, items, today):
    total_units = sum(item["quantity"] for item in items)
    if total_units <= 12 and rng.random() < 0.35:
        type_key = "parcel"
    elif rng.random() < 0.15:
        type_key = "refrigerated"
    else:
        type_key = "frozen"
    vendor_name, _type, rating, multiplier, additive = next(
        spec for spec in VENDORS if spec[1] == type_key
    )
    factor = Decimal("1.045") if when.date() >= today - timedelta(days=90) else Decimal("1.000")
    base = REGION_BASE_RATE[region_key]
    org_multiplier = {
        "seattle": Decimal("1.00"), "denver": Decimal("0.94"), "boston": Decimal("1.07"),
    }[org_key]
    rate = _money((base * org_multiplier * multiplier + additive) * factor)
    return {
        "method_id": _uid(
            "method", f"{org_key}/{_shipping_type_name(type_key)} - {REGION_NAMES[region_key]}"
        ),
        "vendor_id": _uid("vendor", f"{org_key}/{vendor_name} - {REGION_NAMES[region_key]}"),
        "carrier": f"{vendor_name} - {REGION_NAMES[region_key]}",
        "rate": rate,
        "note": None if rng.random() > 0.2 else "Stack no more than two pallets high.",
    }


def _shipment_events(rng, shipment_key, row, customer, packed, shipped, delivered, now):
    events = [("packed", packed, "Label printed at the cold dock")]
    if shipped is not None:
        events += [
            ("shipped", shipped, f"Handed to {row['carrier']}"),
            ("in_transit", shipped + timedelta(hours=rng.randint(4, 20)),
             f"Departed the {customer['city']} regional hub"),
        ]
    if delivered is not None:
        events.append(("delivered", delivered, f"Delivered to {customer['city']}"))
    if row["status"] == "delayed":
        events.append(("delayed", now - timedelta(hours=6),
                       "Weather delay at the regional hub"))
    rows = []
    for index, (status, occurred_at, notes) in enumerate(events):
        occurred_at = min(occurred_at, now - timedelta(minutes=30 + index))
        rows.append({
            "id": _uid("event", f"{shipment_key}/{index}"),
            "shipment_id": row["id"], "status": status,
            "location": customer["city"], "notes": notes,
            "occurred_at": occurred_at, "created_by": row["created_by"],
            "created_at": occurred_at,
        })
    return rows


def _replacement_shipment(rng, order, original, now, tracking_ref, today):
    if not original["box_items"]:
        return None
    # A shipment may spread one order line over several boxes; a reshipment
    # carries the line once, with the boxes' quantities summed.
    replacement_quantities = {}
    for item in original["box_items"]:
        replacement_quantities[item["order_item_id"]] = (
            replacement_quantities.get(item["order_item_id"], 0) + item["quantity"]
        )
    lines = [
        {"order_item_id": order_item_id, "quantity": quantity}
        for order_item_id, quantity in replacement_quantities.items()
    ]
    start = (original["row"]["delivered_at"] or original["row"]["created_at"]) + timedelta(
        days=rng.randint(2, 5)
    )
    replacement = _shipment_payload(rng, order, lines, "delivered", now,
                                    tracking_ref, today, start_at=start)
    if replacement is None:
        return None
    replacement["row"]["reshipment_of_shipment_id"] = original["row"]["id"]
    for box in replacement["boxes"]:
        box["row"]["notes"] = "Replacement for the lost carton"
    return replacement


def _payment_state(order, rng):
    if order["status"] == "delivered":
        return _weighted(rng, (("full", 0.88), ("partial", 0.08), ("unpaid", 0.04)))
    if order["status"] == "shipped":
        return _weighted(rng, (("full", 0.66), ("partial", 0.22), ("unpaid", 0.12)))
    return _weighted(rng, (("partial", 0.25), ("unpaid", 0.75)))


def _payment_anchor(order):
    shipped = [
        shipment["row"]["shipped_at"] for shipment in order["shipments"]
        if shipment["row"]["shipped_at"] is not None
    ]
    return max(shipped).date() if shipped else order["created_at"].date()


# ---------------------------------------------------------------------------
# Inventory ledger plan
# ---------------------------------------------------------------------------


def _build_inventory_plan(rng, inventory, outflow, committed, shipment_movements,
                          start, today, now, actor_id):
    movements = list(shipment_movements)
    planned_receipts = []
    low_stock_skus = {
        "ICE-MNT-GL", "ICE-SLT-HG", "ICE-STR-PT", "ICE-CNC-QT", "ICE-CHO-GL",
    }
    out_of_stock_sku = "ICE-SLT-PT"

    for item in inventory:
        ticklish = item["sku"] in low_stock_skus or item["sku"] == out_of_stock_sku
        size_name = item["size_name"]
        receipt_quantity = {
            "Pint": 180, "Quart": 150, "Half Gallon": 110, "Gallon": 80,
        }[size_name]
        # The deliberately tight SKUs get no production receipt: their stock
        # is whatever the opening transfer supplied, which is what makes the
        # low-stock and replenishment screens real.
        if not ticklish:
            for index, offset in enumerate((18, 66, 118)):
                expected_date = start + timedelta(days=offset + rng.randint(-3, 3))
                quantity = int(receipt_quantity * rng.uniform(0.75, 1.25))
                received_quantity = quantity
                if index == 2 and rng.random() < 0.25:
                    received_quantity = int(quantity * rng.uniform(0.7, 0.95))
                receipt_id = _uid("receipt", f"{item['sku']}/{expected_date.isoformat()}")
                planned_receipts.append({
                    "id": receipt_id, "inventory_item_id": item["id"],
                    "expected_date": expected_date, "expected_quantity": quantity,
                    "received_quantity": received_quantity, "status": "received",
                    "received_at": _utc(expected_date + timedelta(days=1), 8, 0),
                    "notes": "Scheduled production run", "created_by": actor_id,
                    "created_at": _utc(expected_date - timedelta(days=12), 10, 0),
                    "updated_at": _utc(expected_date + timedelta(days=1), 8, 0),
                })
                movements.append({
                    "key": f"receipt/{receipt_id}",
                    "inventory_item_id": item["id"], "sku": item["sku"],
                    "movement_type": "receipt",
                    "quantity_delta": received_quantity, "disposition": None,
                    "created_by": actor_id, "order_id": None,
                    "planned_receipt_id": receipt_id, "notes": "Production receipt",
                    "occurred_at": _utc(expected_date + timedelta(days=1), 8, 0),
                })

        if item["sku"] in low_stock_skus or item["sku"] == out_of_stock_sku:
            planned_date = today + timedelta(days=rng.randint(2, 16))
            quantity = int(receipt_quantity * rng.uniform(0.6, 1.1))
            receipt_id = _uid("receipt", f"{item['sku']}/planned")
            planned_receipts.append({
                "id": receipt_id, "inventory_item_id": item["id"],
                "expected_date": planned_date, "expected_quantity": quantity,
                "received_quantity": None, "status": "planned",
                "received_at": None,
                "notes": "Replenishment ordered by the warehouse",
                "created_by": actor_id,
                "created_at": _utc(today - timedelta(days=3), 10, 0),
                "updated_at": _utc(today - timedelta(days=3), 10, 0),
            })

    for index, item in enumerate(inventory[:2]):
        expected_date = start + timedelta(days=40 + index * 20)
        receipt_id = _uid("receipt", f"{item['sku']}/cancelled/{index}")
        planned_receipts.append({
            "id": receipt_id, "inventory_item_id": item["id"],
            "expected_date": expected_date, "expected_quantity": 60,
            "received_quantity": None, "status": "cancelled",
            "received_at": None,
            "notes": "Supplier pulled the lot; replaced by a later run",
            "created_by": actor_id,
            "created_at": _utc(expected_date - timedelta(days=10), 9, 0),
            "updated_at": _utc(expected_date - timedelta(days=2), 9, 0),
        })

    adjustment_notes = (
        "Freezer 3 compressor fault - product refrozen out of spec",
        "Past best-by date on rotation",
        "Case dropped at the dock; packaging torn",
        "Temperature excursion on the overnight trailer",
        "Carton seals failed during palletising",
        "Flavor withdrawn before the seasonal reset",
        "Freezer door left open overnight",
        "Short-dated stock rotated out",
    )
    for index in range(26):
        item = rng.choice(inventory)
        disposition = "defective" if index % 2 else "spoilage"
        quantity = rng.randint(1, 9)
        occurred_on = start + timedelta(days=rng.randint(30, HISTORY_DAYS - 4))
        occurred_at = _utc(occurred_on, rng.randint(7, 16), rng.randint(0, 59))
        movements.append({
            "key": f"adjustment/{index}",
            "inventory_item_id": item["id"], "sku": item["sku"],
            "movement_type": "adjustment", "quantity_delta": -quantity,
            "disposition": disposition, "created_by": actor_id,
            "order_id": None, "planned_receipt_id": None,
            "notes": adjustment_notes[index % len(adjustment_notes)],
            "occurred_at": occurred_at,
            "ticket_plan": {
                "priority": "high" if disposition == "defective" else "medium",
                "status": _ticket_status((today - occurred_on).days, rng),
                "resolved_on": min(
                    today, occurred_on + timedelta(days=rng.randint(1, 8))
                ),
                "resolution": (
                    "Product written off and the line was re-cleaned before the next run."
                    if disposition == "defective"
                    else "Stock rotated out and the production schedule was adjusted."
                ),
            },
        })
    for index, item in enumerate(inventory[:8]):
        delta = rng.choice((-3, -2, -1, 1, 2, 4))
        occurred_on = start + timedelta(days=rng.randint(20, HISTORY_DAYS - 10))
        movements.append({
            "key": f"count/{index}",
            "inventory_item_id": item["id"], "sku": item["sku"],
            "movement_type": "adjustment", "quantity_delta": delta,
            "disposition": None, "created_by": actor_id, "order_id": None,
            "planned_receipt_id": None, "notes": "Cycle count correction",
            "occurred_at": _utc(occurred_on, 18, 30),
        })

    # Size each item's opening receipt so the final balance is the intended
    # available stock plus whatever open orders have reserved.
    for item in inventory:
        sku = item["sku"]
        received = sum(
            row["quantity_delta"] for row in movements
            if row["sku"] == sku and row["movement_type"] == "receipt"
            and not row.get("opening") and not row.get("correction")
        )
        adjustments = sum(
            row["quantity_delta"] for row in movements
            if row["sku"] == sku and row["movement_type"] == "adjustment"
        )
        out = outflow.get(sku, 0)
        if sku == out_of_stock_sku:
            available_target = 0
        elif sku in low_stock_skus:
            available_target = rng.randint(0, item["reorder_level"])
        else:
            available_target = rng.randint(45, 220)
        desired_final = committed.get(sku, 0) + available_target
        opening = max(0, desired_final + out - received - adjustments)
        if opening:
            movements.append({
                "key": f"opening/{sku}",
                "inventory_item_id": item["id"], "sku": sku,
                "movement_type": "receipt", "quantity_delta": opening,
                "disposition": None, "created_by": actor_id, "order_id": None,
                "planned_receipt_id": None,
                "notes": "Opening stock transfer into the demo warehouse",
                "occurred_at": _utc(start, 6, 0), "opening": True,
            })

    # Keep every item's running balance non-negative and its final balance
    # able to cover open reservations.
    for item in inventory:
        sku = item["sku"]
        item_rows = sorted(
            (row for row in movements if row["sku"] == sku),
            key=lambda row: (row["occurred_at"], row["key"]),
        )
        balance = 0
        for row in item_rows:
            balance += row["quantity_delta"]
            if balance < 0:
                deficit = -balance
                corridor_at = row["occurred_at"] - timedelta(days=1)
                quantity = deficit + rng.randint(10, 30)
                movements.append({
                    "key": f"corridor/{sku}/{corridor_at.isoformat()}",
                    "inventory_item_id": item["id"], "sku": sku,
                    "movement_type": "receipt", "quantity_delta": quantity,
                    "disposition": None, "created_by": actor_id,
                    "order_id": None, "planned_receipt_id": None,
                    "notes": "Emergency replenishment from the production floor",
                    "occurred_at": corridor_at, "correction": True,
                })
                balance += quantity
        final = sum(row["quantity_delta"] for row in movements if row["sku"] == sku)
        if final < committed.get(sku, 0):
            top_up = committed[sku] - final + 20
            movements.append({
                "key": f"topup/{sku}",
                "inventory_item_id": item["id"], "sku": sku,
                "movement_type": "receipt", "quantity_delta": top_up,
                "disposition": None, "created_by": actor_id, "order_id": None,
                "planned_receipt_id": None,
                "notes": "Warehouse transfer to cover open orders",
                "occurred_at": now - timedelta(hours=6), "correction": True,
            })
            final += top_up
        item["quantity_committed"] = committed.get(sku, 0)
        item["expected_on_hand"] = final

    return {"movements": movements, "planned_receipts": planned_receipts}


# ---------------------------------------------------------------------------
# Tickets
# ---------------------------------------------------------------------------


def _ticket_status(age_days, rng):
    if age_days >= 120:
        return _weighted(rng, (("closed", 0.88), ("in_progress", 0.07), ("open", 0.05)))
    if age_days >= 45:
        return _weighted(rng, (("closed", 0.72), ("in_progress", 0.16), ("open", 0.12)))
    if age_days >= 14:
        return _weighted(rng, (("closed", 0.45), ("in_progress", 0.25), ("open", 0.30)))
    return _weighted(rng, (("open", 0.55), ("in_progress", 0.30), ("closed", 0.15)))


def _build_tickets(rng, plan, orgs, people, customers_by_org, orders_by_org, today, now):
    tickets = []
    problem_by_name = {}
    inventory_names = {row["id"]: row["name"] for row in plan["inventory_items"]}

    for org_key, org in orgs.items():
        for name, actions in PROBLEM_GUIDE:
            problem_id = _uid("problem", f"{org_key}/{name}")
            problem_by_name[(org_key, name)] = problem_id
            plan["ticket_typical_problems"].append({
                "id": problem_id, "org_id": org["id"], "name": name,
            })
            for action in actions:
                plan["ticket_recommended_actions"].append({
                    "id": _uid("action", f"{problem_id}/{action}"),
                    "problem_id": problem_id, "action": action,
                })

    shortage_orders = [
        order for order in _iter_orders(orders_by_org) if order.get("shortage")
    ]
    rng.shuffle(shortage_orders)
    for order in shortage_orders[:8]:
        customer = order["customer"]
        reported_on = order["created_at"].date()
        status = _ticket_status((today - reported_on).days, rng)
        resolved_on = (
            min(today, reported_on + timedelta(days=rng.randint(1, 10)))
            if status == "closed" else None
        )
        detail = "; ".join(
            f"{inventory_names[row['inventory_item_id']]}: "
            f"{row['quantity']} requested, {rng.randint(0, 4)} available"
            for row in order["items"][:2]
        )
        tickets.append(_ticket_row(
            orgs, people, rng, order["org_key"],
            key=f"shortage/{order['key']}",
            title="Shortage on a new order",
            description=("The order could not be taken because inventory is "
                         "insufficient. " + detail),
            problem="Inventory shortage", priority="high", status=status,
            reported_on=reported_on, detected_on=reported_on,
            resolved_on=resolved_on, customer=customer,
            customer_reported=False, source_module="order_entry",
            problem_by_name=problem_by_name, created_by=order["created_by"],
            order_id=order["id"],
            shortage_lines=[
                {
                    "inventory_item_id": row["inventory_item_id"],
                    "quantity": row["quantity"], "available": rng.randint(0, 4),
                }
                for row in order["items"]
            ],
            force_customer=True, now=now,
        ))

    for org_key, org in orgs.items():
        for index in range(org["ticket_count"]):
            customer = rng.choice(customers_by_org[org_key])
            title, template, problem, priority, customer_reported = rng.choice(MANUAL_TICKETS)
            reported_on = today - timedelta(days=rng.randint(0, 150))
            status = _ticket_status((today - reported_on).days, rng)
            resolved_on = (
                min(today, reported_on + timedelta(days=rng.randint(1, 18)))
                if status == "closed" else None
            )
            description = template.format(customer=customer["name"], city=customer["city"])
            if customer_reported:
                description += (
                    f" Reported by {customer['contact']} at {customer['name']}."
                )
            tickets.append(_ticket_row(
                orgs, people, rng, org_key,
                key=f"manual/{org_key}/{index}", title=title,
                description=description, problem=problem, priority=priority,
                status=status, reported_on=reported_on,
                detected_on=(reported_on - timedelta(days=1) if rng.random() < 0.3 else None),
                resolved_on=resolved_on, customer=customer,
                customer_reported=customer_reported, source_module="manual",
                problem_by_name=problem_by_name, now=now,
            ))
    return tickets, problem_by_name


def _ticket_row(
    orgs, people, rng, org_key, *, key, title, description, problem, priority,
    status, reported_on, detected_on, resolved_on, customer, customer_reported,
    source_module, problem_by_name, created_by=None, order_id=None,
    shipment_id=None, shortage_lines=None, force_customer=False, now,
):
    org = orgs[org_key]
    staff = people[org_key]["admins"] + people[org_key]["members"]
    author = next((person for person in staff if person["id"] == created_by), None)
    if author is None:
        author = rng.choice(staff)
    assignee = rng.choice([person for person in staff if person["id"] != author["id"]] or staff)
    reported_at = _utc(reported_on, rng.randint(8, 16), rng.randint(0, 59))
    if reported_at > now - timedelta(minutes=30):
        reported_at = now - timedelta(minutes=rng.randint(30, 180))
    resolved_at = (
        _utc(resolved_on, rng.randint(9, 17), rng.randint(0, 59))
        if resolved_on is not None else None
    )
    if status == "closed" and resolved_at is None:
        resolved_at = reported_at + timedelta(days=3)
    if resolved_at is not None:
        resolved_at = max(resolved_at, reported_at + timedelta(hours=1))
        resolved_at = min(resolved_at, now - timedelta(minutes=5))
    if status != "closed":
        resolved_at = None
    priority = priority if priority in ("low", "medium", "high", "urgent") else "medium"
    resolution = None
    if status == "closed":
        resolution = rng.choice((
            "Replacement shipped and the customer confirmed delivery.",
            "Carrier claim approved; the freight charge was credited.",
            "Corrected the pick face and recounted the next order.",
            "QA reviewed the temperature log and released the replacement load.",
            "Finance issued a credit memo and re-sent the invoice.",
            "Customer accepted the revised delivery window.",
        ))
    link_customer = force_customer or customer_reported or rng.random() < 0.6
    return {
        "id": _uid("ticket", key), "org_id": org["id"],
        "order_id": order_id, "shipment_id": shipment_id,
        "title": title, "description": description, "priority": priority,
        "status": status, "created_by": author["id"],
        "assigned_to": assignee["id"], "resolved_at": resolved_at,
        "created_at": reported_at, "updated_at": resolved_at or reported_at,
        "reporter_kind": "customer" if customer_reported else "internal",
        "reporter_name": customer["name"] if customer_reported else author["full_name"],
        "customer_id": customer["id"] if link_customer else None,
        "problem_type": problem,
        "typical_problem_id": problem_by_name.get((org_key, problem)),
        "reported_on": reported_on, "detected_on": detected_on,
        "resolution": resolution, "source_module": source_module,
        "inventory_movement_id": None, "shortage_lines": shortage_lines,
        "org_key": org_key, "customer_name": customer["name"],
    }


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------


def _build_settings(plan, orgs, people, today):
    primary = "seattle"
    primary_admin = people[primary]["admins"][0]
    for key, body in (
        ("customers", "Our customer list is shared by the order desk and dispatch. "
                      "Search with * and ? wildcards, and check the customer's status "
                      "before quoting a large order."),
        ("order-new", "Reserve stock as soon as the order is entered. Preferred "
                      "customers have no order cap; OK and Shaky caps are set under "
                      "Validation Settings."),
        ("trouble-tickets", "Always name the reporting customer so dispatch can follow "
                            "up. Link the ticket to the order or shipment when there is one."),
    ):
        plan["help_content"].append({
            "org_id": orgs[primary]["id"], "help_key": key, "body": body,
            "updated_by": primary_admin["id"],
            "created_at": _utc(today - timedelta(days=60), 11, 0),
            "updated_at": _utc(today - timedelta(days=60), 11, 0),
        })
    plan["help_content"].append({
        "org_id": orgs["boston"]["id"], "help_key": "shipment-reports",
        "body": "Print the ready-to-ship list every morning at 7:00 a.m. so the "
                "Boston dock crew has the day's manifest.",
        "updated_by": people["boston"]["admins"][0]["id"],
        "created_at": _utc(today - timedelta(days=40), 9, 0),
        "updated_at": _utc(today - timedelta(days=40), 9, 0),
    })

    value_lists = {
        primary: ["WA", "OR", "CA", "AZ", "NV", "NM", "CO", "UT", "ID", "MT",
                  "IL", "IN", "OH", "MI", "MO", "MN", "MA", "NY", "PA", "NJ",
                  "VT", "RI", "MD", "ME", "GA", "NC", "SC", "FL", "TN", "KY"],
        "denver": ["CO", "UT", "ID", "MT", "WY", "NM", "AZ", "NV"],
        "boston": ["MA", "NY", "PA", "NJ", "VT", "RI", "MD", "ME", "CT", "NH"],
    }
    for org_key, values in value_lists.items():
        for index, value in enumerate(values):
            plan["value_list_items"].append({
                "org_id": orgs[org_key]["id"], "list_key": "customer.state",
                "value": value, "sort_order": index,
                "updated_by": people[org_key]["admins"][0]["id"],
                "created_at": _utc(today - timedelta(days=75), 14, 0),
            })

    for org_key, key, value in (
        (primary, "order_limit.ok", Decimal("3500.00")),
        (primary, "order_limit.shaky", Decimal("750.00")),
        (primary, "invoice.terms_days", Decimal("21")),
        ("denver", "order_limit.shaky", Decimal("600.00")),
        ("boston", "invoice.terms_days", Decimal("45")),
    ):
        plan["validation_settings"].append({
            "org_id": orgs[org_key]["id"], "setting_key": key, "value": value,
            "updated_by": people[org_key]["admins"][0]["id"],
            "created_at": _utc(today - timedelta(days=55), 15, 0),
            "updated_at": _utc(today - timedelta(days=55), 15, 0),
        })