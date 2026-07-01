"""
Supply Chain Business Area - Data Generation Script
Schema: SAMPLE_DW.SUPPLY_CHAIN
Tables:
  - RAW_SUPPLIERS        ~200 rows
  - RAW_INVENTORY        ~100k rows   (product x store snapshots)
  - RAW_PURCHASE_ORDERS  ~100k rows
"""

import random
from datetime import datetime, date, timedelta
import snowflake.connector
from faker import Faker

fake = Faker()
Faker.seed(55)
random.seed(55)

ACCOUNT   = "AFXNUJS-SG28711"
USER      = "tiagoOrtega"
PASSWORD  = "_.2sc7cU7DtcwcY"
ROLE      = "ACCOUNTADMIN"
WAREHOUSE = "PROFILER_APP"
DATABASE  = "SAMPLE_DW"
SCHEMA    = "SUPPLY_CHAIN"

BATCH = 5_000

# ── helpers ───────────────────────────────────────────────────────────────────

def batch_insert(cur, table, cols, rows):
    col_str = ", ".join(cols)
    placeholders = ", ".join(["%s"] * len(cols))
    sql = f"INSERT INTO {table} ({col_str}) VALUES ({placeholders})"
    for start in range(0, len(rows), BATCH):
        cur.executemany(sql, rows[start : start + BATCH])
        print(f"  ...{min(start + BATCH, len(rows)):,} / {len(rows):,}")

# ── domain data ───────────────────────────────────────────────────────────────

SUPPLIER_TYPES   = ["MANUFACTURER", "DISTRIBUTOR", "WHOLESALER", "IMPORTER", "DIRECT_BRAND"]
SUPPLIER_STATUS  = ["ACTIVE", "ACTIVE", "ACTIVE", "INACTIVE", "PROBATION"]
PAYMENT_TERMS    = ["NET_30", "NET_45", "NET_60", "NET_15", "NET_90", "IMMEDIATE"]
SHIPPING_METHODS = ["AIR", "SEA", "RAIL", "TRUCK", "COURIER"]
PO_STATUSES      = ["DRAFT", "SUBMITTED", "CONFIRMED", "SHIPPED", "RECEIVED", "PARTIAL", "CANCELLED"]
PRODUCT_CATS     = ["Electronics", "Clothing", "Home & Garden", "Sports", "Beauty",
                    "Toys & Games", "Books & Media", "Food & Beverage", "Automotive", "Office Supplies"]

COUNTRIES = ["USA", "China", "India", "Germany", "Japan", "South Korea", "Vietnam",
             "Mexico", "Canada", "Brazil", "UK", "France", "Italy", "Turkey", "Bangladesh"]

