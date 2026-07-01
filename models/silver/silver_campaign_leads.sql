{{
    config(
        materialized = 'table',
        tags = ['silver', 'marketing']
    )
}}

with source as (
    select * from {{ ref('bronze_marketing_leads') }}
),

final as (
    select
        lead_id,
        campaign_id,
        retail_customer_id,
        first_name,
        last_name,
        email,
        phone,
        lead_source,
        lead_status,
        channel,
        device_type,
        lead_created_at,
        first_contact_at,
        conversion_date,
        converted_amount,
        is_converted,
        utm_source,
        utm_medium,
        utm_campaign,
        country,

        -- derived
        (retail_customer_id is not null)        as is_existing_customer,

        case
            when channel in ('FACEBOOK','INSTAGRAM','TIKTOK','YOUTUBE','PINTEREST')
                then 'Social'
            when channel in ('GOOGLE_SEARCH','GOOGLE_DISPLAY')
                then 'Paid Search'
            when channel = 'EMAIL'  then 'Email'
            when channel = 'SMS'    then 'SMS'
            when channel = 'PUSH_NOTIFICATION' then 'Push'
            when channel = 'AFFILIATE' then 'Affiliate'
            else 'Other'
        end                                     as channel_group,

        datediff('hour', lead_created_at, first_contact_at)
                                                as hours_to_first_contact,
        datediff('day', lead_created_at::date, conversion_date)
                                                as days_to_conversion,

        coalesce(converted_amount, 0)           as converted_amount_clean,

        created_at

    from source
)

select * from final
