{{
    config(
        materialized = 'table',
        tags = ['gold', 'fact', 'order_items'],
        cluster_by = ['order_key', 'product_key']
    )
}}

with items as (
    select * from {{ ref('silver_order_items') }}
),

orders as (
    select order_id, order_key, customer_key, store_key, order_date_key
    from {{ ref('gold_fact_orders') }}
),

products as (
    select product_id, product_key from {{ ref('gold_dim_products') }}
),

final as (
    select
        {{ dbt_utils.generate_surrogate_key(['i.order_item_id']) }} as order_item_key,

        i.order_item_id,
        o.order_key,
        o.customer_key,
        o.store_key,
        o.order_date_key,
        p.product_key,

        -- measures
        i.quantity,
        i.unit_price,
        i.discount_amount,
        i.discount_pct,
        i.line_total,
        i.quantity * i.unit_price                                   as gross_revenue,

        -- audit
        i.created_at,
        i.updated_at

    from items i
    left join orders  o using (order_id)
    left join products p using (product_id)
)

select * from final
