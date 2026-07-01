"""
create_sample_data.py
---------------------
Creates and populates the RETAIL source tables in Snowflake with realistic
synthetic data using the Faker library.

Tables created (all in SAMPLE_DW.RETAIL):
  - RAW_CUSTOMERS   : 100 000 rows
  - RAW_PRODUCTS    :   5 000 rows
  - RAW_STORES      :     500 rows
  - RAW_ORDERS      : 150 000 rows
  - RAW_ORDER_ITEMS : 400 000 rows  (avg ~2.7 items / order)

Usage:
  python scripts/create_sample_data.py

The script is idempotent: it drops and re-creates each table on every run.
"""

import random
import itertools
from datetime import datetime, timedelta, date

import snowflake.connector
from faker import Faker

# ── Snowflake connection ────────────────────────────────────────────────────
SNOWFLAKE = dict(
    account   = "AFXNUJS-SG28711",
    user      = "tiagoOrtega",
    password  = "_.2sc7cU7DtcwcY",
    role      = "ACCOUNTADMIN",
    database  = "SAMPLE_DW",
    schema    = "RETAIL",
    warehouse = "PROFILER_APP",
)

# ── Volume constants ────────────────────────────────────────────────────────
N_CUSTOMERS   = 100_000
N_PRODUCTS    =   5_000
N_STORES      =     500
N_ORDERS      = 150_000
BATCH         =   5_000   # rows per INSERT batch

fake = Faker("en_US")
Faker.seed(42)
random.seed(42)

# ── Helpers ─────────────────────────────────────────────────────────────────

def rand_date(start: date, end: date) -> date:
    delta = (end - start).days
    return start + timedelta(days=random.randint(0, delta))


def chunks(lst, n):
    for i in range(0, len(lst), n):
        yield lst[i : i + n]


def execute_batch(cur, sql: str, rows: list[tuple]) -> None:
    cur.executemany(sql, rows)


def now_ts() -> str:
    return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")


# ── DDL ──────────────────────────────────────────────────────────────────────

