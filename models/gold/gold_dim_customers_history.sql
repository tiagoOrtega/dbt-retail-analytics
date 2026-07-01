{{
    config(
        materialized = 'table',
        tags = ['gold', 'dimension', 'customers', 'scd2']
    )
}}

/*
  SCD Type-2 customer history dimension.
  One row per customer per version — tracks changes to loyalty_tier, email,
  is_active, city, state, and postal_code over time.

  is_current_record = true  → active version
  is_current_record = false → historical version (superseded)
*/

select
    {{ dbt_utils.generate_surrogate_key(['customer_id', 'dbt_scd_id']) }} as customer_history_key,

    customer_id,
    first_name,
    last_name,
    email,
    loyalty_tier,
    is_active,
    city,
    state,
    country,
    postal_code,
    registration_date,

    -- SCD metadata
    dbt_scd_id                          as scd_record_id,
    dbt_updated_at                      as record_updated_at,
    dbt_valid_from                      as valid_from,
    dbt_valid_to                        as valid_to,
    (dbt_valid_to is null)              as is_current_record

from {{ ref('customers_scd2') }}
