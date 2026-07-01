{{
    config(
        materialized = 'table',
        tags = ['silver', 'marketing']
    )
}}

with source as (
    select * from {{ ref('bronze_marketing_campaigns') }}
),

final as (
    select
        campaign_id,
        campaign_name,
        campaign_type,
        campaign_goal,
        target_audience,
        start_date,
        end_date,
        status,
        budget_usd,
        target_leads,
        target_conversions,
        owner_email,

        -- derived
        datediff('day', start_date, end_date)   as campaign_duration_days,
        year(start_date)                        as campaign_year,
        quarter(start_date)                     as campaign_quarter,
        month(start_date)                       as campaign_start_month,

        case
            when budget_usd <  10000  then 'Small'
            when budget_usd <  50000  then 'Medium'
            when budget_usd < 200000  then 'Large'
            else                           'Enterprise'
        end                                     as budget_tier,

        (status = 'COMPLETED')                  as is_completed,
        (status = 'ACTIVE')                     as is_active,

        created_at,
        updated_at

    from source
)

select * from final
