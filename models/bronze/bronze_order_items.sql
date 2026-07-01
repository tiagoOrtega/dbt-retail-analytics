{{
    config(
        materialized = 'view',
        tags = ['bronze', 'order_items']
    )
}}

with source as (
    select * from {{ source('retail_raw', 'RAW_ORDER_ITEMS') }}
),

renamed as (
    select
        order_item_id::integer        as order_item_id,
        order_id::integer             as order_id,
        product_id::integer           as product_id,
        quantity::integer             as quantity,
        unit_price::number(18, 4)     as unit_price,
        discount_amount::number(18, 4) as discount_amount,
        line_total::number(18, 4)     as line_total,
        created_at::timestamp_ntz     as created_at,
        updated_at::timestamp_ntz     as updated_at

    from source
)

select * from renamed
