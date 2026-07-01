{{ config(materialized='view', tags=['bronze','marketing']) }}

select
    SPEND_ID,
    CAMPAIGN_ID,
    CHANNEL,
    SPEND_DATE,
    IMPRESSIONS,
    CLICKS,
    SPEND_USD,
    CPM,
    CPC,
    CTR,
    CREATED_AT,
    current_timestamp()  as _loaded_at
from {{ source('marketing_raw', 'RAW_AD_SPEND') }}
