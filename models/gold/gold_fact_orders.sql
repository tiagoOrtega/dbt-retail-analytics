{{
    config(
        materialized = 'table',
        tags = ['gold', 'fact', 'orders'],
        cluster_by = ['order_date_key', 'store_key']
    )
}}

with orders as (
    select * from {{ ref('silver_orders') }}
),

customers as (
    select customer_id, customer_key from {{ ref('gold_dim_customers') }}
),

stores as (
    select store_id, store_key from {{ ref('gold_dim_stores') }}
),

dates as (
    select calendar_date, date_key from {{ ref('gold_dim_date') }}
),

payment_labels as (
    select * from {{ ref('payment_method_labels') }}
),

final as (
    select
        -- surrogate key
        {{ dbt_utils.generate_surrogate_key(['o.order_id']) }}  as order_key,

        -- natural key
        o.order_id,

        -- foreign keys
        c.customer_key,
        s.store_key,
        d.date_key                                              as order_date_key,

        -- degenerate dimensions
        o.order_status,
        o.payment_method,
        pl.payment_method_label,
        pl.payment_category,
        pl.is_digital                                           as is_digital_payment,
        o.shipping_city,
        o.shipping_state,
        o.shipping_country,
        o.order_year,
        o.order_quarter,
        o.order_month,
        o.order_day_of_week,

        -- flags
        o.is_completed,
        o.is_void,
        o.has_discount,

        -- measures
        o.subtotal_amount,
        o.discount_amount,
        o.tax_amount,
        o.total_amount,

        -- audit
        o.created_at,
        o.updated_at

    from orders o
    left join customers     c   using (customer_id)
    left join stores        s   using (store_id)
    left join dates         d   on d.calendar_date    = o.order_date
    left join payment_labels pl  on pl.payment_method_code = o.payment_method
)

select * from final
