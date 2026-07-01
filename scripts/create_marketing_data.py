"""
Marketing Business Area - Data Generation Script
Schema: SAMPLE_DW.MARKETING
Tables:
  - RAW_CAMPAIGNS        ~500 rows
  - RAW_CAMPAIGN_LEADS   ~100k rows
  - RAW_AD_SPEND         ~15k rows   (daily spend per campaign per channel)
"""

import random
from datetime import datetime, date, timedelta
import snowflake.connector
from faker import Faker

fake = Faker()
Faker.seed(77)
random.seed(77)

ACCOUNT   = "AFXNUJS-SG28711"
USER      = "tiagoOrtega"
PASSWORD  = "_.2sc7cU7DtcwcY"
ROLE      = "ACCOUNTADMIN"
WAREHOUSE = "PROFILER_APP"
DATABASE  = "SAMPLE_DW"
SCHEMA    = "MARKETING"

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

CAMPAIGN_TYPES   = ["EMAIL", "EMAIL", "SOCIAL", "SOCIAL", "SEARCH", "DISPLAY", "AFFILIATE", "INFLUENCER", "SMS", "PUSH"]
CAMPAIGN_GOALS   = ["BRAND_AWARENESS", "LEAD_GENERATION", "CONVERSION", "RETENTION", "CROSS_SELL", "WINBACK"]
CHANNELS         = ["FACEBOOK", "INSTAGRAM", "GOOGLE_SEARCH", "GOOGLE_DISPLAY", "TIKTOK",
                    "YOUTUBE", "EMAIL", "SMS", "PUSH_NOTIFICATION", "AFFILIATE", "PINTEREST"]
STATUSES_CAMP    = ["DRAFT", "ACTIVE", "ACTIVE", "ACTIVE", "PAUSED", "COMPLETED", "COMPLETED", "COMPLETED"]
LEAD_STATUSES    = ["NEW", "CONTACTED", "QUALIFIED", "CONVERTED", "DISQUALIFIED", "COLD"]
LEAD_SOURCES     = ["ORGANIC_SEARCH", "PAID_SEARCH", "SOCIAL_ORGANIC", "SOCIAL_PAID",
                    "EMAIL", "REFERRAL", "DIRECT", "AFFILIATE"]
DEVICES          = ["DESKTOP", "MOBILE", "TABLET", "MOBILE", "MOBILE"]

CAMPAIGN_NAMES = [
    "Spring Sale Blitz", "Summer Kickoff", "Back to School", "Fall Fashion", "Holiday Countdown",
    "Black Friday Preview", "Cyber Monday Rush", "Year End Clearance", "New Year New You",
    "Valentine's Day Love", "Mother's Day Gifts", "Father's Day Picks", "Easter Specials",
    "Loyalty Rewards Push", "Win-Back Inactive", "New Member Welcome", "Flash Sale Weekend",
    "Brand Awareness Q1", "Product Launch X100", "Influencer Collab Drop", "Referral Program",
    "Cart Abandonment", "Browse Abandonment", "Post-Purchase Upsell", "Birthday Campaign",
    "Anniversary Rewards", "Free Shipping Promo", "Bundle Deal Blast", "Clearance Finale",
    "VIP Exclusive Access", "Member Appreciation", "Double Points Event", "Price Drop Alert",
    "New Arrivals Blast", "Trending Now", "Best Sellers Push", "Last Chance",
    "Exclusive Preview", "App Download Push", "Loyalty Tier Upgrade",
]

