{{
    config(
        materialized = 'view',
        tags = ['bronze', 'orders']
    )
}}

with source as (
    select * from {{ source('retail_raw', 'RAW_ORDERS') }}
),

renamed as (
    select
        order_id::integer                   as order_id,
        customer_id::integer                as customer_id,
        store_id::integer                   as store_id,
        order_date::date                    as order_date,
        upper(order_status)::varchar        as order_status,
        upper(payment_method)::varchar      as payment_method,
        shipping_address_city::varchar      as shipping_city,
        shipping_address_state::varchar     as shipping_state,
        shipping_address_country::varchar   as shipping_country,
        subtotal_amount::number(18, 4)      as subtotal_amount,
        discount_amount::number(18, 4)      as discount_amount,
        tax_amount::number(18, 4)           as tax_amount,
        total_amount::number(18, 4)         as total_amount,
        created_at::timestamp_ntz           as created_at,
        updated_at::timestamp_ntz           as updated_at

    from source
)

select * from renamed
