{{ config(materialized='view', tags=['bronze','marketing']) }}

select
    CAMPAIGN_ID,
    CAMPAIGN_NAME,
    CAMPAIGN_TYPE,
    CAMPAIGN_GOAL,
    TARGET_AUDIENCE,
    START_DATE,
    END_DATE,
    STATUS,
    BUDGET_USD,
    TARGET_LEADS,
    TARGET_CONVERSIONS,
    OWNER_EMAIL,
    CREATED_AT,
    UPDATED_AT,
    current_timestamp()  as _loaded_at
from {{ source('marketing_raw', 'RAW_CAMPAIGNS') }}
