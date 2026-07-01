#!/usr/bin/env python3
"""
generate_powerbi_report.py

Creates a Power BI Project (PBIP) folder.
Uses model.bim (TMSL JSON) — the standard format for SemanticModel in PBIP.

Usage:
  .venv/Scripts/python scripts/generate_powerbi_report.py

Then open:  powerbi/retail_analytics.pbip
"""

import json, uuid, shutil
from pathlib import Path

ROOT       = Path(__file__).parent.parent
OUT        = ROOT / "powerbi"
PROJ       = "retail_analytics"
REPORT_DIR = OUT / f"{PROJ}.Report"
MODEL_DIR  = OUT / f"{PROJ}.SemanticModel"

SF_SERVER    = "AFXNUJS-SG28711.snowflakecomputing.com"
SF_WAREHOUSE = "PROFILER_APP"
SF_ROLE      = "ACCOUNTADMIN"

# ── ID helpers ────────────────────────────────────────────────────────────────

def uid():       return str(uuid.uuid4())
def uid_short(): return uuid.uuid4().hex[:16]
_ctr = [0]
def next_id():   _ctr[0] += 1; return _ctr[0]

# ── Snowflake M-query ─────────────────────────────────────────────────────────

def m_query(schema, table):
    return [
        "let",
        f'    Source = Snowflake.Databases("{SF_SERVER}", "{SF_WAREHOUSE}", [CreateNavigationProperties=false, Role="{SF_ROLE}"]),',
        '    DB = Source{[Name="SAMPLE_DW",Kind="Database"]}[Data],',
        f'    Sc = DB{{[Name="{schema}",Kind="Schema"]}}[Data],',
        f'    T  = Sc{{[Name="{table}",Kind="Table"]}}[Data]',
        "in",
        "    T",
    ]

# ── Column / measure / table / rel builders ───────────────────────────────────

# summarize: None = auto from dtype. "none" forces no-aggregation (for IDs/keys).
def col(name, dtype, src=None, summarize=None):
    return {"name": name, "dataType": dtype,
            "sourceColumn": src or name, "summarize": summarize}

def meas(name, expr, fmt="", folder=""):
    return {"name": name, "expression": expr, "formatString": fmt, "displayFolder": folder}

def tbl(name, schema, sf_table, cols, measures=None):
    return {"name": name, "schema": schema, "sf_table": sf_table,
            "columns": cols, "measures": measures or []}

def rel(from_t, from_c, to_t, to_c, active=True):
    return {"from_table": from_t, "from_col": from_c,
            "to_table":   to_t,   "to_col":   to_c, "active": active}

# ── Tables ────────────────────────────────────────────────────────────────────