DDL = """
CREATE SCHEMA IF NOT EXISTS {db}.{schema};

CREATE OR REPLACE TABLE {db}.{schema}.RAW_SUPPLIERS (
    SUPPLIER_ID          INTEGER          NOT NULL,
    SUPPLIER_NAME        VARCHAR(200)     NOT NULL,
    SUPPLIER_TYPE        VARCHAR(30),
    CONTACT_NAME         VARCHAR(100),
    CONTACT_EMAIL        VARCHAR(255),
    CONTACT_PHONE        VARCHAR(30),
    COUNTRY              VARCHAR(50),
    CITY                 VARCHAR(100),
    PAYMENT_TERMS        VARCHAR(20),
    LEAD_TIME_DAYS       INTEGER,
    MINIMUM_ORDER_QTY    INTEGER,
    STATUS               VARCHAR(20),
    RATING               FLOAT,
    PREFERRED_SHIPPING   VARCHAR(20),
    ANNUAL_CONTRACT_VALUE FLOAT,
    ONBOARDING_DATE      DATE,
    CREATED_AT           TIMESTAMP_NTZ    DEFAULT CURRENT_TIMESTAMP(),
    UPDATED_AT           TIMESTAMP_NTZ    DEFAULT CURRENT_TIMESTAMP(),
    PRIMARY KEY (SUPPLIER_ID)
);

CREATE OR REPLACE TABLE {db}.{schema}.RAW_INVENTORY (
    INVENTORY_ID         INTEGER          NOT NULL,
    PRODUCT_ID           INTEGER          NOT NULL,
    STORE_ID             INTEGER          NOT NULL,
    QUANTITY_ON_HAND     INTEGER          NOT NULL,
    QUANTITY_RESERVED    INTEGER          DEFAULT 0,
    QUANTITY_IN_TRANSIT  INTEGER          DEFAULT 0,
    REORDER_POINT        INTEGER,
    REORDER_QUANTITY     INTEGER,
    UNIT_COST            FLOAT,
    INVENTORY_VALUE      FLOAT,
    LAST_RECEIVED_DATE   DATE,
    LAST_SOLD_DATE       DATE,
    IS_LOW_STOCK         BOOLEAN          DEFAULT FALSE,
    IS_OUT_OF_STOCK      BOOLEAN          DEFAULT FALSE,
    SNAPSHOT_DATE        DATE             NOT NULL,
    CREATED_AT           TIMESTAMP_NTZ    DEFAULT CURRENT_TIMESTAMP(),
    UPDATED_AT           TIMESTAMP_NTZ    DEFAULT CURRENT_TIMESTAMP(),
    PRIMARY KEY (INVENTORY_ID)
);

CREATE OR REPLACE TABLE {db}.{schema}.RAW_PURCHASE_ORDERS (
    PO_ID                INTEGER          NOT NULL,
    PO_NUMBER            VARCHAR(50)      NOT NULL,
    SUPPLIER_ID          INTEGER          NOT NULL,
    PRODUCT_ID           INTEGER          NOT NULL,
    STORE_ID             INTEGER          NOT NULL,
    ORDER_DATE           DATE             NOT NULL,
    EXPECTED_DELIVERY    DATE,
    ACTUAL_DELIVERY      DATE,
    QUANTITY_ORDERED     INTEGER,
    QUANTITY_RECEIVED    INTEGER,
    UNIT_COST            FLOAT,
    TOTAL_COST           FLOAT,
    STATUS               VARCHAR(20),
    SHIPPING_METHOD      VARCHAR(20),
    NOTES                VARCHAR(500),
    CREATED_AT           TIMESTAMP_NTZ    DEFAULT CURRENT_TIMESTAMP(),
    UPDATED_AT           TIMESTAMP_NTZ    DEFAULT CURRENT_TIMESTAMP(),
    PRIMARY KEY (PO_ID)
);
""".format(db=DATABASE, schema=SCHEMA)

# ── generators ────────────────────────────────────────────────────────────────

def gen_suppliers(n=200):
    rows = []
    for sup_id in range(1, n + 1):
        country = random.choice(COUNTRIES)
        onboard = date(2015, 1, 1) + timedelta(days=random.randint(0, 3_000))
        now = datetime.utcnow()
        company = fake.company()[:200]
        rows.append((
            sup_id,
            company,
            random.choice(SUPPLIER_TYPES),
            f"{fake.first_name()} {fake.last_name()}"[:100],
            f"supplier{sup_id}@{fake.domain_name()}",
            fake.numerify("+1-###-###-####"),
            country,
            fake.city()[:100],
            random.choice(PAYMENT_TERMS),
            random.randint(5, 90),
            random.randint(50, 5_000),
            random.choice(SUPPLIER_STATUS),
            round(random.uniform(1.0, 5.0), 1),
            random.choice(SHIPPING_METHODS),
            round(random.uniform(50_000, 5_000_000), 2),
            onboard,
            now, now,
        ))
    return rows

def gen_inventory(n=100_000):
    snapshot = date(2025, 6, 30)
    rows = []
    for inv_id in range(1, n + 1):
        product_id = random.randint(1, 5_000)
        store_id   = random.randint(1, 500)
        qty_hand   = random.randint(0, 1_000)
        qty_res    = min(qty_hand, random.randint(0, 50))
        qty_transit= random.randint(0, 200)
        reorder_pt = random.randint(10, 100)
        reorder_q  = random.randint(50, 500)
        unit_cost  = round(random.uniform(0.5, 500), 2)
        inv_value  = round(qty_hand * unit_cost, 2)
        is_low     = qty_hand <= reorder_pt
        is_oos     = qty_hand == 0

        last_recv  = snapshot - timedelta(days=random.randint(1, 90))
        last_sold  = snapshot - timedelta(days=random.randint(0, 30))
        now = datetime.utcnow()
        rows.append((
            inv_id, product_id, store_id,
            qty_hand, qty_res, qty_transit,
            reorder_pt, reorder_q, unit_cost, inv_value,
            last_recv, last_sold, is_low, is_oos,
            snapshot, now, now,
        ))
        if inv_id % 10_000 == 0:
            print(f"  inventory rows generated: {inv_id:,}")
    return rows

