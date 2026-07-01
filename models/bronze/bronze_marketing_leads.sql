{{ config(materialized='view', tags=['bronze','marketing']) }}

select
    LEAD_ID,
    CAMPAIGN_ID,
    RETAIL_CUSTOMER_ID,
    FIRST_NAME,
    LAST_NAME,
    EMAIL,
    PHONE,
    LEAD_SOURCE,
    LEAD_STATUS,
    CHANNEL,
    DEVICE_TYPE,
    LEAD_CREATED_AT,
    FIRST_CONTACT_AT,
    CONVERSION_DATE,
    CONVERTED_AMOUNT,
    IS_CONVERTED,
    UTM_SOURCE,
    UTM_MEDIUM,
    UTM_CAMPAIGN,
    COUNTRY,
    CREATED_AT,
    current_timestamp()  as _loaded_at
from {{ source('marketing_raw', 'RAW_CAMPAIGN_LEADS') }}