TABLES = [

    tbl("GOLD_FACT_ORDERS", "GOLD", "GOLD_FACT_ORDERS",
        [
            col("ORDER_KEY",            "string"),
            col("ORDER_ID",             "int64",    summarize="none"),
            col("ORDER_DATE_KEY",       "int64",    summarize="none"),
            col("CUSTOMER_KEY",         "string"),
            col("STORE_KEY",            "string"),
            col("ORDER_DATE",           "dateTime"),
            col("ORDER_STATUS",         "string"),
            col("PAYMENT_METHOD_LABEL", "string"),
            col("PAYMENT_CATEGORY",     "string"),
            col("IS_DIGITAL_PAYMENT",   "boolean"),
            col("TOTAL_AMOUNT",         "double"),
            col("IS_VOID",              "boolean"),
        ],
        [
            meas("Total Revenue",    "SUM('GOLD_FACT_ORDERS'[TOTAL_AMOUNT])",              "$ #,##0.00", "Revenue"),
            meas("Order Count",      "COUNTROWS('GOLD_FACT_ORDERS')",                     "#,##0",      "Orders"),
            meas("Avg Order Value",  "AVERAGE('GOLD_FACT_ORDERS'[TOTAL_AMOUNT])",          "$ #,##0.00", "Orders"),
            meas("Unique Customers", "DISTINCTCOUNT('GOLD_FACT_ORDERS'[CUSTOMER_KEY])",   "#,##0",      "Customers"),
            meas("Cancelled Orders", "CALCULATE(COUNTROWS('GOLD_FACT_ORDERS'),'GOLD_FACT_ORDERS'[IS_VOID]=TRUE())", "#,##0", "Orders"),
        ]
    ),

    tbl("GOLD_FACT_ORDER_ITEMS", "GOLD", "GOLD_FACT_ORDER_ITEMS",
        [
            col("ORDER_ITEM_KEY",  "string"),
            col("ORDER_KEY",       "string"),
            col("PRODUCT_KEY",     "string"),
            col("STORE_KEY",       "string"),
            col("ORDER_DATE_KEY",  "int64",  summarize="none"),
            col("QUANTITY",        "int64"),
            col("GROSS_REVENUE",   "double"),
            col("DISCOUNT_AMOUNT", "double"),
            col("LINE_TOTAL",      "double"),
        ],
        [
            meas("Gross Revenue",   "SUM('GOLD_FACT_ORDER_ITEMS'[GROSS_REVENUE])",   "$ #,##0.00", "Revenue"),
            meas("Units Sold",      "SUM('GOLD_FACT_ORDER_ITEMS'[QUANTITY])",         "#,##0",      "Sales"),
            meas("Net Revenue",     "SUM('GOLD_FACT_ORDER_ITEMS'[LINE_TOTAL])",       "$ #,##0.00", "Revenue"),
            meas("Total Discounts", "SUM('GOLD_FACT_ORDER_ITEMS'[DISCOUNT_AMOUNT])", "$ #,##0.00", "Revenue"),
        ]
    ),

    tbl("GOLD_DIM_CUSTOMERS", "GOLD", "GOLD_DIM_CUSTOMERS",
        [
            col("CUSTOMER_KEY",      "string"),
            col("CUSTOMER_ID",       "int64",    summarize="none"),
            col("FIRST_NAME",        "string"),
            col("LAST_NAME",         "string"),
            col("EMAIL",             "string"),
            col("LOYALTY_TIER",      "string"),
            col("IS_ACTIVE",         "boolean"),
            col("CITY",              "string"),
            col("STATE",             "string"),
            col("COUNTRY",           "string"),
            col("REGISTRATION_DATE", "dateTime"),
        ]
    ),

    tbl("GOLD_DIM_PRODUCTS", "GOLD", "GOLD_DIM_PRODUCTS",
        [
            col("PRODUCT_KEY",  "string"),
            col("PRODUCT_ID",   "int64",  summarize="none"),
            col("PRODUCT_NAME", "string"),
            col("SKU",          "string"),
            col("CATEGORY",     "string"),
            col("SUBCATEGORY",  "string"),
            col("BRAND",        "string"),
            col("PRICE_TIER",   "string"),
            col("UNIT_PRICE",   "double"),
            col("IS_ACTIVE",    "boolean"),
        ]
    ),

    tbl("GOLD_DIM_STORES", "GOLD", "GOLD_DIM_STORES",
        [
            col("STORE_KEY",  "string"),
            col("STORE_ID",   "int64",  summarize="none"),
            col("STORE_NAME", "string"),
            col("STORE_TYPE", "string"),
            col("CITY",       "string"),
            col("STATE",      "string"),
            col("COUNTRY",    "string"),
            col("IS_ACTIVE",  "boolean"),
        ]
    ),

    tbl("GOLD_DIM_DATE", "GOLD", "GOLD_DIM_DATE",
        [
            col("DATE_KEY",       "int64",    summarize="none"),
            col("CALENDAR_DATE",  "dateTime"),
            col("YEAR_NUMBER",    "int64",    summarize="none"),
            col("QUARTER_NUMBER", "int64",    summarize="none"),
            col("MONTH_NUMBER",   "int64",    summarize="none"),
            col("MONTH_NAME",     "string"),
            col("YEAR_MONTH",     "string"),
            col("DAY_NAME",       "string"),
            col("IS_WEEKEND",     "boolean"),
        ]
    ),

    tbl("GOLD_MART_SALES_SUMMARY", "GOLD_MART", "GOLD_MART_SALES_SUMMARY",
        [
            col("SUMMARY_KEY",        "string"),
            col("ORDER_YEAR",         "int64",  summarize="none"),
            col("ORDER_MONTH_NUMBER", "int64",  summarize="none"),
            col("ORDER_MONTH_NAME",   "string"),
            col("YEAR_MONTH",         "string"),
            col("STORE_TYPE",         "string"),
            col("STORE_CITY",         "string"),
            col("CATEGORY",           "string"),
            col("SUBCATEGORY",        "string"),
            col("PRICE_TIER",         "string"),
            col("ORDER_COUNT",        "int64"),
            col("UNIQUE_CUSTOMERS",   "int64"),
            col("UNITS_SOLD",         "int64"),
            col("GROSS_REVENUE",      "double"),
            col("NET_REVENUE",        "double"),
            col("AVG_ORDER_VALUE",    "double",  summarize="none"),
        ]
    ),

    tbl("GOLD_FACT_HR_METRICS", "GOLD", "GOLD_FACT_HR_METRICS",
        [
            col("HR_METRIC_KEY",           "string"),
            col("DEPARTMENT_ID",           "int64",  summarize="none"),
            col("DEPARTMENT_NAME",         "string"),
            col("DEPARTMENT_CATEGORY",     "string"),
            col("REVIEW_YEAR",             "int64",  summarize="none"),
            col("REVIEW_QUARTER",          "int64",  summarize="none"),
            col("REVIEWED_EMPLOYEE_COUNT", "int64"),
            col("ACTIVE_EMPLOYEE_COUNT",   "int64"),
            col("AVG_PERFORMANCE_RATING",  "double", summarize="none"),
            col("HIGH_PERFORMER_COUNT",    "int64"),
            col("PROMOTIONS",              "int64"),
            col("AVG_ANNUAL_SALARY",       "double", summarize="none"),
            col("TOTAL_SALARY_COST",       "double"),
            col("AVG_TENURE_YEARS",        "double", summarize="none"),
        ],
        [
            meas("Total Employees",        "SUM('GOLD_FACT_HR_METRICS'[REVIEWED_EMPLOYEE_COUNT])", "#,##0",   "Headcount"),
            meas("Active Employees",       "SUM('GOLD_FACT_HR_METRICS'[ACTIVE_EMPLOYEE_COUNT])",   "#,##0",   "Headcount"),
            meas("Avg Annual Salary",      "AVERAGEX(VALUES('GOLD_FACT_HR_METRICS'[DEPARTMENT_ID]),'GOLD_FACT_HR_METRICS'[AVG_ANNUAL_SALARY])", "$ #,##0", "Salary"),
            meas("Total Salary Cost",      "SUM('GOLD_FACT_HR_METRICS'[TOTAL_SALARY_COST])",       "$ #,##0", "Salary"),
            meas("Avg Performance Rating", "AVERAGEX(VALUES('GOLD_FACT_HR_METRICS'[DEPARTMENT_ID]),'GOLD_FACT_HR_METRICS'[AVG_PERFORMANCE_RATING])", "0.00", "Performance"),
            meas("Total Promotions",       "SUM('GOLD_FACT_HR_METRICS'[PROMOTIONS])",              "#,##0",   "Performance"),
            meas("High Performers",        "SUM('GOLD_FACT_HR_METRICS'[HIGH_PERFORMER_COUNT])",    "#,##0",   "Performance"),
            meas("Avg Tenure (yrs)",       "AVERAGEX(VALUES('GOLD_FACT_HR_METRICS'[DEPARTMENT_ID]),'GOLD_FACT_HR_METRICS'[AVG_TENURE_YEARS])", "0.0", "Workforce"),
        ]
    ),

    tbl("GOLD_FACT_CAMPAIGN_PERFORMANCE", "GOLD", "GOLD_FACT_CAMPAIGN_PERFORMANCE",
        [
            col("CAMPAIGN_KEY",        "string"),
            col("CAMPAIGN_ID",         "int64",  summarize="none"),
            col("CAMPAIGN_NAME",       "string"),
            col("CAMPAIGN_TYPE",       "string"),
            col("CAMPAIGN_GOAL",       "string"),
            col("STATUS",              "string"),
            col("CAMPAIGN_YEAR",       "int64",  summarize="none"),
            col("BUDGET_TIER",         "string"),
            col("PLANNED_BUDGET_USD",  "double"),
            col("ACTUAL_SPEND_USD",    "double"),
            col("TOTAL_IMPRESSIONS",   "int64"),
            col("TOTAL_CLICKS",        "int64"),
            col("CTR_PCT",             "double", summarize="none"),
            col("TOTAL_LEADS",         "int64"),
            col("CONVERTED_LEADS",     "int64"),
            col("CONVERSION_RATE_PCT", "double", summarize="none"),
            col("COST_PER_LEAD",       "double", summarize="none"),
            col("ROAS",                "double", summarize="none"),
            col("ROI_PCT",             "double", summarize="none"),
            col("CONVERTED_REVENUE",   "double"),
        ],
        [
            meas("Total Campaigns",   "COUNTROWS('GOLD_FACT_CAMPAIGN_PERFORMANCE')",                                   "#,##0",   "Campaigns"),
            meas("Total Leads",       "SUM('GOLD_FACT_CAMPAIGN_PERFORMANCE'[TOTAL_LEADS])",                            "#,##0",   "Leads"),
            meas("Converted Leads",   "SUM('GOLD_FACT_CAMPAIGN_PERFORMANCE'[CONVERTED_LEADS])",                        "#,##0",   "Leads"),
            meas("Conversion Rate %", "DIVIDE(SUM('GOLD_FACT_CAMPAIGN_PERFORMANCE'[CONVERTED_LEADS]),SUM('GOLD_FACT_CAMPAIGN_PERFORMANCE'[TOTAL_LEADS]),0)*100", "0.00", "Leads"),
            meas("Total Ad Spend",    "SUM('GOLD_FACT_CAMPAIGN_PERFORMANCE'[ACTUAL_SPEND_USD])",                       "$ #,##0", "Spend"),
            meas("Converted Revenue", "SUM('GOLD_FACT_CAMPAIGN_PERFORMANCE'[CONVERTED_REVENUE])",                      "$ #,##0", "Revenue"),
            meas("Avg ROAS",          "AVERAGEX('GOLD_FACT_CAMPAIGN_PERFORMANCE','GOLD_FACT_CAMPAIGN_PERFORMANCE'[ROAS])", "0.00", "ROI"),
            meas("Total Impressions", "SUM('GOLD_FACT_CAMPAIGN_PERFORMANCE'[TOTAL_IMPRESSIONS])",                      "#,##0",   "Reach"),
        ]
    ),

    tbl("GOLD_FACT_INVENTORY", "GOLD", "GOLD_FACT_INVENTORY",
        [
            col("INVENTORY_KEY",         "string"),
            col("PRODUCT_ID",            "int64",  summarize="none"),
            col("STORE_ID",              "int64",  summarize="none"),
            col("CATEGORY",              "string"),
            col("SUBCATEGORY",           "string"),
            col("PRICE_TIER",            "string"),
            col("STORE_TYPE",            "string"),
            col("STOCK_STATUS",          "string"),
            col("QUANTITY_ON_HAND",      "int64"),
            col("QUANTITY_AVAILABLE",    "int64"),
            col("UNIT_COST",             "double"),
            col("INVENTORY_VALUE",       "double"),
            col("IS_LOW_STOCK",          "boolean"),
            col("IS_OUT_OF_STOCK",       "boolean"),
            col("MARGIN_PCT",            "double", summarize="none"),
            col("PRIMARY_SUPPLIER_NAME", "string"),
            col("PRIMARY_SUPPLIER_TIER", "string"),
        ],
        [
            meas("Total Inventory Value", "SUM('GOLD_FACT_INVENTORY'[INVENTORY_VALUE])",                                                          "$ #,##0", "Inventory"),
            meas("Total Units on Hand",   "SUM('GOLD_FACT_INVENTORY'[QUANTITY_ON_HAND])",                                                         "#,##0",   "Inventory"),
            meas("OOS SKU Count",         "CALCULATE(COUNTROWS('GOLD_FACT_INVENTORY'),'GOLD_FACT_INVENTORY'[IS_OUT_OF_STOCK]=TRUE())",            "#,##0",   "Alerts"),
            meas("Low Stock SKU Count",   "CALCULATE(COUNTROWS('GOLD_FACT_INVENTORY'),'GOLD_FACT_INVENTORY'[IS_LOW_STOCK]=TRUE())",               "#,##0",   "Alerts"),
            meas("Available Units",       "SUM('GOLD_FACT_INVENTORY'[QUANTITY_AVAILABLE])",                                                       "#,##0",   "Inventory"),
            meas("Avg Margin %",          "AVERAGEX('GOLD_FACT_INVENTORY','GOLD_FACT_INVENTORY'[MARGIN_PCT])",                                    "0.00",    "Margin"),
            meas("Distinct SKUs",         "DISTINCTCOUNT('GOLD_FACT_INVENTORY'[PRODUCT_ID])",                                                     "#,##0",   "Inventory"),
        ]
    ),
]

