{{
    config(
        materialized = 'table',
        tags = ['gold', 'mdm', 'product'],
        cluster_by = ['category']
    )
}}

/*
  MDM — Product 360
  Sources: RETAIL (gold_dim_products) + SUPPLY CHAIN (silver_inventory, silver_purchase_orders, silver_suppliers)
  Match key: product_id (retail product_id referenced in supply chain tables)
  One row per product.
*/

with products as (
    select
        product_id,
        product_key,
        product_name,
        sku,
        category,
        subcategory,
        brand,
        unit_cost        as retail_unit_cost,
        unit_price,
        price_tier,
        is_active        as retail_is_active,
        launch_date
    from {{ ref('gold_dim_products') }}
),

-- aggregate current inventory across all stores
inventory_agg as (
    select
        product_id,
        count(distinct store_id)                                as stores_stocking,
        sum(quantity_on_hand)                                   as total_qty_on_hand,
        sum(quantity_available)                                 as total_qty_available,
        sum(quantity_in_transit)                                as total_qty_in_transit,
        sum(inventory_value)                                    as total_inventory_value,
        avg(unit_cost)                                          as avg_sc_unit_cost,
        count(case when is_out_of_stock then 1 end)             as stores_oos,
        count(case when is_low_stock    then 1 end)             as stores_low_stock
    from {{ ref('silver_inventory') }}
    group by 1
),

-- aggregate PO history per product
po_agg as (
    select
        product_id,
        count(*)                                                as total_pos,
        sum(total_cost)                                         as total_po_value,
        avg(actual_lead_time_days)                              as avg_lead_time_days,
        sum(case when is_on_time    then 1 else 0 end)          as on_time_deliveries,
        sum(case when is_delivered  then 1 else 0 end)          as delivered_pos,
        avg(fill_rate_pct)                                      as avg_fill_rate_pct,
        max(order_date)                                         as last_po_date,
        count(distinct supplier_id)                             as supplier_count
    from {{ ref('silver_purchase_orders') }}
    where not is_cancelled
    group by 1
),

-- primary supplier per product (highest PO value)
primary_supplier as (
    select
        po.product_id,
        po.supplier_id,
        s.supplier_name,
        s.supplier_tier,
        s.country        as supplier_country,
        s.lead_time_days as supplier_lead_time_days,
        sum(po.total_cost) as total_po_value
    from {{ ref('silver_purchase_orders') }} po
    join {{ ref('silver_suppliers') }}       s  using (supplier_id)
    where not po.is_cancelled
    group by 1, 2, 3, 4, 5, 6
    qualify row_number() over (partition by product_id order by total_po_value desc) = 1
),

final as (
    select
        {{ dbt_utils.generate_surrogate_key(['p.product_id']) }} as product_360_key,

        p.product_id,
        p.product_key,
        p.product_name,
        p.sku,
        p.category,
        p.subcategory,
        p.brand,
        p.price_tier,
        p.retail_is_active,
        p.launch_date,

        -- pricing & cost
        p.retail_unit_cost,
        p.unit_price,
        coalesce(i.avg_sc_unit_cost, p.retail_unit_cost)        as blended_unit_cost,
        round(p.unit_price - coalesce(i.avg_sc_unit_cost, p.retail_unit_cost), 2)
                                                                 as unit_margin,
        round((p.unit_price - coalesce(i.avg_sc_unit_cost, p.retail_unit_cost))
              / nullif(p.unit_price, 0) * 100, 2)               as margin_pct,

        -- inventory position
        coalesce(i.stores_stocking,       0)                    as stores_stocking,
        coalesce(i.total_qty_on_hand,     0)                    as total_qty_on_hand,
        coalesce(i.total_qty_available,   0)                    as total_qty_available,
        coalesce(i.total_qty_in_transit,  0)                    as total_qty_in_transit,
        coalesce(i.total_inventory_value, 0)                    as total_inventory_value,
        coalesce(i.stores_oos,        0)                        as stores_oos,
        coalesce(i.stores_low_stock,  0)                        as stores_low_stock,

        -- supply chain health
        coalesce(po.total_pos,         0)                       as total_purchase_orders,
        coalesce(po.total_po_value,    0)                       as total_po_value,
        coalesce(po.avg_lead_time_days, ps.supplier_lead_time_days)
                                                                 as effective_lead_time_days,
        round(coalesce(po.on_time_deliveries, 0) / nullif(po.delivered_pos, 0) * 100, 2)
                                                                 as on_time_delivery_pct,
        coalesce(po.avg_fill_rate_pct, 0)                       as avg_fill_rate_pct,
        po.last_po_date,
        coalesce(po.supplier_count, 0)                          as supplier_count,

        -- primary supplier
        ps.supplier_id       as primary_supplier_id,
        ps.supplier_name     as primary_supplier_name,
        ps.supplier_tier     as primary_supplier_tier,
        ps.supplier_country  as primary_supplier_country

    from products         p
    left join inventory_agg   i  on i.product_id  = p.product_id
    left join po_agg          po on po.product_id = p.product_id
    left join primary_supplier ps on ps.product_id = p.product_id
)

select * from final
