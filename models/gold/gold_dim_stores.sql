{{
    config(
        materialized = 'table',
        tags = ['gold', 'dimension', 'stores']
    )
}}

select
    {{ dbt_utils.generate_surrogate_key(['store_id']) }}  as store_key,
    store_id,
    store_code,
    store_name,
    store_type,
    city,
    state,
    country,
    postal_code,
    open_date,
    years_open,
    is_active,
    created_at,
    updated_at

from {{ ref('silver_stores') }}
