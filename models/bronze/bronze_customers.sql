{{
    config(
        materialized = 'view',
        tags = ['bronze', 'customers']
    )
}}

with source as (
    select * from {{ source('retail_raw', 'RAW_CUSTOMERS') }}
),

renamed as (
    select
        -- keys
        customer_id::integer          as customer_id,

        -- personal info
        first_name::varchar           as first_name,
        last_name::varchar            as last_name,
        trim(lower(email))::varchar   as email,
        phone::varchar                as phone,
        date_of_birth::date           as date_of_birth,
        upper(gender)::varchar        as gender,

        -- location
        city::varchar                 as city,
        state::varchar                as state,
        country::varchar              as country,
        postal_code::varchar          as postal_code,

        -- loyalty
        upper(loyalty_tier)::varchar  as loyalty_tier,

        -- meta
        registration_date::date       as registration_date,
        is_active::boolean            as is_active,
        created_at::timestamp_ntz     as created_at,
        updated_at::timestamp_ntz     as updated_at

    from source
)

select * from renamed
