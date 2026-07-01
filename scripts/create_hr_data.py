"""
HR Business Area - Data Generation Script
Schema: SAMPLE_DW.HR
Tables:
  - RAW_DEPARTMENTS   ~50 rows
  - RAW_EMPLOYEES     ~100k rows
  - RAW_PERFORMANCE_REVIEWS ~200k rows
"""

import random
from datetime import datetime, date, timedelta
import snowflake.connector
from faker import Faker

fake = Faker()
Faker.seed(99)
random.seed(99)

ACCOUNT   = "AFXNUJS-SG28711"
USER      = "tiagoOrtega"
PASSWORD  = "_.2sc7cU7DtcwcY"
ROLE      = "ACCOUNTADMIN"
WAREHOUSE = "PROFILER_APP"
DATABASE  = "SAMPLE_DW"
SCHEMA    = "HR"

BATCH     = 5_000

# ── helpers ───────────────────────────────────────────────────────────────────

def execute(cur, sql):
    cur.execute(sql)

def batch_insert(cur, table, cols, rows):
    col_str  = ", ".join(cols)
    placeholders = ", ".join(["%s"] * len(cols))
    sql = f"INSERT INTO {table} ({col_str}) VALUES ({placeholders})"
    for start in range(0, len(rows), BATCH):
        cur.executemany(sql, rows[start : start + BATCH])
        print(f"  ...{min(start + BATCH, len(rows)):,} / {len(rows):,}")

# ── domain data ───────────────────────────────────────────────────────────────

DEPARTMENTS = [
    (1,  "Executive Leadership", "C-Suite",        None),
    (2,  "Finance",              "Corporate",       1),
    (3,  "Legal & Compliance",   "Corporate",       1),
    (4,  "Human Resources",      "Corporate",       1),
    (5,  "IT & Technology",      "Corporate",       1),
    (6,  "Retail Operations",    "Operations",      1),
    (7,  "Supply Chain",         "Operations",      1),
    (8,  "Marketing",            "Commercial",      1),
    (9,  "Sales",                "Commercial",      1),
    (10, "Customer Service",     "Commercial",      1),
    (11, "Product Management",   "Commercial",      1),
    (12, "Data & Analytics",     "IT & Technology", 5),
    (13, "Cybersecurity",        "IT & Technology", 5),
    (14, "Infrastructure",       "IT & Technology", 5),
    (15, "Software Engineering", "IT & Technology", 5),
    (16, "Payroll",              "Finance",         2),
    (17, "Accounting",           "Finance",         2),
    (18, "Treasury",             "Finance",         2),
    (19, "Tax",                  "Finance",         2),
    (20, "Audit",                "Finance",         2),
    (21, "Store Operations",     "Retail Operations", 6),
    (22, "Visual Merchandising", "Retail Operations", 6),
    (23, "Loss Prevention",      "Retail Operations", 6),
    (24, "Logistics",            "Supply Chain",    7),
    (25, "Procurement",          "Supply Chain",    7),
    (26, "Warehouse",            "Supply Chain",    7),
    (27, "Inventory Control",    "Supply Chain",    7),
    (28, "Brand Marketing",      "Marketing",       8),
    (29, "Digital Marketing",    "Marketing",       8),
    (30, "Market Research",      "Marketing",       8),
    (31, "Public Relations",     "Marketing",       8),
    (32, "Inside Sales",         "Sales",           9),
    (33, "Field Sales",          "Sales",           9),
    (34, "Account Management",   "Sales",           9),
    (35, "Customer Success",     "Customer Service", 10),
    (36, "Technical Support",    "Customer Service", 10),
    (37, "Returns & Refunds",    "Customer Service", 10),
    (38, "Category Management",  "Product Management", 11),
    (39, "Pricing",              "Product Management", 11),
    (40, "Vendor Relations",     "Product Management", 11),
    (41, "BI & Reporting",       "Data & Analytics", 12),
    (42, "Data Engineering",     "Data & Analytics", 12),
    (43, "Data Science",         "Data & Analytics", 12),
    (44, "Quality Assurance",    "Software Engineering", 15),
    (45, "DevOps",               "Software Engineering", 15),
    (46, "Mobile Development",   "Software Engineering", 15),
    (47, "Backend Development",  "Software Engineering", 15),
    (48, "Frontend Development", "Software Engineering", 15),
    (49, "Network Operations",   "Infrastructure",  14),
    (50, "Cloud Services",       "Infrastructure",  14),
]

