{{
    config(
        materialized = 'table',
        tags = ['silver', 'orders'],
        cluster_by = ['order_date']
    )
}}

with deduped as (
    select *,
        row_number() over (
            partition by order_id
            order by updated_at desc
        ) as rn
    from {{ ref('bronze_orders') }}
),

cleaned as (
    select
        order_id,
        customer_id,
        store_id,
        order_date,

        -- date parts for partitioning / reporting
        date_trunc('month', order_date)::date   as order_month,
        year(order_date)                        as order_year,
        quarter(order_date)                     as order_quarter,
        dayofweek(order_date)                   as order_day_of_week,

        order_status,
        payment_method,
        shipping_city,
        shipping_state,
        shipping_country,

        subtotal_amount,
        discount_amount,
        tax_amount,
        total_amount,

        -- derived flags
        (order_status in ('DELIVERED'))         as is_completed,
        (order_status in ('CANCELLED','RETURNED')) as is_void,
        (discount_amount > 0)                   as has_discount,

        created_at,
        updated_at

    from deduped
    where rn = 1
)

select * from cleaned
