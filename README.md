# Retail Analytics — dbt + Snowflake + Power BI

A full **Medallion Architecture** data platform covering 4 business domains with 41 dbt models, 6 Snowflake schemas, and an automated Power BI dashboard (5 pages, 53 visuals, 32 DAX measures).

## Architecture

```
Source data (Python scripts → Snowflake raw schemas)
          │
          ▼
  ┌──────────────┐
  │    BRONZE    │  14 views  — raw tables renamed, no transformation
  └──────────────┘
          │
          ▼
  ┌──────────────┐
  │    SILVER    │  13 tables — cleaned, typed, standardized
  └──────────────┘
          │
          ▼
  ┌────────────────────────────────┐
  │             GOLD               │
  │  Dims  │  Facts  │  Mart       │  9+1 tables — business-ready
  └────────────────────────────────┘
          │
          ▼
  ┌──────────────┐
  │  GOLD MDM    │  3 tables  — Customer 360, Product 360, Location 360
  └──────────────┘
          │
          ▼
  ┌────────────────────┐
  │  Power BI (PBIP)   │  5 pages, 53 visuals, 32 DAX measures
  └────────────────────┘
```

## Business Domains

| Domain | Schema | Tables | Volume |
|--------|--------|--------|--------|
| Retail | `RETAIL` | RAW_CUSTOMERS, RAW_ORDERS, RAW_ORDER_ITEMS, RAW_PRODUCTS, RAW_STORES | 150k orders · 330k items |
| HR | `HR` | RAW_DEPARTMENTS, RAW_EMPLOYEES, RAW_PERFORMANCE_REVIEWS | 100k employees · 200k reviews |
| Marketing | `MARKETING` | RAW_CAMPAIGNS, RAW_CAMPAIGN_LEADS, RAW_AD_SPEND | 500 campaigns · 100k leads |
| Supply Chain | `SUPPLY_CHAIN` | RAW_SUPPLIERS, RAW_INVENTORY, RAW_PURCHASE_ORDERS | 200 suppliers · 100k POs |

---

## Prerequisites