DDL = """
CREATE SCHEMA IF NOT EXISTS {db}.{schema};

CREATE OR REPLACE TABLE {db}.{schema}.RAW_CAMPAIGNS (
    CAMPAIGN_ID          INTEGER          NOT NULL,
    CAMPAIGN_NAME        VARCHAR(200)     NOT NULL,
    CAMPAIGN_TYPE        VARCHAR(30),
    CAMPAIGN_GOAL        VARCHAR(50),
    TARGET_AUDIENCE      VARCHAR(200),
    START_DATE           DATE,
    END_DATE             DATE,
    STATUS               VARCHAR(20),
    BUDGET_USD           FLOAT,
    TARGET_LEADS         INTEGER,
    TARGET_CONVERSIONS   INTEGER,
    OWNER_EMAIL          VARCHAR(255),
    CREATED_AT           TIMESTAMP_NTZ    DEFAULT CURRENT_TIMESTAMP(),
    UPDATED_AT           TIMESTAMP_NTZ    DEFAULT CURRENT_TIMESTAMP(),
    PRIMARY KEY (CAMPAIGN_ID)
);

CREATE OR REPLACE TABLE {db}.{schema}.RAW_CAMPAIGN_LEADS (
    LEAD_ID              INTEGER          NOT NULL,
    CAMPAIGN_ID          INTEGER          NOT NULL,
    RETAIL_CUSTOMER_ID   INTEGER,
    FIRST_NAME           VARCHAR(100),
    LAST_NAME            VARCHAR(100),
    EMAIL                VARCHAR(255),
    PHONE                VARCHAR(30),
    LEAD_SOURCE          VARCHAR(50),
    LEAD_STATUS          VARCHAR(20),
    CHANNEL              VARCHAR(50),
    DEVICE_TYPE          VARCHAR(20),
    LEAD_CREATED_AT      TIMESTAMP_NTZ,
    FIRST_CONTACT_AT     TIMESTAMP_NTZ,
    CONVERSION_DATE      DATE,
    CONVERTED_AMOUNT     FLOAT,
    IS_CONVERTED         BOOLEAN          DEFAULT FALSE,
    UTM_SOURCE           VARCHAR(100),
    UTM_MEDIUM           VARCHAR(100),
    UTM_CAMPAIGN         VARCHAR(200),
    COUNTRY              VARCHAR(50),
    CREATED_AT           TIMESTAMP_NTZ    DEFAULT CURRENT_TIMESTAMP(),
    PRIMARY KEY (LEAD_ID)
);

CREATE OR REPLACE TABLE {db}.{schema}.RAW_AD_SPEND (
    SPEND_ID             INTEGER          NOT NULL,
    CAMPAIGN_ID          INTEGER          NOT NULL,
    CHANNEL              VARCHAR(50),
    SPEND_DATE           DATE             NOT NULL,
    IMPRESSIONS          INTEGER,
    CLICKS               INTEGER,
    SPEND_USD            FLOAT,
    CPM                  FLOAT,
    CPC                  FLOAT,
    CTR                  FLOAT,
    CREATED_AT           TIMESTAMP_NTZ    DEFAULT CURRENT_TIMESTAMP(),
    PRIMARY KEY (SPEND_ID)
);
""".format(db=DATABASE, schema=SCHEMA)

# ── generators ────────────────────────────────────────────────────────────────

def gen_campaigns(n=500):
    base_start = date(2020, 1, 1)
    base_end   = date(2025, 6, 30)
    rows = []
    for camp_id in range(1, n + 1):
        start_offset = random.randint(0, (base_end - base_start).days - 30)
        start_dt     = base_start + timedelta(days=start_offset)
        duration     = random.randint(7, 120)
        end_dt       = start_dt + timedelta(days=duration)
        budget       = round(random.uniform(5_000, 500_000), 2)
        ctype        = random.choice(CAMPAIGN_TYPES)
        goal         = random.choice(CAMPAIGN_GOALS)
        name_base    = random.choice(CAMPAIGN_NAMES)
        name         = f"{name_base} {camp_id}"
        now          = datetime.utcnow()
        rows.append((
            camp_id, name[:200], ctype, goal,
            f"Ages 25-45 {random.choice(['USA', 'Canada', 'Global'])}",
            start_dt, end_dt, random.choice(STATUSES_CAMP),
            budget,
            random.randint(100, 5_000),
            random.randint(10, 500),
            f"marketing{camp_id % 20}@company.com",
            now, now,
        ))
    return rows

def gen_leads(campaigns, n=100_000):
    camp_ids = [r[0] for r in campaigns]
    rows = []
    base_dt = datetime(2020, 1, 1)
    now     = datetime.utcnow()

    for lead_id in range(1, n + 1):
        camp_id   = random.choice(camp_ids)
        # 40% of leads link to a retail customer
        retail_id = random.randint(1, 100_000) if random.random() < 0.4 else None
        channel   = random.choice(CHANNELS)
        source    = random.choice(LEAD_SOURCES)
        status    = random.choice(LEAD_STATUSES)
        is_conv   = (status == "CONVERTED")
        lead_ts   = base_dt + timedelta(days=random.randint(0, (now.date() - base_dt.date()).days),
                                        seconds=random.randint(0, 86400))
        contact_ts = (lead_ts + timedelta(hours=random.randint(1, 72))) if status != "NEW" else None
        conv_date  = (lead_ts + timedelta(days=random.randint(1, 30))).date() if is_conv else None
        conv_amt   = round(random.uniform(20, 800), 2) if is_conv else None

        rows.append((
            lead_id, camp_id, retail_id,
            fake.first_name()[:100], fake.last_name()[:100],
            f"lead{lead_id}@example.com",
            fake.numerify("###-###-####"),
            source, status, channel,
            random.choice(DEVICES),
            lead_ts, contact_ts, conv_date, conv_amt, is_conv,
            source.lower(), channel.lower(), f"camp_{camp_id}",
            "USA", now,
        ))
        if lead_id % 10_000 == 0:
            print(f"  leads generated: {lead_id:,}")
    return rows

