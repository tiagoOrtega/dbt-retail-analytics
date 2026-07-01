{{
    config(
        materialized = 'view',
        tags = ['bronze', 'products']
    )
}}

with source as (
    select * from {{ source('retail_raw', 'RAW_PRODUCTS') }}
),

renamed as (
    select
        product_id::integer           as product_id,
        sku::varchar                  as sku,
        product_name::varchar         as product_name,
        category::varchar             as category,
        subcategory::varchar          as subcategory,
        brand::varchar                as brand,
        unit_cost::number(18, 4)      as unit_cost,
        unit_price::number(18, 4)     as unit_price,
        weight_kg::number(10, 3)      as weight_kg,
        is_active::boolean            as is_active,
        launch_date::date             as launch_date,
        created_at::timestamp_ntz     as created_at,
        updated_at::timestamp_ntz     as updated_at

    from source
)

select * from renamed
