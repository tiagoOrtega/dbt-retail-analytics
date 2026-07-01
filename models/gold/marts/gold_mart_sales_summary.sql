{{
    config(
        materialized = 'table',
        tags = ['gold', 'mart', 'sales'],
        cluster_by = ['order_year', 'order_month_number']
    )
}}

with facts as (
    select
        -- date attributes (no daily date_key — this is a monthly summary)
        d.year_number                                           as order_year,
        d.month_number                                          as order_month_number,
        d.month_name                                            as order_month_name,
        d.year_month,

        -- store attributes
        s.store_key,
        s.store_name,
        s.store_type,
        s.city                                                  as store_city,
        s.country                                               as store_country,

        -- product attributes
        p.category,
        p.subcategory,
        p.price_tier,

        -- metrics
        count(distinct fo.order_id)                             as order_count,
        count(distinct fo.customer_key)                         as unique_customers,
        sum(foi.quantity)                                       as units_sold,
        sum(foi.gross_revenue)                                  as gross_revenue,
        sum(foi.discount_amount)                                as total_discount,
        sum(foi.line_total)                                     as net_revenue,
        avg(fo.total_amount)                                    as avg_order_value,
        sum(case when fo.is_void then 1 else 0 end)             as cancelled_orders

    from {{ ref('gold_fact_order_items') }}  foi
    join {{ ref('gold_fact_orders') }}       fo  using (order_key)
    join {{ ref('gold_dim_date') }}          d   on d.date_key    = foi.order_date_key
    join {{ ref('gold_dim_stores') }}        s   on s.store_key   = foi.store_key
    join {{ ref('gold_dim_products') }}      p   on p.product_key = foi.product_key

    group by 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12
),

keyed as (
    select
        {{ dbt_utils.generate_surrogate_key([
            'order_year', 'order_month_number', 'store_key', 'category', 'subcategory', 'price_tier'
        ]) }}   as summary_key,
        *
    from facts
)

select * from keyed