RELATIONSHIPS = [
    rel("GOLD_FACT_ORDERS",      "ORDER_DATE_KEY", "GOLD_DIM_DATE",      "DATE_KEY"),
    rel("GOLD_FACT_ORDERS",      "CUSTOMER_KEY",   "GOLD_DIM_CUSTOMERS", "CUSTOMER_KEY"),
    rel("GOLD_FACT_ORDERS",      "STORE_KEY",      "GOLD_DIM_STORES",    "STORE_KEY"),
    rel("GOLD_FACT_ORDER_ITEMS", "ORDER_KEY",      "GOLD_FACT_ORDERS",   "ORDER_KEY"),
    rel("GOLD_FACT_ORDER_ITEMS", "PRODUCT_KEY",    "GOLD_DIM_PRODUCTS",  "PRODUCT_KEY"),
    rel("GOLD_FACT_ORDER_ITEMS", "ORDER_DATE_KEY", "GOLD_DIM_DATE",      "DATE_KEY",   active=False),
    rel("GOLD_FACT_ORDER_ITEMS", "STORE_KEY",      "GOLD_DIM_STORES",    "STORE_KEY",  active=False),
]

# ── model.bim builders (TMSL JSON) ────────────────────────────────────────────

_DTYPE_SUMMARIZE = {
    "string":   "none",
    "int64":    "sum",
    "double":   "sum",
    "boolean":  "none",
    "dateTime": "none",
    "date":     "none",
}