JOB_TITLES = {
    1:  ["Chief Executive Officer"],
    2:  ["CFO", "Finance Manager", "Financial Analyst", "Finance Specialist"],
    3:  ["Chief Legal Officer", "Legal Counsel", "Compliance Analyst"],
    4:  ["CHRO", "HR Manager", "HR Business Partner", "HR Coordinator", "Recruiter"],
    5:  ["CTO", "IT Director", "IT Manager"],
    6:  ["VP Retail Operations", "Regional Manager", "Store Manager", "Assistant Manager"],
    7:  ["VP Supply Chain", "Supply Chain Director", "Supply Chain Manager"],
    8:  ["CMO", "Marketing Director", "Marketing Manager", "Marketing Coordinator"],
    9:  ["VP Sales", "Sales Director", "Sales Manager", "Sales Representative"],
    10: ["Director Customer Service", "CS Manager", "CS Representative", "CS Specialist"],
    11: ["VP Product", "Product Manager", "Product Analyst"],
    12: ["Chief Data Officer", "Data Director", "Analytics Manager"],
    13: ["CISO", "Security Director", "Security Engineer"],
    14: ["Infrastructure Director", "Systems Engineer"],
    15: ["VP Engineering", "Engineering Manager", "Senior Developer", "Developer"],
    16: ["Payroll Manager", "Payroll Specialist"],
    17: ["Controller", "Accounting Manager", "Accountant"],
    18: ["Treasurer", "Treasury Analyst"],
    19: ["Tax Director", "Tax Analyst"],
    20: ["Audit Manager", "Internal Auditor"],
    21: ["Operations Manager", "Shift Supervisor", "Floor Associate"],
    22: ["Visual Merchandising Manager", "VM Specialist"],
    23: ["Loss Prevention Manager", "LP Investigator"],
    24: ["Logistics Manager", "Logistics Coordinator", "Driver"],
    25: ["Procurement Manager", "Buyer", "Procurement Analyst"],
    26: ["Warehouse Manager", "Warehouse Supervisor", "Warehouse Associate"],
    27: ["Inventory Manager", "Inventory Analyst"],
    28: ["Brand Manager", "Brand Strategist"],
    29: ["Digital Marketing Manager", "SEO Specialist", "SEM Specialist"],
    30: ["Research Director", "Market Research Analyst"],
    31: ["PR Director", "PR Manager", "PR Coordinator"],
    32: ["Inside Sales Manager", "Inside Sales Representative"],
    33: ["Field Sales Manager", "Territory Representative"],
    34: ["Account Manager", "Key Account Manager"],
    35: ["Customer Success Manager", "CS Specialist"],
    36: ["Technical Support Manager", "Support Engineer"],
    37: ["Returns Manager", "Returns Specialist"],
    38: ["Category Manager", "Category Analyst"],
    39: ["Pricing Manager", "Pricing Analyst"],
    40: ["Vendor Relations Manager", "Vendor Coordinator"],
    41: ["BI Manager", "BI Developer", "Reporting Analyst"],
    42: ["Data Engineering Manager", "Data Engineer", "ETL Developer"],
    43: ["Data Science Manager", "Data Scientist", "ML Engineer"],
    44: ["QA Manager", "QA Engineer", "Test Analyst"],
    45: ["DevOps Manager", "DevOps Engineer", "SRE"],
    46: ["Mobile Dev Manager", "iOS Developer", "Android Developer"],
    47: ["Backend Manager", "Senior Backend Engineer", "Backend Engineer"],
    48: ["Frontend Manager", "Senior Frontend Engineer", "Frontend Engineer"],
    49: ["NOC Manager", "Network Engineer"],
    50: ["Cloud Manager", "Cloud Engineer", "Cloud Architect"],
}

SALARY_BANDS = {
    "C-Suite":           (250_000, 500_000),
    "Corporate":         (60_000,  200_000),
    "Operations":        (40_000,  150_000),
    "Commercial":        (45_000,  150_000),
    "IT & Technology":   (70_000,  200_000),
    "Finance":           (55_000,  180_000),
    "Retail Operations": (35_000,  100_000),
    "Supply Chain":      (40_000,  120_000),
    "Marketing":         (50_000,  160_000),
    "Sales":             (45_000,  130_000),
    "Customer Service":  (35_000,  80_000),
    "Product Management":(65_000,  180_000),
    "Data & Analytics":  (80_000,  220_000),
    "Software Engineering":(75_000,220_000),
    "Infrastructure":    (70_000,  180_000),
}

