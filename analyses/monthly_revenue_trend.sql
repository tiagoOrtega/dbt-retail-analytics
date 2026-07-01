/*
  monthly_revenue_trend.sql
  ─────────────────────────
  Monthly revenue trend with year-over-year comparison, rolling 3-month average,
  and channel (store type) breakdown.
  Run with: dbt compile --select analyses/monthly_revenue_trend
*/

with monthly_base as (
    select
        d.year_number                                          as order_year,
        d.month_number                                         as order_month,
        d.year_month,
        s.store_type,
        count(distinct fo.order_id)                            as order_count,
        count(distinct fo.customer_key)                        as unique_customers,
        sum(fo.total_amount)                                   as gross_revenue,
        sum(fo.discount_amount)                                as total_discount,
        sum(fo.total_amount - fo.discount_amount)              as net_revenue,
        avg(fo.total_amount)                                   as avg_order_value,
        sum(case when fo.is_void then 1 else 0 end)            as cancelled_orders,
        sum(case when fo.is_void then fo.total_amount else 0 end) as cancelled_revenue

    from {{ ref('gold_fact_orders') }}    fo
    join {{ ref('gold_dim_date') }}       d   on d.date_key    = fo.order_date_key
    join {{ ref('gold_dim_stores') }}     s   on s.store_key   = fo.store_key

    group by 1, 2, 3, 4
),

all_channels as (
    select
        order_year,
        order_month,
        year_month,
        'ALL'                                                  as store_type,
        sum(order_count)                                       as order_count,
        sum(unique_customers)                                  as unique_customers,
        sum(gross_revenue)                                     as gross_revenue,
        sum(total_discount)                                    as total_discount,
        sum(net_revenue)                                       as net_revenue,
        avg(avg_order_value)                                   as avg_order_value,
        sum(cancelled_orders)                                  as cancelled_orders,
        sum(cancelled_revenue)                                 as cancelled_revenue
    from monthly_base
    group by 1, 2, 3, 4
),

combined as (
    select * from monthly_base
    union all
    select * from all_channels
),

with_yoy as (
    select
        *,
        round(net_revenue / nullif(
            lag(net_revenue) over (
                partition by store_type, order_month
                order by order_year
            ), 0
        ) * 100 - 100, 2)                                     as yoy_growth_pct,

        lag(net_revenue) over (
            partition by store_type, order_month
            order by order_year
        )                                                      as prior_year_revenue,

        round(avg(net_revenue) over (
            partition by store_type
            order by order_year, order_month
            rows between 2 preceding and current row
        ), 2)                                                  as rolling_3m_avg_revenue

    from combined
)

select
    order_year,
    order_month,
    year_month,
    store_type,
    order_count,
    unique_customers,
    round(gross_revenue, 2)                                    as gross_revenue,
    round(total_discount, 2)                                   as total_discount,
    round(net_revenue, 2)                                      as net_revenue,
    round(avg_order_value, 2)                                  as avg_order_value,
    cancelled_orders,
    round(cancelled_revenue, 2)                                as cancelled_revenue,
    prior_year_revenue,
    yoy_growth_pct,
    rolling_3m_avg_revenue

from with_yoy
order by order_year, order_month, store_type
