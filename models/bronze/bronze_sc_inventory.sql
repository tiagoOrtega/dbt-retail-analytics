{{ config(materialized='view', tags=['bronze','supply_chain']) }}

select
    INVENTORY_ID,
    PRODUCT_ID,
    STORE_ID,
    QUANTITY_ON_HAND,
    QUANTITY_RESERVED,
    QUANTITY_IN_TRANSIT,
    REORDER_POINT,
    REORDER_QUANTITY,
    UNIT_COST,
    INVENTORY_VALUE,
    LAST_RECEIVED_DATE,
    LAST_SOLD_DATE,
    IS_LOW_STOCK,
    IS_OUT_OF_STOCK,
    SNAPSHOT_DATE,
    CREATED_AT,
    UPDATED_AT,
    current_timestamp()  as _loaded_at
from {{ source('supply_chain_raw', 'RAW_INVENTORY') }}
