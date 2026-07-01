{{
    config(
        materialized = 'table',
        tags = ['silver', 'order_items'],
        cluster_by = ['order_id']
    )
}}

with deduped as (
    select *,
        row_number() over (
            partition by order_item_id
            order by updated_at desc
        ) as rn
    from {{ ref('bronze_order_items') }}
),

cleaned as (
    select
        order_item_id,
        order_id,
        product_id,
        quantity,
        unit_price,
        discount_amount,
        line_total,

        -- derived
        round(discount_amount / nullif(unit_price * quantity, 0) * 100, 2) as discount_pct,

        created_at,
        updated_at

    from deduped
    where rn = 1
      and quantity > 0
      and unit_price >= 0
)

select * from cleaned
