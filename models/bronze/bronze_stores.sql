{{
    config(
        materialized = 'view',
        tags = ['bronze', 'stores']
    )
}}

with source as (
    select * from {{ source('retail_raw', 'RAW_STORES') }}
),

renamed as (
    select
        store_id::integer             as store_id,
        store_code::varchar           as store_code,
        store_name::varchar           as store_name,
        upper(store_type)::varchar    as store_type,
        city::varchar                 as city,
        state::varchar                as state,
        country::varchar              as country,
        postal_code::varchar          as postal_code,
        open_date::date               as open_date,
        is_active::boolean            as is_active,
        created_at::timestamp_ntz     as created_at,
        updated_at::timestamp_ntz     as updated_at

    from source
)

select * from renamed
