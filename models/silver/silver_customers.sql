{{
    config(
        materialized = 'table',
        tags = ['silver', 'customers'],
        cluster_by = ['loyalty_tier', 'country']
    )
}}

with deduped as (
    select *,
        row_number() over (
            partition by customer_id
            order by updated_at desc
        ) as rn
    from {{ ref('bronze_customers') }}
),

cleaned as (
    select
        customer_id,
        trim(first_name)                                    as first_name,
        trim(last_name)                                     as last_name,
        trim(first_name) || ' ' || trim(last_name)          as full_name,
        email,
        phone,
        date_of_birth,
        gender,

        -- derived age bucket
        case
            when date_of_birth is null then 'UNKNOWN'
            when datediff('year', date_of_birth, current_date()) < 18 then '<18'
            when datediff('year', date_of_birth, current_date()) between 18 and 24 then '18-24'
            when datediff('year', date_of_birth, current_date()) between 25 and 34 then '25-34'
            when datediff('year', date_of_birth, current_date()) between 35 and 44 then '35-44'
            when datediff('year', date_of_birth, current_date()) between 45 and 54 then '45-54'
            when datediff('year', date_of_birth, current_date()) between 55 and 64 then '55-64'
            else '65+'
        end                                                 as age_bucket,

        city,
        state,
        country,
        postal_code,
        loyalty_tier,
        registration_date,
        is_active,

        -- profile completeness flag
        (
            first_name is not null
            and last_name is not null
            and email is not null
            and date_of_birth is not null
            and city is not null
        )                                                   as is_profile_complete,

        created_at,
        updated_at

    from deduped
    where rn = 1
)

select * from cleaned