EMPLOYMENT_TYPES = ["FULL_TIME", "FULL_TIME", "FULL_TIME", "PART_TIME", "CONTRACT"]
STATUSES         = ["ACTIVE", "ACTIVE", "ACTIVE", "ACTIVE", "ACTIVE", "INACTIVE", "ON_LEAVE"]
REVIEW_TYPES     = ["ANNUAL", "ANNUAL", "SEMI_ANNUAL", "QUARTERLY", "PROBATION_END"]
RATINGS          = [1, 2, 3, 3, 4, 4, 4, 5]
RATING_LABELS    = {1: "Unsatisfactory", 2: "Needs Improvement", 3: "Meets Expectations",
                    4: "Exceeds Expectations", 5: "Outstanding"}

# ── DDL ───────────────────────────────────────────────────────────────────────

DDL = """
CREATE SCHEMA IF NOT EXISTS {db}.{schema};

CREATE OR REPLACE TABLE {db}.{schema}.RAW_DEPARTMENTS (
    DEPARTMENT_ID        INTEGER          NOT NULL,
    DEPARTMENT_NAME      VARCHAR(100)     NOT NULL,
    DEPARTMENT_CATEGORY  VARCHAR(100),
    PARENT_DEPT_ID       INTEGER,
    HEADCOUNT_BUDGET     INTEGER,
    OPEX_BUDGET          FLOAT,
    CREATED_AT           TIMESTAMP_NTZ    DEFAULT CURRENT_TIMESTAMP(),
    UPDATED_AT           TIMESTAMP_NTZ    DEFAULT CURRENT_TIMESTAMP(),
    PRIMARY KEY (DEPARTMENT_ID)
);

CREATE OR REPLACE TABLE {db}.{schema}.RAW_EMPLOYEES (
    EMPLOYEE_ID          INTEGER          NOT NULL,
    FIRST_NAME           VARCHAR(100)     NOT NULL,
    LAST_NAME            VARCHAR(100)     NOT NULL,
    EMAIL                VARCHAR(255)     NOT NULL,
    PHONE                VARCHAR(30),
    DATE_OF_BIRTH        DATE,
    HIRE_DATE            DATE             NOT NULL,
    TERMINATION_DATE     DATE,
    DEPARTMENT_ID        INTEGER,
    JOB_TITLE            VARCHAR(200),
    EMPLOYMENT_TYPE      VARCHAR(20),
    STATUS               VARCHAR(20),
    ANNUAL_SALARY        FLOAT,
    STORE_ID             INTEGER,
    MANAGER_ID           INTEGER,
    CITY                 VARCHAR(100),
    STATE                VARCHAR(50),
    COUNTRY              VARCHAR(50),
    CREATED_AT           TIMESTAMP_NTZ    DEFAULT CURRENT_TIMESTAMP(),
    UPDATED_AT           TIMESTAMP_NTZ    DEFAULT CURRENT_TIMESTAMP(),
    PRIMARY KEY (EMPLOYEE_ID)
);

CREATE OR REPLACE TABLE {db}.{schema}.RAW_PERFORMANCE_REVIEWS (
    REVIEW_ID            INTEGER          NOT NULL,
    EMPLOYEE_ID          INTEGER          NOT NULL,
    REVIEWER_ID          INTEGER,
    REVIEW_DATE          DATE             NOT NULL,
    REVIEW_TYPE          VARCHAR(30),
    PERFORMANCE_RATING   INTEGER,
    RATING_LABEL         VARCHAR(50),
    GOALS_ACHIEVED_PCT   FLOAT,
    COMMENTS             VARCHAR(2000),
    SALARY_CHANGE_PCT    FLOAT,
    IS_PROMOTED          BOOLEAN,
    CREATED_AT           TIMESTAMP_NTZ    DEFAULT CURRENT_TIMESTAMP(),
    PRIMARY KEY (REVIEW_ID)
);
""".format(db=DATABASE, schema=SCHEMA)

# ── generators ────────────────────────────────────────────────────────────────

def gen_departments():
    rows = []
    for (dept_id, name, category, parent_id) in DEPARTMENTS:
        budget_hc = random.randint(5, 500)
        opex      = round(random.uniform(500_000, 20_000_000), 2)
        now       = datetime.utcnow()
        rows.append((dept_id, name, category, parent_id, budget_hc, opex, now, now))
    return rows

