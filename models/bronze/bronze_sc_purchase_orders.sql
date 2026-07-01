{{ config(materialized='view', tags=['bronze','supply_chain']) }}

select
    PO_ID,
    PO_NUMBER,
    SUPPLIER_ID,
    PRODUCT_ID,
    STORE_ID,
    ORDER_DATE,
    EXPECTED_DELIVERY,
    ACTUAL_DELIVERY,
    QUANTITY_ORDERED,
    QUANTITY_RECEIVED,
    UNIT_COST,
    TOTAL_COST,
    STATUS,
    SHIPPING_METHOD,
    NOTES,
    CREATED_AT,
    UPDATED_AT,
    current_timestamp()  as _loaded_at
from {{ source('supply_chain_raw', 'RAW_PURCHASE_ORDERS') }}
