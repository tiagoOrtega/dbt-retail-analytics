{{
    config(
        materialized = 'table',
        tags = ['gold', 'marketing', 'fact'],
        cluster_by = ['campaign_year', 'campaign_type']
    )
}}

-- Grain: one row per campaign
-- Combines campaign metadata, lead counts, conversions, and ad spend.

with campaigns as (
    select * from {{ ref('silver_campaigns') }}
),

leads as (
    select
        campaign_id,
        count(*)                                                as total_leads,
        count(case when is_converted then 1 end)               as converted_leads,
        count(case when lead_status = 'QUALIFIED' then 1 end)  as qualified_leads,
        count(case when lead_status = 'DISQUALIFIED' then 1 end) as disqualified_leads,
        count(case when is_existing_customer then 1 end)       as existing_customer_leads,
        sum(converted_amount_clean)                            as total_converted_revenue,
        avg(hours_to_first_contact)                            as avg_hours_to_contact,
        avg(case when is_converted then days_to_conversion end) as avg_days_to_conversion
    from {{ ref('silver_campaign_leads') }}
    group by 1
),

spend as (
    select
        campaign_id,
        sum(spend_usd)                                         as total_spend_usd,
        sum(impressions)                                       as total_impressions,
        sum(clicks)                                            as total_clicks
    from {{ ref('bronze_marketing_ad_spend') }}
    group by 1
),

final as (
    select
        {{ dbt_utils.generate_surrogate_key(['c.campaign_id']) }} as campaign_key,

        c.campaign_id,
        c.campaign_name,
        c.campaign_type,
        c.campaign_goal,
        c.status,
        c.start_date,
        c.end_date,
        c.campaign_duration_days,
        c.campaign_year,
        c.campaign_quarter,
        c.budget_tier,
        c.is_completed,

        -- budget & spend
        c.budget_usd                                            as planned_budget_usd,
        coalesce(s.total_spend_usd, 0)                         as actual_spend_usd,
        c.budget_usd - coalesce(s.total_spend_usd, 0)         as budget_remaining_usd,
        round(coalesce(s.total_spend_usd, 0) / nullif(c.budget_usd, 0) * 100, 2)
                                                                as budget_utilization_pct,

        -- reach
        coalesce(s.total_impressions, 0)                       as total_impressions,
        coalesce(s.total_clicks, 0)                            as total_clicks,
        round(coalesce(s.total_clicks, 0) / nullif(s.total_impressions, 0) * 100, 4)
                                                                as ctr_pct,
        round(coalesce(s.total_spend_usd, 0) / nullif(s.total_impressions, 0) * 1000, 4)
                                                                as cpm,

        -- leads
        coalesce(l.total_leads, 0)                             as total_leads,
        coalesce(l.qualified_leads, 0)                         as qualified_leads,
        coalesce(l.converted_leads, 0)                         as converted_leads,
        coalesce(l.existing_customer_leads, 0)                 as existing_customer_leads,
        round(coalesce(l.converted_leads, 0) / nullif(l.total_leads, 0) * 100, 2)
                                                                as conversion_rate_pct,
        round(coalesce(s.total_spend_usd, 0) / nullif(l.total_leads, 0), 2)
                                                                as cost_per_lead,
        round(coalesce(s.total_spend_usd, 0) / nullif(l.converted_leads, 0), 2)
                                                                as cost_per_conversion,

        -- revenue
        coalesce(l.total_converted_revenue, 0)                 as converted_revenue,
        round(coalesce(l.total_converted_revenue, 0) / nullif(s.total_spend_usd, 0), 2)
                                                                as roas,
        round((coalesce(l.total_converted_revenue, 0) - coalesce(s.total_spend_usd, 0))
              / nullif(s.total_spend_usd, 0) * 100, 2)         as roi_pct,

        -- velocity
        l.avg_hours_to_contact,
        l.avg_days_to_conversion

    from campaigns c
    left join leads  l on l.campaign_id = c.campaign_id
    left join spend  s on s.campaign_id = c.campaign_id
)

select * from final