def _bim_col(c):
    s = c.get("summarize")
    if s is None:
        s = _DTYPE_SUMMARIZE.get(c["dataType"], "none")
    return {
        "name":        c["name"],
        "dataType":    c["dataType"],
        "lineageTag":  uid(),
        "summarizeBy": s,
        "sourceColumn": c.get("sourceColumn", c["name"]),
        "annotations": [{"name": "SummarizationSetBy", "value": "Automatic"}],
    }

def _bim_measure(m):
    obj = {"name": m["name"], "expression": m["expression"], "lineageTag": uid()}
    if m.get("formatString"): obj["formatString"]   = m["formatString"]
    if m.get("displayFolder"): obj["displayFolder"] = m["displayFolder"]
    return obj

def _bim_table(t):
    return {
        "name":       t["name"],
        "lineageTag": uid(),
        "columns":    [_bim_col(c)    for c in t["columns"]],
        "measures":   [_bim_measure(m) for m in t["measures"]],
        "partitions": [{
            "name": f"{t['name']}-Part",
            "mode": "import",
            "source": {"type": "m", "expression": m_query(t["schema"], t["sf_table"])}
        }],
        "annotations": [{"name": "PBI_ResultType", "value": "Table"}],
    }

def _bim_rel(r):
    obj = {
        "name":       uid(),
        "fromTable":  r["from_table"],
        "fromColumn": r["from_col"],
        "toTable":    r["to_table"],
        "toColumn":   r["to_col"],
    }
    if not r["active"]:
        obj["isActive"] = False
    return obj