DDL = {
    "RAW_CUSTOMERS": """
        CREATE OR REPLACE TABLE RAW_CUSTOMERS (
            CUSTOMER_ID       INTEGER        NOT NULL PRIMARY KEY,
            FIRST_NAME        VARCHAR(100)   NOT NULL,
            LAST_NAME         VARCHAR(100)   NOT NULL,
            EMAIL             VARCHAR(255)   NOT NULL UNIQUE,
            PHONE             VARCHAR(30),
            DATE_OF_BIRTH     DATE,
            GENDER            VARCHAR(10),
            CITY              VARCHAR(100),
            STATE             VARCHAR(100),
            COUNTRY           VARCHAR(50),
            POSTAL_CODE       VARCHAR(20),
            LOYALTY_TIER      VARCHAR(20),
            REGISTRATION_DATE DATE,
            IS_ACTIVE         BOOLEAN        DEFAULT TRUE,
            CREATED_AT        TIMESTAMP_NTZ  DEFAULT CURRENT_TIMESTAMP(),
            UPDATED_AT        TIMESTAMP_NTZ  DEFAULT CURRENT_TIMESTAMP()
        )
    """,

    "RAW_PRODUCTS": """
        CREATE OR REPLACE TABLE RAW_PRODUCTS (
            PRODUCT_ID    INTEGER        NOT NULL PRIMARY KEY,
            SKU           VARCHAR(50)    NOT NULL UNIQUE,
            PRODUCT_NAME  VARCHAR(255)   NOT NULL,
            CATEGORY      VARCHAR(100),
            SUBCATEGORY   VARCHAR(100),
            BRAND         VARCHAR(100),
            UNIT_COST     NUMBER(18,4),
            UNIT_PRICE    NUMBER(18,4),
            WEIGHT_KG     NUMBER(10,3),
            IS_ACTIVE     BOOLEAN        DEFAULT TRUE,
            LAUNCH_DATE   DATE,
            CREATED_AT    TIMESTAMP_NTZ  DEFAULT CURRENT_TIMESTAMP(),
            UPDATED_AT    TIMESTAMP_NTZ  DEFAULT CURRENT_TIMESTAMP()
        )
    """,

    "RAW_STORES": """
        CREATE OR REPLACE TABLE RAW_STORES (
            STORE_ID      INTEGER        NOT NULL PRIMARY KEY,
            STORE_CODE    VARCHAR(20)    NOT NULL UNIQUE,
            STORE_NAME    VARCHAR(255)   NOT NULL,
            STORE_TYPE    VARCHAR(20),
            CITY          VARCHAR(100),
            STATE         VARCHAR(100),
            COUNTRY       VARCHAR(50),
            POSTAL_CODE   VARCHAR(20),
            OPEN_DATE     DATE,
            IS_ACTIVE     BOOLEAN        DEFAULT TRUE,
            CREATED_AT    TIMESTAMP_NTZ  DEFAULT CURRENT_TIMESTAMP(),
            UPDATED_AT    TIMESTAMP_NTZ  DEFAULT CURRENT_TIMESTAMP()
        )
    """,

    "RAW_ORDERS": """
        CREATE OR REPLACE TABLE RAW_ORDERS (
            ORDER_ID                  INTEGER        NOT NULL PRIMARY KEY,
            CUSTOMER_ID               INTEGER        NOT NULL,
            STORE_ID                  INTEGER        NOT NULL,
            ORDER_DATE                DATE           NOT NULL,
            ORDER_STATUS              VARCHAR(20),
            PAYMENT_METHOD            VARCHAR(30),
            SHIPPING_ADDRESS_CITY     VARCHAR(100),
            SHIPPING_ADDRESS_STATE    VARCHAR(100),
            SHIPPING_ADDRESS_COUNTRY  VARCHAR(50),
            SUBTOTAL_AMOUNT           NUMBER(18,4),
            DISCOUNT_AMOUNT           NUMBER(18,4),
            TAX_AMOUNT                NUMBER(18,4),
            TOTAL_AMOUNT              NUMBER(18,4),
            CREATED_AT                TIMESTAMP_NTZ  DEFAULT CURRENT_TIMESTAMP(),
            UPDATED_AT                TIMESTAMP_NTZ  DEFAULT CURRENT_TIMESTAMP()
        )
    """,

    "RAW_ORDER_ITEMS": """
        CREATE OR REPLACE TABLE RAW_ORDER_ITEMS (
            ORDER_ITEM_ID   INTEGER        NOT NULL PRIMARY KEY,
            ORDER_ID        INTEGER        NOT NULL,
            PRODUCT_ID      INTEGER        NOT NULL,
            QUANTITY        INTEGER        NOT NULL,
            UNIT_PRICE      NUMBER(18,4),
            DISCOUNT_AMOUNT NUMBER(18,4),
            LINE_TOTAL      NUMBER(18,4),
            CREATED_AT      TIMESTAMP_NTZ  DEFAULT CURRENT_TIMESTAMP(),
            UPDATED_AT      TIMESTAMP_NTZ  DEFAULT CURRENT_TIMESTAMP()
        )
    """,
}

# ── Data generators ──────────────────────────────────────────────────────────

GENDERS       = ["M", "F", "OTHER"]
GENDER_W      = [0.48, 0.48, 0.04]
LOYALTY_TIERS = ["BRONZE", "SILVER", "GOLD", "PLATINUM"]
LOYALTY_W     = [0.50, 0.30, 0.15, 0.05]
STORE_TYPES   = ["PHYSICAL", "ONLINE", "KIOSK"]
STORE_W       = [0.65, 0.25, 0.10]
STATUSES      = ["PENDING", "CONFIRMED", "SHIPPED", "DELIVERED", "CANCELLED", "RETURNED"]
STATUS_W      = [0.05, 0.10, 0.15, 0.60, 0.07, 0.03]
PAYMENTS      = ["CREDIT_CARD", "DEBIT_CARD", "PAYPAL", "APPLE_PAY", "CASH"]
PAYMENT_W     = [0.40, 0.25, 0.15, 0.10, 0.10]

CATEGORIES = {
    "Electronics":   ["Smartphones", "Laptops", "Accessories", "Audio", "Cameras"],
    "Clothing":      ["Men", "Women", "Kids", "Sports", "Footwear"],
    "Home & Garden": ["Furniture", "Kitchen", "Tools", "Decor", "Bedding"],
    "Sports":        ["Fitness", "Outdoor", "Team Sports", "Water Sports", "Cycling"],
    "Food & Beverage": ["Snacks", "Beverages", "Organic", "Frozen", "Dairy"],
}
BRANDS = [
    "ApexBrand", "NovaTech", "PrimeLine", "EcoWave", "UrbanEdge",
    "StellarGear", "NexaStyle", "PureForm", "ZenCraft", "BoldMark",
]


