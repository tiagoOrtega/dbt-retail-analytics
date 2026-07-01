{{
    config(
        materialized = 'table',
        tags = ['silver', 'supply_chain']
    )
}}

with source as (
    select * from {{ ref('bronze_sc_purchase_orders') }}
),

final as (
    select
        po_id,
        po_number,
        supplier_id,
        product_id,
        store_id,
        order_date,
        expected_delivery,
        actual_delivery,
        quantity_ordered,
        quantity_received,
        unit_cost,
        total_cost,
        status,
        shipping_method,

        -- derived
        year(order_date)                        as order_year,
        quarter(order_date)                     as order_quarter,
        month(order_date)                       as order_month,

        datediff('day', order_date, expected_delivery)
                                                as expected_lead_time_days,
        datediff('day', order_date, actual_delivery)
                                                as actual_lead_time_days,
        datediff('day', expected_delivery, actual_delivery)
                                                as delivery_delay_days,

        (actual_delivery <= expected_delivery)  as is_on_time,

        case
            when status = 'RECEIVED' then quantity_received / nullif(quantity_ordered, 0) * 100
            when status = 'PARTIAL'  then quantity_received / nullif(quantity_ordered, 0) * 100
            else null
        end                                     as fill_rate_pct,

        (quantity_received * unit_cost)         as received_value,
        total_cost - (quantity_received * unit_cost) as outstanding_value,

        (status in ('CANCELLED'))               as is_cancelled,
        (status in ('RECEIVED', 'PARTIAL'))     as is_delivered,

        created_at,
        updated_at

    from source
)

select * from final
