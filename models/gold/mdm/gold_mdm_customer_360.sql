{{
    config(
        materialized = 'table',
        tags = ['gold', 'mdm', 'customer'],
        cluster_by = ['has_retail_profile']
    )
}}

/*
  MDM — Customer 360
  Sources: RETAIL (gold_dim_customers) + MARKETING (silver_campaign_leads)
  Match key: email address (case-insensitive)
  One row per unique email address across both domains.
*/

with retail_customers as (
    select
        customer_id          as retail_customer_id,
        customer_key,
        lower(email)         as email_lower,
        first_name           as retail_first_name,
        last_name            as retail_last_name,
        loyalty_tier,
        is_active            as retail_is_active,
        city                 as retail_city,
        state                as retail_state,
        country              as retail_country,
        registration_date,
        discount_pct,
        free_shipping,
        points_multiplier
    from {{ ref('gold_dim_customers') }}
),

-- aggregate marketing lead data per email
marketing_leads as (
    select
        lower(email)                         as email_lower,
        max(retail_customer_id)              as mktg_retail_customer_id,
        count(distinct campaign_id)          as campaigns_engaged,
        count(*)                             as total_lead_events,
        sum(case when is_converted then 1 else 0 end) as total_conversions,
        sum(converted_amount_clean)          as total_converted_revenue,
        min(lead_created_at::date)           as first_lead_date,
        max(lead_created_at::date)           as last_lead_date,
        max(channel)                         as most_recent_channel,
        max(device_type)                     as most_recent_device
    from {{ ref('silver_campaign_leads') }}
    where email is not null
    group by 1
),

-- full outer join on email
combined as (
    select
        coalesce(r.email_lower, m.email_lower)      as mdm_email,

        -- retail identity
        r.retail_customer_id,
        r.customer_key,
        r.retail_first_name,
        r.retail_last_name,
        r.loyalty_tier,
        r.retail_is_active,
        r.retail_city,
        r.retail_state,
        r.retail_country,
        r.registration_date,
        r.discount_pct,
        r.free_shipping,
        r.points_multiplier,

        -- marketing engagement
        m.campaigns_engaged,
        m.total_lead_events,
        m.total_conversions,
        m.total_converted_revenue,
        m.first_lead_date,
        m.last_lead_date,
        m.most_recent_channel,
        m.most_recent_device,

        -- presence flags
        (r.retail_customer_id is not null)      as has_retail_profile,
        (m.email_lower is not null)             as has_marketing_profile,

        -- 360 segment
        case
            when r.retail_customer_id is not null and m.email_lower is not null
                then 'Known + Engaged'
            when r.retail_customer_id is not null
                then 'Known Only'
            when m.total_conversions > 0
                then 'Anonymous Converted'
            else
                'Marketing Only'
        end                                     as customer_360_segment,

        -- recency (days since last interaction across both sources)
        least(
            coalesce(datediff('day', r.registration_date, current_date()), 9999),
            coalesce(datediff('day', m.last_lead_date,    current_date()), 9999)
        )                                       as days_since_last_interaction

    from retail_customers r
    full outer join marketing_leads m
        on m.email_lower = r.email_lower
),

keyed as (
    select
        {{ dbt_utils.generate_surrogate_key(['mdm_email']) }} as customer_360_key,
        *
    from combined
)

select * from keyed