def build_model_bim():
    return {
        "name":               PROJ,
        "compatibilityLevel": 1601,
        "model": {
            "culture":                        "en-US",
            "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "tables":        [_bim_table(t) for t in TABLES],
            "relationships": [_bim_rel(r)   for r in RELATIONSHIPS],
            "annotations":   [{"name": "PBIDesktopVersion", "value": "2.155.0.0 (26.06)"}],
        }
    }

# ── Visual helpers ────────────────────────────────────────────────────────────

def _pos(x, y, z, w, h):
    return {"x": x, "y": y, "z": z, "width": w, "height": h}

def card_visual(alias, entity, measure_name, title, x, y, w=210, h=110):
    z    = next_id() * 1000
    vid  = uid_short()
    qref = f"{alias}.{measure_name.replace(' ', '_')}"
    m_expr = {"Measure": {"Expression": {"SourceRef": {"Source": alias}}, "Property": measure_name}}
    sel    = {**m_expr, "Name": qref}
    proto  = {"Version": 2,
               "From":   [{"Name": alias, "Entity": entity, "Type": 0}],
               "Select": [sel]}

    config = {
        "name": vid,
        "layouts": [{"id": 0, "position": _pos(x, y, z, w, h)}],
        "singleVisual": {
            "visualType": "card",
            "projections": {"Values": [{"queryRef": qref, "active": True}]},
            "prototypeQuery": proto,
            "vcObjects": {
                "title": [{"properties": {
                    "text": {"expr": {"Literal": {"Value": f"'{title}'"}}},
                    "show": {"expr": {"Literal": {"Value": "true"}}}
                }}],
                "labels": [{"properties": {
                    "fontSize": {"expr": {"Literal": {"Value": "28D"}}},
                    "bold":     {"expr": {"Literal": {"Value": "true"}}}
                }}],
            },
        },
    }
    query = {"Commands": [{"SemanticQueryDataShapeCommand": {
        "Query":   proto,
        "Binding": {"Primary": {"Groupings": [{"Projections": [0]}]},
                    "DataReduction": {"DataVolume": 3}, "Version": 1},
        "ExecutionMetricsKind": 1,
    }}]}
    dt = {
        "selects": [{"queryName": qref, "displayName": measure_name,
                     "roles": {"Values": 0}, "type": {"numeric": {}},
                     "expr": m_expr["Measure"], "nativeReferenceName": measure_name}],
        "queryMetadata": {"Select": [{"Restatement": measure_name, "Name": qref, "Type": 536870912}]},
    }
    return {"id": next_id(), "x": x, "y": y, "z": z, "width": w, "height": h,
            "config": json.dumps(config, separators=(',', ':')),
            "filters": "[]",
            "query":   json.dumps(query,  separators=(',', ':')),
            "dataTransforms": json.dumps(dt, separators=(',', ':'))}


