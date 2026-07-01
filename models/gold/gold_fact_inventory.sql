{{
    config(
        materialized = 'table',
        tags = ['gold', 'supply_chain', 'fact'],
        cluster_by = ['snapshot_date']
    )
}}

-- Grain: product × store (latest snapshot)
-- Joins inventory with retail product and supplier data.

with inventory as (
    select * from {{ ref('silver_inventory') }}
),

products as (
    select
        product_id,
        product_key,
        product_name,
        sku,
        category,
        subcategory,
        brand,
        unit_price,
        price_tier
    from {{ ref('gold_dim_products') }}
    where is_active
),

stores as (
    select
        store_id,
        store_key,
        store_name,
        store_type,
        city   as store_city,
        state  as store_state,
        country as store_country
    from {{ ref('gold_dim_stores') }}
    where is_active
),

-- link product to its primary supplier via purchase orders (most recent PO)
po_latest as (
    select distinct
        product_id,
        first_value(supplier_id) over (
            partition by product_id
            order by order_date desc
        ) as primary_supplier_id
    from {{ ref('silver_purchase_orders') }}
    where not is_cancelled
),

suppliers as (
    select supplier_id, supplier_name, supplier_tier, country as supplier_country, lead_time_days
    from {{ ref('silver_suppliers') }}
    where is_active
),

final as (
    select
        {{ dbt_utils.generate_surrogate_key(['i.inventory_id']) }}  as inventory_key,

        i.inventory_id,
        i.product_id,
        i.store_id,
        i.snapshot_date,

        -- product attrs
        p.product_key,
        p.product_name,
        p.sku,
        p.category,
        p.subcategory,
        p.brand,
        p.unit_price,
        p.price_tier,

        -- store attrs
        s.store_key,
        s.store_name,
        s.store_type,
        s.store_city,
        s.store_state,
        s.store_country,

        -- supplier attrs
        sup.supplier_id   as primary_supplier_id,
        sup.supplier_name as primary_supplier_name,
        sup.supplier_tier,
        sup.supplier_country,
        sup.lead_time_days as supplier_lead_time_days,

        -- inventory metrics
        i.quantity_on_hand,
        i.quantity_reserved,
        i.quantity_in_transit,
        i.quantity_available,
        i.reorder_point,
        i.reorder_quantity,
        i.unit_cost,
        i.inventory_value,
        i.stock_status,
        i.is_low_stock,
        i.is_out_of_stock,
        i.days_since_last_receipt,
        i.days_since_last_sale,
        i.estimated_days_of_stock,

        -- margin
        round(p.unit_price - i.unit_cost, 2)                   as unit_margin,
        round((p.unit_price - i.unit_cost) / nullif(p.unit_price, 0) * 100, 2)
                                                                as margin_pct

    from inventory i
    left join products  p   on p.product_id   = i.product_id
    left join stores    s   on s.store_id     = i.store_id
    left join po_latest pl  on pl.product_id  = i.product_id
    left join suppliers sup on sup.supplier_id = pl.primary_supplier_id
)

select * from final