def gen_customers(n: int) -> list[tuple]:
    rows = []
    emails = set()
    for i in range(1, n + 1):
        first  = fake.first_name()
        last   = fake.last_name()
        email  = f"{first.lower()}.{last.lower()}{i}@{fake.free_email_domain()}"
        while email in emails:
            email = f"{first.lower()}.{last.lower()}{i}_{random.randint(1,9999)}@{fake.free_email_domain()}"
        emails.add(email)
        dob    = rand_date(date(1950, 1, 1), date(2005, 12, 31))
        reg    = rand_date(date(2018, 1, 1), date(2025, 12, 31))
        ts     = now_ts()
        rows.append((
            i,
            first, last, email,
            fake.numerify("(###) ###-####"),
            dob.isoformat(),
            random.choices(GENDERS, GENDER_W)[0],
            fake.city(), fake.state(), "US",
            fake.zipcode(),
            random.choices(LOYALTY_TIERS, LOYALTY_W)[0],
            reg.isoformat(),
            random.random() > 0.05,
            ts, ts,
        ))
    return rows


def gen_products(n: int) -> list[tuple]:
    rows = []
    for i in range(1, n + 1):
        cat   = random.choice(list(CATEGORIES.keys()))
        subcat = random.choice(CATEGORIES[cat])
        brand  = random.choice(BRANDS)
        cost   = round(random.uniform(2, 800), 4)
        price  = round(cost * random.uniform(1.2, 3.5), 4)
        launch = rand_date(date(2018, 1, 1), date(2025, 6, 30))
        ts     = now_ts()
        rows.append((
            i,
            f"SKU-{i:07d}",
            f"{brand} {subcat} {fake.word().title()}",
            cat, subcat, brand,
            cost, price,
            round(random.uniform(0.05, 30), 3),
            random.random() > 0.08,
            launch.isoformat(),
            ts, ts,
        ))
    return rows


def gen_stores(n: int) -> list[tuple]:
    rows = []
    for i in range(1, n + 1):
        stype  = random.choices(STORE_TYPES, STORE_W)[0]
        open_d = rand_date(date(2010, 1, 1), date(2024, 12, 31))
        ts     = now_ts()
        rows.append((
            i,
            f"STR-{i:05d}",
            f"{fake.city()} {stype.title()} Store",
            stype,
            fake.city(), fake.state(), "US",
            fake.zipcode(),
            open_d.isoformat(),
            random.random() > 0.10,
            ts, ts,
        ))
    return rows


def gen_orders(n: int, max_cust: int, max_store: int) -> tuple[list[tuple], list[int]]:
    """Returns (order_rows, list_of_order_ids)."""
    rows = []
    order_ids = []
    for i in range(1, n + 1):
        cust_id  = random.randint(1, max_cust)
        store_id = random.randint(1, max_store)
        ord_date = rand_date(date(2020, 1, 1), date(2025, 12, 31))
        status   = random.choices(STATUSES, STATUS_W)[0]
        payment  = random.choices(PAYMENTS, PAYMENT_W)[0]
        subtotal = round(random.uniform(5, 2000), 4)
        discount = round(subtotal * random.choice([0, 0, 0, 0.05, 0.10, 0.15, 0.20]), 4)
        tax      = round((subtotal - discount) * 0.08, 4)
        total    = round(subtotal - discount + tax, 4)
        ts       = now_ts()
        rows.append((
            i,
            cust_id, store_id,
            ord_date.isoformat(),
            status, payment,
            fake.city(), fake.state(), "US",
            subtotal, discount, tax, total,
            ts, ts,
        ))
        order_ids.append(i)
    return rows, order_ids


def gen_order_items(order_ids: list[int], max_product: int) -> list[tuple]:
    rows = []
    item_id = 1
    for oid in order_ids:
        n_items = random.choices([1, 2, 3, 4, 5], [0.35, 0.30, 0.20, 0.10, 0.05])[0]
        products_used = random.sample(range(1, max_product + 1), min(n_items, max_product))
        for pid in products_used:
            qty     = random.randint(1, 5)
            uprice  = round(random.uniform(2, 800), 4)
            disc    = round(uprice * qty * random.choice([0, 0, 0, 0.05, 0.10, 0.15]), 4)
            total   = round(uprice * qty - disc, 4)
            ts      = now_ts()
            rows.append((item_id, oid, pid, qty, uprice, disc, total, ts, ts))
            item_id += 1
    return rows


# ── Insert helpers ───────────────────────────────────────────────────────────