def chart_visual(vtype, alias, entity, col_name, measure_name, title, x, y, w=580, h=260, limit=15):
    z        = next_id() * 1000
    vid      = uid_short()
    cat_ref  = f"{alias}.{col_name}"
    meas_ref = f"{alias}.{measure_name.replace(' ', '_')}"

    # Inner expression objects (without "Name")
    cat_expr  = {"Expression": {"SourceRef": {"Source": alias}}, "Property": col_name}
    meas_expr = {"Expression": {"SourceRef": {"Source": alias}}, "Property": measure_name}

    # Full select objects (with "Name")
    cat_sel  = {"Column":  cat_expr,  "Name": cat_ref}
    meas_sel = {"Measure": meas_expr, "Name": meas_ref}

    # OrderBy: Expression must be wrapped in type discriminator {"Measure": ...}
    order_by = [{"Direction": 2, "Expression": {"Measure": meas_expr}}]

    # prototypeQuery — no Top here; limit handled in binding DataReduction
    proto = {
        "Version": 2,
        "From":    [{"Name": alias, "Entity": entity, "Type": 0}],
        "Select":  [cat_sel, meas_sel],
        "OrderBy": order_by,
    }

    config = {
        "name": vid,
        "layouts": [{"id": 0, "position": _pos(x, y, z, w, h)}],
        "singleVisual": {
            "visualType": vtype,
            "projections": {
                "Category": [{"queryRef": cat_ref,  "active": True}],
                "Y":        [{"queryRef": meas_ref, "active": True}],
            },
            "prototypeQuery": proto,
            "vcObjects": {"title": [{"properties": {
                "text": {"expr": {"Literal": {"Value": f"'{title}'"}}},
                "show": {"expr": {"Literal": {"Value": "true"}}},
            }}]},
        },
    }

    # Separate query object for data fetching
    query_proto = {
        "Version": 2,
        "From":    [{"Name": alias, "Entity": entity, "Type": 0}],
        "Select":  [cat_sel, meas_sel],
        "OrderBy": order_by,
    }
    query = {"Commands": [{"SemanticQueryDataShapeCommand": {
        "Query":   query_proto,
        "Binding": {
            "Primary": {"Groupings": [{"Projections": [0, 1]}]},
            "DataReduction": {"Primary": {"Top": {"Count": limit}}},
            "Version": 1,
        },
        "ExecutionMetricsKind": 1,
    }}]}

    dt = {
        "selects": [
            {"queryName": cat_ref,  "displayName": col_name,     "roles": {"Category": 0},
             "type": {"text": {}},    "expr": cat_expr, "nativeReferenceName": col_name},
            {"queryName": meas_ref, "displayName": measure_name, "roles": {"Y": 0},
             "type": {"numeric": {}}, "expr": meas_expr, "nativeReferenceName": measure_name},
        ],
        "queryMetadata": {"Select": [
            {"Restatement": col_name,     "Name": cat_ref},
            {"Restatement": measure_name, "Name": meas_ref},
        ]},
    }
    return {"id": next_id(), "x": x, "y": y, "z": z, "width": w, "height": h,
            "config": json.dumps(config, separators=(',', ':')),
            "filters": "[]",
            "query":   json.dumps(query,  separators=(',', ':')),
            "dataTransforms": json.dumps(dt, separators=(',', ':'))}


def text_visual(text, x, y, w, h, font_size=18, color="#1F3864"):
    z   = next_id() * 1000
    vid = uid_short()
    config = {
        "name": vid,
        "layouts": [{"id": 0, "position": _pos(x, y, z, w, h)}],
        "singleVisual": {
            "visualType": "textbox",
            "vcObjects": {"general": [{"properties": {"paragraphs": [{
                "textRuns": [{"value": text, "textStyle": {
                    "fontWeight": "bold", "fontSize": str(font_size), "color": color,
                }}],
                "horizontalTextAlignment": "Center",
            }]}}]},
        },
    }
    return {"id": next_id(), "x": x, "y": y, "z": z, "width": w, "height": h,
            "config": json.dumps(config, separators=(',', ':')),
            "filters": "[]", "query": "", "dataTransforms": ""}


def make_page(name, display_name, ordinal, visuals):
    return {"id": ordinal, "name": name, "displayName": display_name,
            "filters": "[]", "ordinal": ordinal, "visualContainers": visuals,
            "config": json.dumps({"defaultFilterActionIsKeep": True}, separators=(',', ':'))}

C_W, C_H, C_GAP = 210, 110, 20

def card_row(cards_def, y):
    return [card_visual(a, e, m, t, C_GAP + i * (C_W + C_GAP), y, C_W, C_H)
            for i, (a, e, m, t) in enumerate(cards_def)]

# ── Report pages ──────────────────────────────────────────────────────────────

def build_home_page():
    r1 = card_row([
        ("fo",  "GOLD_FACT_ORDERS",               "Total Revenue",       "Total Revenue"),
        ("fo",  "GOLD_FACT_ORDERS",               "Order Count",         "Total Orders"),
        ("fo",  "GOLD_FACT_ORDERS",               "Unique Customers",    "Unique Customers"),
        ("fo",  "GOLD_FACT_ORDERS",               "Avg Order Value",     "Avg Order Value"),
        ("hr",  "GOLD_FACT_HR_METRICS",           "Active Employees",    "Active Employees"),
    ], y=55)
    r2 = card_row([
        ("mkt", "GOLD_FACT_CAMPAIGN_PERFORMANCE", "Total Leads",         "Total Leads"),
        ("mkt", "GOLD_FACT_CAMPAIGN_PERFORMANCE", "Conversion Rate %",   "Lead Conv. %"),
        ("mkt", "GOLD_FACT_CAMPAIGN_PERFORMANCE", "Avg ROAS",            "Avg ROAS"),
        ("inv", "GOLD_FACT_INVENTORY",            "Total Inventory Value","Inventory Value"),
        ("inv", "GOLD_FACT_INVENTORY",            "OOS SKU Count",       "OOS SKUs"),
    ], y=185)
    c1 = chart_visual("clusteredColumnChart", "sm", "GOLD_MART_SALES_SUMMARY",
                       "CATEGORY",   "GROSS_REVENUE", "Revenue by Category",    x=20,  y=315, w=600, h=370)
    c2 = chart_visual("clusteredColumnChart", "sm", "GOLD_MART_SALES_SUMMARY",
                       "STORE_TYPE", "ORDER_COUNT",   "Orders by Store Type",   x=660, y=315, w=600, h=370)
    return make_page("Home", "Home", 0,
        [text_visual("Retail Analytics — Executive Overview", 20, 10, 1240, 38, font_size=20)]
        + r1 + r2 + [c1, c2])

