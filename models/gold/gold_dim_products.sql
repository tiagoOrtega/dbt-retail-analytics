{{
    config(
        materialized = 'table',
        tags = ['gold', 'dimension', 'products']
    )
}}

select
    {{ dbt_utils.generate_surrogate_key(['product_id']) }}  as product_key,
    product_id,
    sku,
    product_name,
    category,
    subcategory,
    brand,
    unit_cost,
    unit_price,
    gross_margin_pct,
    price_tier,
    weight_kg,
    is_active,
    launch_date,
    created_at,
    updated_at

from {{ ref('silver_products') }}
