{{
    config(
        materialized = 'table',
        tags = ['gold', 'dimension', 'customers']
    )
}}

with customers as (
    select * from {{ ref('silver_customers') }}
),

tier_config as (
    select * from {{ ref('loyalty_tier_config') }}
),

final as (
    select
        {{ dbt_utils.generate_surrogate_key(['c.customer_id']) }} as customer_key,

        c.customer_id,
        c.full_name,
        c.first_name,
        c.last_name,
        c.email,
        c.phone,
        c.date_of_birth,
        c.gender,
        c.age_bucket,
        c.city,
        c.state,
        c.country,
        c.postal_code,
        c.loyalty_tier,

        -- tier benefits from seed
        coalesce(tc.min_annual_spend, 0)        as min_annual_spend,
        coalesce(tc.discount_pct, 0)            as discount_pct,
        coalesce(tc.free_shipping, false)       as free_shipping,
        coalesce(tc.priority_support, false)    as priority_support,
        coalesce(tc.points_multiplier, 1.0)     as points_multiplier,

        c.registration_date,
        c.is_active,
        c.is_profile_complete,
        c.created_at,
        c.updated_at

    from customers c
    left join tier_config tc on tc.tier_name = c.loyalty_tier
)

select * from final