def build_retail_page():
    r1 = card_row([
        ("fo",  "GOLD_FACT_ORDERS",      "Total Revenue",    "Total Revenue"),
        ("fo",  "GOLD_FACT_ORDERS",      "Order Count",      "Orders"),
        ("fo",  "GOLD_FACT_ORDERS",      "Avg Order Value",  "Avg Order Value"),
        ("fo",  "GOLD_FACT_ORDERS",      "Unique Customers", "Unique Customers"),
        ("foi", "GOLD_FACT_ORDER_ITEMS", "Gross Revenue",    "Gross Revenue"),
    ], y=55)
    return make_page("Retail", "Retail", 1,
        [text_visual("Retail Business Area", 20, 10, 1240, 38, 20)] + r1 + [
        chart_visual("clusteredColumnChart", "sm", "GOLD_MART_SALES_SUMMARY", "CATEGORY",   "GROSS_REVENUE", "Revenue by Category",      x=20,  y=185, w=580, h=250),
        chart_visual("barChart",             "sm", "GOLD_MART_SALES_SUMMARY", "STORE_TYPE", "ORDER_COUNT",   "Orders by Store Type",      x=620, y=185, w=640, h=250),
        chart_visual("clusteredColumnChart", "sm", "GOLD_MART_SALES_SUMMARY", "PRICE_TIER", "NET_REVENUE",   "Net Revenue by Price Tier", x=20,  y=455, w=580, h=250),
        chart_visual("barChart",             "sm", "GOLD_MART_SALES_SUMMARY", "SUBCATEGORY","UNITS_SOLD",    "Units Sold by Subcategory", x=620, y=455, w=640, h=250),
    ])

def build_hr_page():
    r1 = card_row([
        ("hr", "GOLD_FACT_HR_METRICS", "Total Employees",        "Total Reviewed"),
        ("hr", "GOLD_FACT_HR_METRICS", "Active Employees",       "Active Employees"),
        ("hr", "GOLD_FACT_HR_METRICS", "Avg Annual Salary",      "Avg Salary"),
        ("hr", "GOLD_FACT_HR_METRICS", "Avg Performance Rating", "Avg Performance"),
        ("hr", "GOLD_FACT_HR_METRICS", "Total Promotions",       "Promotions"),
    ], y=55)
    return make_page("HR", "HR", 2,
        [text_visual("Human Resources Business Area", 20, 10, 1240, 38, 20)] + r1 + [
        chart_visual("clusteredColumnChart", "hr", "GOLD_FACT_HR_METRICS", "DEPARTMENT_CATEGORY", "ACTIVE_EMPLOYEE_COUNT",  "Headcount by Dept Category",       x=20,  y=185, w=580, h=250),
        chart_visual("barChart",             "hr", "GOLD_FACT_HR_METRICS", "DEPARTMENT_CATEGORY", "AVG_ANNUAL_SALARY",      "Avg Salary by Dept Category",      x=620, y=185, w=640, h=250),
        chart_visual("clusteredColumnChart", "hr", "GOLD_FACT_HR_METRICS", "DEPARTMENT_NAME",     "AVG_PERFORMANCE_RATING", "Avg Performance by Dept (Top 15)", x=20,  y=455, w=580, h=250),
        chart_visual("barChart",             "hr", "GOLD_FACT_HR_METRICS", "DEPARTMENT_CATEGORY", "PROMOTIONS",             "Promotions by Dept Category",      x=620, y=455, w=640, h=250),
    ])

def build_marketing_page():
    r1 = card_row([
        ("mkt", "GOLD_FACT_CAMPAIGN_PERFORMANCE", "Total Campaigns",   "Campaigns"),
        ("mkt", "GOLD_FACT_CAMPAIGN_PERFORMANCE", "Total Leads",       "Total Leads"),
        ("mkt", "GOLD_FACT_CAMPAIGN_PERFORMANCE", "Conversion Rate %", "Conv. Rate %"),
        ("mkt", "GOLD_FACT_CAMPAIGN_PERFORMANCE", "Total Ad Spend",    "Ad Spend"),
        ("mkt", "GOLD_FACT_CAMPAIGN_PERFORMANCE", "Avg ROAS",          "Avg ROAS"),
    ], y=55)
    return make_page("Marketing", "Marketing", 3,
        [text_visual("Marketing Business Area", 20, 10, 1240, 38, 20)] + r1 + [
        chart_visual("clusteredColumnChart", "mkt", "GOLD_FACT_CAMPAIGN_PERFORMANCE", "CAMPAIGN_TYPE", "TOTAL_LEADS",       "Leads by Campaign Type",    x=20,  y=185, w=580, h=250),
        chart_visual("barChart",             "mkt", "GOLD_FACT_CAMPAIGN_PERFORMANCE", "CAMPAIGN_GOAL", "CONVERTED_REVENUE", "Converted Revenue by Goal", x=620, y=185, w=640, h=250),
        chart_visual("clusteredColumnChart", "mkt", "GOLD_FACT_CAMPAIGN_PERFORMANCE", "CAMPAIGN_TYPE", "ROAS",              "ROAS by Campaign Type",     x=20,  y=455, w=580, h=250),
        chart_visual("barChart",             "mkt", "GOLD_FACT_CAMPAIGN_PERFORMANCE", "BUDGET_TIER",   "ACTUAL_SPEND_USD",  "Spend by Budget Tier",      x=620, y=455, w=640, h=250),
    ])

