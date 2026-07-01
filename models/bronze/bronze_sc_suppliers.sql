{{ config(materialized='view', tags=['bronze','supply_chain']) }}

select
    SUPPLIER_ID,
    SUPPLIER_NAME,
    SUPPLIER_TYPE,
    CONTACT_NAME,
    CONTACT_EMAIL,
    CONTACT_PHONE,
    COUNTRY,
    CITY,
    PAYMENT_TERMS,
    LEAD_TIME_DAYS,
    MINIMUM_ORDER_QTY,
    STATUS,
    RATING,
    PREFERRED_SHIPPING,
    ANNUAL_CONTRACT_VALUE,
    ONBOARDING_DATE,
    CREATED_AT,
    UPDATED_AT,
    current_timestamp()  as _loaded_at
from {{ source('supply_chain_raw', 'RAW_SUPPLIERS') }}