def gen_purchase_orders(n=100_000):
    start_dt = date(2021, 1, 1)
    end_dt   = date(2025, 6, 30)
    rows = []
    for po_id in range(1, n + 1):
        supplier_id = random.randint(1, 200)
        product_id  = random.randint(1, 5_000)
        store_id    = random.randint(1, 500)
        order_date  = start_dt + timedelta(days=random.randint(0, (end_dt - start_dt).days))
        lead_days   = random.randint(5, 90)
        exp_deliv   = order_date + timedelta(days=lead_days)
        status      = random.choice(PO_STATUSES)
        act_deliv   = None
        qty_recv    = 0
        if status in ("RECEIVED", "PARTIAL"):
            delay       = random.randint(-5, 20)
            act_deliv   = exp_deliv + timedelta(days=delay)
        qty_ord = random.randint(10, 1_000)
        if status == "RECEIVED":
            qty_recv = qty_ord
        elif status == "PARTIAL":
            qty_recv = random.randint(1, qty_ord - 1)
        unit_cost  = round(random.uniform(0.5, 500), 2)
        total_cost = round(qty_ord * unit_cost, 2)
        po_number  = f"PO-{order_date.year}-{po_id:07d}"
        now = datetime.utcnow()
        rows.append((
            po_id, po_number, supplier_id, product_id, store_id,
            order_date, exp_deliv, act_deliv,
            qty_ord, qty_recv, unit_cost, total_cost,
            status, random.choice(SHIPPING_METHODS),
            f"Auto-generated PO for product {product_id}",
            now, now,
        ))
        if po_id % 10_000 == 0:
            print(f"  PO rows generated: {po_id:,}")
    return rows

# ── main ──────────────────────────────────────────────────────────────────────

def main():
    print("Connecting to Snowflake...")
    conn = snowflake.connector.connect(
        account=ACCOUNT, user=USER, password=PASSWORD,
        role=ROLE, warehouse=WAREHOUSE, database=DATABASE,
    )
    cur = conn.cursor()

    print("Creating schema and tables...")
    for stmt in DDL.strip().split(";"):
        stmt = stmt.strip()
        if stmt:
            cur.execute(stmt)

    print("\nGenerating suppliers (200 rows)...")
    sup_rows = gen_suppliers(200)
    batch_insert(cur, f"{DATABASE}.{SCHEMA}.RAW_SUPPLIERS",
                 ["SUPPLIER_ID","SUPPLIER_NAME","SUPPLIER_TYPE","CONTACT_NAME","CONTACT_EMAIL",
                  "CONTACT_PHONE","COUNTRY","CITY","PAYMENT_TERMS","LEAD_TIME_DAYS",
                  "MINIMUM_ORDER_QTY","STATUS","RATING","PREFERRED_SHIPPING",
                  "ANNUAL_CONTRACT_VALUE","ONBOARDING_DATE","CREATED_AT","UPDATED_AT"],
                 sup_rows)
    print(f"  Loaded {len(sup_rows)} suppliers.")

    print("\nGenerating inventory (100,000 rows)...")
    inv_rows = gen_inventory(100_000)
    batch_insert(cur, f"{DATABASE}.{SCHEMA}.RAW_INVENTORY",
                 ["INVENTORY_ID","PRODUCT_ID","STORE_ID","QUANTITY_ON_HAND","QUANTITY_RESERVED",
                  "QUANTITY_IN_TRANSIT","REORDER_POINT","REORDER_QUANTITY","UNIT_COST",
                  "INVENTORY_VALUE","LAST_RECEIVED_DATE","LAST_SOLD_DATE","IS_LOW_STOCK",
                  "IS_OUT_OF_STOCK","SNAPSHOT_DATE","CREATED_AT","UPDATED_AT"],
                 inv_rows)
    print(f"  Loaded {len(inv_rows):,} inventory rows.")

    print("\nGenerating purchase orders (100,000 rows)...")
    po_rows = gen_purchase_orders(100_000)
    batch_insert(cur, f"{DATABASE}.{SCHEMA}.RAW_PURCHASE_ORDERS",
                 ["PO_ID","PO_NUMBER","SUPPLIER_ID","PRODUCT_ID","STORE_ID","ORDER_DATE",
                  "EXPECTED_DELIVERY","ACTUAL_DELIVERY","QUANTITY_ORDERED","QUANTITY_RECEIVED",
                  "UNIT_COST","TOTAL_COST","STATUS","SHIPPING_METHOD","NOTES",
                  "CREATED_AT","UPDATED_AT"],
                 po_rows)
    print(f"  Loaded {len(po_rows):,} purchase order rows.")

    cur.close()
    conn.close()
    print("\nSupply Chain data generation complete.")

if __name__ == "__main__":
    main()