| Tool | Version | Install |
|------|---------|---------|
| Python | 3.12 | [python.org/downloads](https://www.python.org/downloads/) |
| Power BI Desktop | 2.155+ (June 2026) | `winget install -e --id 9NTXR16HNW1T` |
| Snowflake account | any tier | [app.snowflake.com](https://app.snowflake.com) |

**Power BI preview features** (File → Options → Preview features):

| Feature | Required state |
|---------|---------------|
| Store datasets using enhanced metadata format | ✅ ENABLED |
| Store reports using enhanced metadata format | ✅ ENABLED |
| Store PBIX using enhanced metadata format | ❌ DISABLED |

---

## Quick Start

```powershell
git clone https://github.com/tiagoOrtega/dbt-retail-analytics.git
cd dbt-retail-analytics

# 1. Create virtual environment and install dependencies
.\scripts\setup_env.ps1

# 2. Fill in Snowflake credentials
copy profiles.template.yml .dbt\profiles.yml
notepad .dbt\profiles.yml

# 3. Full pipeline: source data → dbt models → Power BI
.\scripts\run_pipeline.ps1

# 4. Open dashboard
start powerbi\retail_analytics.pbip
```

---

## Detailed Setup

### 1. Python Environment

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

### 2. Snowflake Connection

Copy the template and edit with your credentials:

```powershell
copy profiles.template.yml .dbt\profiles.yml
```

```yaml
# .dbt/profiles.yml
dbt_retail:
  target: dev
  outputs:
    dev:
      type: snowflake
      account: <YOUR_ACCOUNT>      # e.g. AFXNUJS-SG28711
      user: <YOUR_USER>
      password: <YOUR_PASSWORD>
      role: ACCOUNTADMIN
      database: SAMPLE_DW
      warehouse: COMPUTE_WH
      schema: RETAIL
      threads: 4
```

> **Never commit `.dbt/profiles.yml`** — it contains credentials and is excluded by `.gitignore`.

### 3. Load Source Data into Snowflake

Each script drops and recreates its raw tables in Snowflake:

```powershell
.\.venv\Scripts\python scripts\create_sample_data.py       # Retail
.\.venv\Scripts\python scripts\create_hr_data.py           # HR (seed=99)
.\.venv\Scripts\python scripts\create_marketing_data.py    # Marketing (seed=77)
.\.venv\Scripts\python scripts\create_supply_chain_data.py # Supply Chain (seed=55)
```

### 4. dbt Pipeline

```powershell
.\.venv\Scripts\dbt deps     --profiles-dir .dbt
.\.venv\Scripts\dbt seed     --profiles-dir .dbt
.\.venv\Scripts\dbt snapshot --profiles-dir .dbt
.\.venv\Scripts\dbt run      --profiles-dir .dbt --threads 8
.\.venv\Scripts\dbt test     --profiles-dir .dbt
```

### 5. Generate Power BI Dashboard

```powershell
.\.venv\Scripts\python scripts\generate_powerbi_report.py
```

Open in Power BI Desktop: **File → Open → `powerbi\retail_analytics.pbip`**

- Click **Refresh** when prompted
- Sign in with your Snowflake credentials
- All 5 pages (Home, Retail, HR, Marketing, Supply Chain) should populate

---

## Project Structure

```
dbt-retail-analytics/
├── models/
│   ├── bronze/           # 14 views — raw renamed, no logic
│   │   ├── _bronze_models.yml
│   │   ├── _sources.yml
│   │   └── bronze_*.sql
│   ├── silver/           # 13 tables — cleaned & typed
│   │   ├── _silver_models.yml
│   │   └── silver_*.sql
│   └── gold/             # 9 tables + mart + MDM
│       ├── _gold_models.yml
│       ├── _gold_unit_tests.yml
│       ├── gold_dim_*.sql
│       ├── gold_fact_*.sql
│       ├── marts/gold_mart_sales_summary.sql
│       └── mdm/gold_mdm_*.sql
├── seeds/
│   ├── loyalty_tier_config.csv
│   └── payment_method_labels.csv
├── snapshots/
│   └── customers_scd2.sql       # SCD Type 2 on customers
├── macros/
│   ├── cents_to_dollars.sql
│   └── generate_schema_name.sql
├── analyses/
│   ├── customer_rfm_segmentation.sql
│   └── monthly_revenue_trend.sql
├── tests/                       # Custom data quality tests
├── scripts/
│   ├── create_sample_data.py    # Retail raw data → Snowflake
│   ├── create_hr_data.py        # HR raw data → Snowflake
│   ├── create_marketing_data.py # Marketing raw data → Snowflake
│   ├── create_supply_chain_data.py
│   ├── generate_powerbi_report.py  # Generates PBIP folder
│   ├── setup_env.ps1            # Create venv + install deps
│   └── run_pipeline.ps1         # Full pipeline runner
├── powerbi/
│   └── retail_analytics.pbip    # Power BI project (PBIP format)
├── .dbt/                        # gitignored — put profiles.yml here
├── profiles.template.yml        # Snowflake connection template
├── dbt_project.yml
├── packages.yml
└── requirements.txt
```

---

## dbt Model Reference

### Bronze (BRONZE schema) — 14 views

| Model | Source Domain |
|-------|--------------|
| `bronze_customers`, `bronze_products`, `bronze_stores`, `bronze_orders`, `bronze_order_items` | Retail |
| `bronze_hr_departments`, `bronze_hr_employees`, `bronze_hr_performance_reviews` | HR |
| `bronze_marketing_campaigns`, `bronze_marketing_leads`, `bronze_marketing_ad_spend` | Marketing |
| `bronze_sc_suppliers`, `bronze_sc_inventory`, `bronze_sc_purchase_orders` | Supply Chain |

### Silver (SILVER schema) — 13 tables

Cleaned versions of bronze: standardized nulls, data types cast, columns renamed.

### Gold (GOLD / GOLD_MART / GOLD_MDM schemas) — 14 tables

| Model | Schema | Description |
|-------|--------|-------------|
| `gold_dim_customers` | GOLD | Customer dim with loyalty tier (seed join) |
| `gold_dim_customers_history` | GOLD | SCD Type 2 history (from snapshot) |
| `gold_dim_products` | GOLD | Product dimension |
| `gold_dim_stores` | GOLD | Store dimension |
| `gold_dim_date` | GOLD | Date dimension 2018–2027 |
| `gold_fact_orders` | GOLD | Order facts with payment labels |
| `gold_fact_order_items` | GOLD | Line-item order facts |
| `gold_fact_hr_metrics` | GOLD | Dept × year × quarter HR metrics |
| `gold_fact_campaign_performance` | GOLD | Campaign grain performance |
| `gold_fact_inventory` | GOLD | Product × store inventory |
| `gold_mart_sales_summary` | GOLD_MART | Monthly × store × category rollup |
| `gold_mdm_customer_360` | GOLD_MDM | Retail customers FULL OUTER JOIN marketing leads (matched by email) |
| `gold_mdm_product_360` | GOLD_MDM | Products + supply chain inventory/POs/suppliers |
| `gold_mdm_location_360` | GOLD_MDM | Stores + HR employees + inventory |

---

## Common Commands

```powershell
# Run by layer
.\.venv\Scripts\dbt run --profiles-dir .dbt --select tag:bronze
.\.venv\Scripts\dbt run --profiles-dir .dbt --select tag:silver
.\.venv\Scripts\dbt run --profiles-dir .dbt --select tag:gold

# Run a single model with all upstream dependencies
.\.venv\Scripts\dbt run --profiles-dir .dbt --select +gold_fact_orders

# Tests
.\.venv\Scripts\dbt test     --profiles-dir .dbt
.\.venv\Scripts\dbt test     --profiles-dir .dbt --select config.test_type:unit

# Generate and serve docs
.\.venv\Scripts\dbt docs generate --profiles-dir .dbt
.\.venv\Scripts\dbt docs serve    --profiles-dir .dbt
```

## Automation Scripts

```powershell
# Initial setup (run once)
.\scripts\setup_env.ps1

# Full pipeline
.\scripts\run_pipeline.ps1

# Re-run without reloading source data
.\scripts\run_pipeline.ps1 -SkipDataLoad

# dbt models only (no data load, no PBI regeneration)
.\scripts\run_pipeline.ps1 -DbtOnly

# Regenerate dashboard only
.\.venv\Scripts\python scripts\generate_powerbi_report.py
```

---

## Power BI Dashboard Pages

| Page | Visuals | Key Metrics |
|------|---------|-------------|
| Home | 12 KPI cards | Total Revenue, Orders, Customers, Avg Order Value, Employee Count, Campaign ROI, Inventory Value, ... |
| Retail | 9 charts | Revenue by month, Top products, Store performance, Customer loyalty distribution |
| HR | 8 charts | Headcount by dept, Avg salary, Performance scores, Turnover rate |
| Marketing | 8 charts | Revenue by campaign type, Lead conversion, ROI by channel, Spend vs. revenue |
| Supply Chain | 8 charts | Inventory by category, PO lead time, Supplier performance, Fulfillment rate |

---

## Known Gotchas

- **Snowflake SQL**: No Python-style numeric underscores — `50_000` must be `50000`
- **Snowflake `dayofweek()`**: Returns 0=Sunday, 6=Saturday (not 1-indexed)
- **Snowflake `monthname()`**: Returns 3-char abbreviations (`'Jan'`, not `'January'`)
- **Power BI `PBI_enhancedReportFormatPBIX`**: Must be **disabled** or PBIP won't open
- **Always pass `--profiles-dir .dbt`**: Never rely on the global `~/.dbt/profiles.yml`
- **dbt 1.11 test syntax**: `accepted_values`/`relationships` args must be under `arguments:` key
- **Source `freshness`**: Must be inside a `config:` block in the source YAML, not top-level