def build_supply_chain_page():
    r1 = card_row([
        ("inv", "GOLD_FACT_INVENTORY", "Total Inventory Value", "Inventory Value"),
        ("inv", "GOLD_FACT_INVENTORY", "Total Units on Hand",   "Units on Hand"),
        ("inv", "GOLD_FACT_INVENTORY", "Distinct SKUs",         "Distinct SKUs"),
        ("inv", "GOLD_FACT_INVENTORY", "OOS SKU Count",         "OOS SKUs"),
        ("inv", "GOLD_FACT_INVENTORY", "Low Stock SKU Count",   "Low Stock SKUs"),
    ], y=55)
    return make_page("SupplyChain", "Supply Chain", 4,
        [text_visual("Supply Chain Business Area", 20, 10, 1240, 38, 20)] + r1 + [
        chart_visual("clusteredColumnChart", "inv", "GOLD_FACT_INVENTORY", "CATEGORY",              "INVENTORY_VALUE",  "Inventory Value by Category", x=20,  y=185, w=580, h=250),
        chart_visual("barChart",             "inv", "GOLD_FACT_INVENTORY", "STOCK_STATUS",          "QUANTITY_ON_HAND", "Units by Stock Status",       x=620, y=185, w=640, h=250),
        chart_visual("clusteredColumnChart", "inv", "GOLD_FACT_INVENTORY", "PRICE_TIER",            "INVENTORY_VALUE",  "Inventory by Price Tier",     x=20,  y=455, w=580, h=250),
        chart_visual("barChart",             "inv", "GOLD_FACT_INVENTORY", "PRIMARY_SUPPLIER_TIER", "INVENTORY_VALUE",  "Inventory by Supplier Tier",  x=620, y=455, w=640, h=250),
    ])

def build_report_json():
    pages = [build_home_page(), build_retail_page(), build_hr_page(),
             build_marketing_page(), build_supply_chain_page()]
    return {
        "id": 0, "resourcePackages": [], "sections": pages,
        "config": json.dumps({
            "version": "5.51",
            "activeSectionIndex": 0,
            "defaultDrillFilterOtherVisuals": True,
            "themeCollection": {"baseTheme": {"name": "CY24SU06", "version": "5.51", "type": 2}},
        }, separators=(',', ':')),
    }

# ── File writers ──────────────────────────────────────────────────────────────

def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")

def write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")

def platform_json(item_type, display_name):
    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": item_type, "displayName": display_name},
        "config":   {"version": "2.0", "logicalId": uid()},
    }

# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    print("Generating PBIP project...")

    # Project file
    write_json(OUT / f"{PROJ}.pbip", {
        "version":   "1.0",
        "artifacts": [{"report": {"path": f"{PROJ}.Report"}}],
    })

    # Semantic Model (model.bim = TMSL JSON)
    write_json(MODEL_DIR / ".platform",       platform_json("SemanticModel", PROJ))
    write_json(MODEL_DIR / "definition.pbism", {"version": "1.0"})
    bim = build_model_bim()
    write_json(MODEL_DIR / "model.bim", bim)
    total_cols = sum(len(t["columns"]) for t in TABLES)
    total_meas = sum(len(t["measures"]) for t in TABLES)
    print(f"  model.bim: {len(TABLES)} tables, {total_cols} columns, {total_meas} measures, {len(RELATIONSHIPS)} relationships")

    # Report
    write_json(REPORT_DIR / ".platform",       platform_json("Report", PROJ))
    write_json(REPORT_DIR / "definition.pbir", {
        "version": "1.0",
        "datasetReference": {"byPath": {"path": f"../{PROJ}.SemanticModel"}},
    })
    report = build_report_json()
    write_json(REPORT_DIR / "report.json", report)
    n_vis = sum(len(p["visualContainers"]) for p in report["sections"])
    print(f"  report.json: {len(report['sections'])} pages, {n_vis} visuals")

    bim_kb  = (MODEL_DIR / "model.bim").stat().st_size  / 1024
    rep_kb  = (REPORT_DIR / "report.json").stat().st_size / 1024
    print(f"\nFile sizes: model.bim={bim_kb:.0f} KB, report.json={rep_kb:.0f} KB")
    print(f"\nDone! Open in Power BI Desktop:")
    print(f"  {OUT / PROJ}.pbip")
    print(f"\nOn first open -> Refresh to load data from Snowflake.")


if __name__ == "__main__":
    main()
