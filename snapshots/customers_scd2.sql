{% snapshot customers_scd2 %}

{{
    config(
        target_schema = 'SNAPSHOTS',
        unique_key    = 'CUSTOMER_ID',
        strategy      = 'check',
        check_cols    = ['LOYALTY_TIER', 'EMAIL', 'IS_ACTIVE', 'CITY', 'STATE', 'POSTAL_CODE'],
    )
}}

select
    CUSTOMER_ID,
    FIRST_NAME,
    LAST_NAME,
    EMAIL,
    LOYALTY_TIER,
    IS_ACTIVE,
    CITY,
    STATE,
    COUNTRY,
    POSTAL_CODE,
    REGISTRATION_DATE,
    UPDATED_AT

from {{ source('retail_raw', 'RAW_CUSTOMERS') }}

{% endsnapshot %}