def gen_employees(n=100_000):
    start_date = date(2010, 1, 1)
    end_date   = date(2024, 12, 31)
    today      = date(2025, 12, 31)
    rows = []
    for emp_id in range(1, n + 1):
        dept_id   = random.randint(1, 50)
        dept_info = DEPARTMENTS[dept_id - 1]
        category  = dept_info[2]
        sal_min, sal_max = SALARY_BANDS.get(category, (40_000, 120_000))
        salary = round(random.uniform(sal_min, sal_max), 2)

        hire_days = random.randint(0, (end_date - start_date).days)
        hire_date = start_date + timedelta(days=hire_days)

        status = random.choices(STATUSES, k=1)[0]
        term_date = None
        if status == "INACTIVE":
            term_after = random.randint(180, (today - hire_date).days)
            term_date  = hire_date + timedelta(days=term_after)

        titles = JOB_TITLES.get(dept_id, ["Specialist"])
        title  = random.choice(titles)

        dob   = date(random.randint(1960, 2000), random.randint(1, 12), random.randint(1, 28))
        store = random.randint(1, 500) if dept_id in (21, 22, 23) else None
        mgr   = random.randint(1, n // 10) if emp_id > 1 else None

        city    = fake.city()[:100]
        state   = fake.state()[:50]
        country = "USA"
        now     = datetime.utcnow()

        rows.append((
            emp_id,
            fake.first_name()[:100],
            fake.last_name()[:100],
            f"emp{emp_id}@company.com",
            fake.numerify("###-###-####"),
            dob,
            hire_date,
            term_date,
            dept_id,
            title[:200],
            random.choice(EMPLOYMENT_TYPES),
            status,
            salary,
            store,
            mgr,
            city,
            state,
            country,
            now,
            now,
        ))
        if emp_id % 10_000 == 0:
            print(f"  employees generated: {emp_id:,}")
    return rows

def gen_reviews(employees, n=200_000):
    review_start = date(2015, 1, 1)
    review_end   = date(2025, 6, 30)
    active_emps  = [r[0] for r in employees if r[11] == "ACTIVE"]  # index 11 = status
    rows = []
    for rev_id in range(1, n + 1):
        emp_id   = random.choice(active_emps)
        reviewer = random.randint(1, len(employees) // 10)
        days     = random.randint(0, (review_end - review_start).days)
        rev_date = review_start + timedelta(days=days)
        rtype    = random.choice(REVIEW_TYPES)
        rating   = random.choice(RATINGS)
        goals    = round(random.uniform(50, 120), 1)
        sal_chg  = round(random.uniform(-2, 15), 2) if rating >= 3 else round(random.uniform(-5, 2), 2)
        promoted = rating == 5 and random.random() < 0.3
        comment  = f"Review period performance was {RATING_LABELS[rating].lower()}."
        now      = datetime.utcnow()
        rows.append((
            rev_id, emp_id, reviewer, rev_date, rtype, rating,
            RATING_LABELS[rating], goals, comment, sal_chg, promoted, now,
        ))
        if rev_id % 20_000 == 0:
            print(f"  reviews generated: {rev_id:,}")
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

    print("\nGenerating departments (50 rows)...")
    dept_rows = gen_departments()
    batch_insert(cur, f"{DATABASE}.{SCHEMA}.RAW_DEPARTMENTS",
                 ["DEPARTMENT_ID","DEPARTMENT_NAME","DEPARTMENT_CATEGORY",
                  "PARENT_DEPT_ID","HEADCOUNT_BUDGET","OPEX_BUDGET","CREATED_AT","UPDATED_AT"],
                 dept_rows)
    print(f"  Loaded {len(dept_rows)} departments.")

    print("\nGenerating employees (100,000 rows)...")
    emp_rows = gen_employees(100_000)
    batch_insert(cur, f"{DATABASE}.{SCHEMA}.RAW_EMPLOYEES",
                 ["EMPLOYEE_ID","FIRST_NAME","LAST_NAME","EMAIL","PHONE","DATE_OF_BIRTH",
                  "HIRE_DATE","TERMINATION_DATE","DEPARTMENT_ID","JOB_TITLE",
                  "EMPLOYMENT_TYPE","STATUS","ANNUAL_SALARY","STORE_ID","MANAGER_ID",
                  "CITY","STATE","COUNTRY","CREATED_AT","UPDATED_AT"],
                 emp_rows)
    print(f"  Loaded {len(emp_rows):,} employees.")

    print("\nGenerating performance reviews (200,000 rows)...")
    rev_rows = gen_reviews(emp_rows, 200_000)
    batch_insert(cur, f"{DATABASE}.{SCHEMA}.RAW_PERFORMANCE_REVIEWS",
                 ["REVIEW_ID","EMPLOYEE_ID","REVIEWER_ID","REVIEW_DATE","REVIEW_TYPE",
                  "PERFORMANCE_RATING","RATING_LABEL","GOALS_ACHIEVED_PCT","COMMENTS",
                  "SALARY_CHANGE_PCT","IS_PROMOTED","CREATED_AT"],
                 rev_rows)
    print(f"  Loaded {len(rev_rows):,} reviews.")

    cur.close()
    conn.close()
    print("\nHR data generation complete.")

if __name__ == "__main__":
    main()
