{{
    config(
        materialized = 'table',
        tags = ['silver', 'supply_chain']
    )
}}

with source as (
    select * from {{ ref('bronze_sc_inventory') }}
),

final as (
    select
        inventory_id,
        product_id,
        store_id,
        quantity_on_hand,
        quantity_reserved,
        quantity_in_transit,
        reorder_point,
        reorder_quantity,
        unit_cost,
        inventory_value,
        last_received_date,
        last_sold_date,
        is_low_stock,
        is_out_of_stock,
        snapshot_date,

        -- derived
        (quantity_on_hand - quantity_reserved)  as quantity_available,

        case
            when quantity_on_hand = 0                   then 'Out of Stock'
            when quantity_on_hand <= reorder_point       then 'Low Stock'
            when quantity_on_hand <= reorder_point * 2   then 'Normal'
            else                                              'Overstocked'
        end                                     as stock_status,

        datediff('day', last_received_date, snapshot_date) as days_since_last_receipt,
        datediff('day', last_sold_date,     snapshot_date) as days_since_last_sale,

        round(
            quantity_on_hand / nullif(
                -- rough daily sales rate: assume sold once every `days_since_last_sale` days
                greatest(datediff('day', last_sold_date, snapshot_date), 1), 0
            ), 1
        )                                       as estimated_days_of_stock,

        created_at,
        updated_at

    from source
)

select * from final