def gen_ad_spend(campaigns, n_target=15_000):
    rows = []
    spend_id = 1
    for camp in campaigns:
        camp_id    = camp[0]
        start_dt   = camp[5]   # START_DATE index in tuple (0=id,1=name,2=type,3=goal,4=audience,5=start)
        end_dt     = camp[6]   # END_DATE
        budget     = camp[8]   # BUDGET_USD
        if not start_dt or not end_dt:
            continue
        days = (end_dt - start_dt).days
        if days <= 0:
            continue
        channels_for_camp = random.sample(CHANNELS, k=random.randint(1, 4))
        daily_budget = budget / max(days, 1) / len(channels_for_camp)
        for ch in channels_for_camp:
            for day_offset in range(0, days, max(1, days // (n_target // len(campaigns)))):
                spend_date  = start_dt + timedelta(days=day_offset)
                spend       = round(daily_budget * random.uniform(0.7, 1.3), 2)
                impressions = int(spend * random.uniform(100, 1000))
                clicks      = int(impressions * random.uniform(0.005, 0.08))
                cpm         = round(spend / impressions * 1000, 4) if impressions else 0
                cpc         = round(spend / clicks, 4) if clicks else 0
                ctr         = round(clicks / impressions * 100, 4) if impressions else 0
                rows.append((spend_id, camp_id, ch, spend_date, impressions, clicks,
                             spend, cpm, cpc, ctr, datetime.utcnow()))
                spend_id += 1
        if spend_id > n_target * 2:
            break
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

    print("\nGenerating campaigns (500 rows)...")
    camp_rows = gen_campaigns(500)
    batch_insert(cur, f"{DATABASE}.{SCHEMA}.RAW_CAMPAIGNS",
                 ["CAMPAIGN_ID","CAMPAIGN_NAME","CAMPAIGN_TYPE","CAMPAIGN_GOAL",
                  "TARGET_AUDIENCE","START_DATE","END_DATE","STATUS","BUDGET_USD",
                  "TARGET_LEADS","TARGET_CONVERSIONS","OWNER_EMAIL","CREATED_AT","UPDATED_AT"],
                 camp_rows)
    print(f"  Loaded {len(camp_rows)} campaigns.")

    print("\nGenerating campaign leads (100,000 rows)...")
    lead_rows = gen_leads(camp_rows, 100_000)
    batch_insert(cur, f"{DATABASE}.{SCHEMA}.RAW_CAMPAIGN_LEADS",
                 ["LEAD_ID","CAMPAIGN_ID","RETAIL_CUSTOMER_ID","FIRST_NAME","LAST_NAME",
                  "EMAIL","PHONE","LEAD_SOURCE","LEAD_STATUS","CHANNEL","DEVICE_TYPE",
                  "LEAD_CREATED_AT","FIRST_CONTACT_AT","CONVERSION_DATE","CONVERTED_AMOUNT",
                  "IS_CONVERTED","UTM_SOURCE","UTM_MEDIUM","UTM_CAMPAIGN","COUNTRY","CREATED_AT"],
                 lead_rows)
    print(f"  Loaded {len(lead_rows):,} leads.")

    print("\nGenerating ad spend (~15,000 rows)...")
    spend_rows = gen_ad_spend(camp_rows, 15_000)
    batch_insert(cur, f"{DATABASE}.{SCHEMA}.RAW_AD_SPEND",
                 ["SPEND_ID","CAMPAIGN_ID","CHANNEL","SPEND_DATE","IMPRESSIONS","CLICKS",
                  "SPEND_USD","CPM","CPC","CTR","CREATED_AT"],
                 spend_rows)
    print(f"  Loaded {len(spend_rows):,} ad spend rows.")

    cur.close()
    conn.close()
    print("\nMarketing data generation complete.")

if __name__ == "__main__":
    main()
