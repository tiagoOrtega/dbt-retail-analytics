{{
    config(
        materialized = 'table',
        tags = ['silver', 'products'],
        cluster_by = ['category']
    )
}}

with deduped as (
    select *,
        row_number() over (
            partition by product_id
            order by updated_at desc
        ) as rn
    from {{ ref('bronze_products') }}
),

cleaned as (
    select
        product_id,
        sku,
        product_name,
        category,
        subcategory,
        brand,
        unit_cost,
        unit_price,
        weight_kg,

        -- derived margin
        case
            when unit_price > 0
            then round((unit_price - unit_cost) / unit_price * 100, 2)
            else null
        end                             as gross_margin_pct,

        -- price tier
        case
            when unit_price < 20    then 'LOW'
            when unit_price < 100   then 'MID'
            when unit_price < 500   then 'HIGH'
            else 'PREMIUM'
        end                             as price_tier,

        is_active,
        launch_date,
        created_at,
        updated_at

    from deduped
    where rn = 1
      and not (is_active = false and datediff('year', updated_at, current_timestamp()) > 1)
)

select * from cleaned