INSERT_SQL = {
    "RAW_CUSTOMERS": """
        INSERT INTO RAW_CUSTOMERS
            (CUSTOMER_ID,FIRST_NAME,LAST_NAME,EMAIL,PHONE,DATE_OF_BIRTH,GENDER,
             CITY,STATE,COUNTRY,POSTAL_CODE,LOYALTY_TIER,REGISTRATION_DATE,
             IS_ACTIVE,CREATED_AT,UPDATED_AT)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """,
    "RAW_PRODUCTS": """
        INSERT INTO RAW_PRODUCTS
            (PRODUCT_ID,SKU,PRODUCT_NAME,CATEGORY,SUBCATEGORY,BRAND,
             UNIT_COST,UNIT_PRICE,WEIGHT_KG,IS_ACTIVE,LAUNCH_DATE,CREATED_AT,UPDATED_AT)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """,
    "RAW_STORES": """
        INSERT INTO RAW_STORES
            (STORE_ID,STORE_CODE,STORE_NAME,STORE_TYPE,CITY,STATE,COUNTRY,
             POSTAL_CODE,OPEN_DATE,IS_ACTIVE,CREATED_AT,UPDATED_AT)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """,
    "RAW_ORDERS": """
        INSERT INTO RAW_ORDERS
            (ORDER_ID,CUSTOMER_ID,STORE_ID,ORDER_DATE,ORDER_STATUS,PAYMENT_METHOD,
             SHIPPING_ADDRESS_CITY,SHIPPING_ADDRESS_STATE,SHIPPING_ADDRESS_COUNTRY,
             SUBTOTAL_AMOUNT,DISCOUNT_AMOUNT,TAX_AMOUNT,TOTAL_AMOUNT,CREATED_AT,UPDATED_AT)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """,
    "RAW_ORDER_ITEMS": """
        INSERT INTO RAW_ORDER_ITEMS
            (ORDER_ITEM_ID,ORDER_ID,PRODUCT_ID,QUANTITY,UNIT_PRICE,
             DISCOUNT_AMOUNT,LINE_TOTAL,CREATED_AT,UPDATED_AT)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """,
}


def load_table(cur, table: str, rows: list[tuple]) -> None:
    sql = INSERT_SQL[table]
    total = len(rows)
    for idx, batch in enumerate(chunks(rows, BATCH), 1):
        cur.executemany(sql, batch)
        print(f"  [{table}] batch {idx} / {-(-total // BATCH)} — {idx * BATCH:,} rows inserted")


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    print("Connecting to Snowflake ...")
    conn = snowflake.connector.connect(**SNOWFLAKE)
    cur  = conn.cursor()

    # Create tables
    print("\nCreating tables ...")
    for table, ddl in DDL.items():
        cur.execute(ddl)
        print(f"  OK {table}")

    # Customers
    print(f"\nGenerating {N_CUSTOMERS:,} customers ...")
    customers = gen_customers(N_CUSTOMERS)
    load_table(cur, "RAW_CUSTOMERS", customers)
    conn.commit()
    print(f"  OK RAW_CUSTOMERS -- {N_CUSTOMERS:,} rows")

    # Products
    print(f"\nGenerating {N_PRODUCTS:,} products ...")
    products = gen_products(N_PRODUCTS)
    load_table(cur, "RAW_PRODUCTS", products)
    conn.commit()
    print(f"  OK RAW_PRODUCTS -- {N_PRODUCTS:,} rows")

    # Stores
    print(f"\nGenerating {N_STORES:,} stores ...")
    stores = gen_stores(N_STORES)
    load_table(cur, "RAW_STORES", stores)
    conn.commit()
    print(f"  OK RAW_STORES -- {N_STORES:,} rows")

    # Orders
    print(f"\nGenerating {N_ORDERS:,} orders ...")
    orders, order_ids = gen_orders(N_ORDERS, N_CUSTOMERS, N_STORES)
    load_table(cur, "RAW_ORDERS", orders)
    conn.commit()
    print(f"  OK RAW_ORDERS -- {N_ORDERS:,} rows")

    # Order items
    print(f"\nGenerating order items for {N_ORDERS:,} orders ...")
    items = gen_order_items(order_ids, N_PRODUCTS)
    load_table(cur, "RAW_ORDER_ITEMS", items)
    conn.commit()
    print(f"  OK RAW_ORDER_ITEMS -- {len(items):,} rows")

    cur.close()
    conn.close()
    print("\nDone! All source tables are ready.")


if __name__ == "__main__":
    main()
