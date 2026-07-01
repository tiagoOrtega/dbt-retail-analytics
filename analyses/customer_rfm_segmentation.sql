/*
  customer_rfm_segmentation.sql
  ─────────────────────────────
  RFM (Recency · Frequency · Monetary) segmentation.
  Each customer is scored 1-5 on each axis, then assigned a named segment.
  Run with: dbt compile --select analyses/customer_rfm_segmentation
*/

with customer_orders as (
    select
        c.customer_id,
        c.full_name,
        c.email,
        c.loyalty_tier,
        c.city,
        c.country,
        datediff('day', max(o.order_date), current_date())   as recency_days,
        count(distinct o.order_id)                           as order_frequency,
        sum(o.total_amount)                                  as monetary_value,
        min(o.order_date)                                    as first_order_date,
        max(o.order_date)                                    as last_order_date
    from {{ ref('gold_dim_customers') }}  c
    join {{ ref('gold_fact_orders') }}    o  on o.customer_key = c.customer_key
    where o.is_void = false
    group by 1, 2, 3, 4, 5, 6
),

rfm_scored as (
    select
        *,
        ntile(5) over (order by recency_days desc)    as r_score,
        ntile(5) over (order by order_frequency)      as f_score,
        ntile(5) over (order by monetary_value)       as m_score
    from customer_orders
),

rfm_segmented as (
    select
        customer_id,
        full_name,
        email,
        loyalty_tier,
        city,
        country,
        recency_days,
        order_frequency,
        round(monetary_value, 2)                      as monetary_value,
        first_order_date,
        last_order_date,
        r_score,
        f_score,
        m_score,
        r_score + f_score + m_score                   as rfm_total,

        case
            when r_score >= 4 and f_score >= 4 and m_score >= 4 then 'Champions'
            when r_score >= 3 and f_score >= 4                   then 'Loyal Customers'
            when r_score >= 4 and f_score < 3                    then 'Recent Customers'
            when r_score >= 3 and f_score >= 3                   then 'Potential Loyalists'
            when r_score <= 2 and f_score >= 3                   then 'At Risk'
            when r_score <= 2 and f_score <= 2 and m_score >= 3  then 'Cant Lose Them'
            when r_score <= 1 and f_score <= 1                   then 'Lost'
            else 'Needs Attention'
        end                                           as rfm_segment

    from rfm_scored
)

select
    rfm_segment,
    count(*)                                          as customer_count,
    round(avg(recency_days), 1)                       as avg_recency_days,
    round(avg(order_frequency), 1)                    as avg_orders,
    round(avg(monetary_value), 2)                     as avg_monetary_value,
    round(sum(monetary_value), 2)                     as total_revenue,
    round(sum(monetary_value) / sum(sum(monetary_value)) over () * 100, 2) as revenue_share_pct
from rfm_segmented
group by rfm_segment
order by avg_monetary_value desc
