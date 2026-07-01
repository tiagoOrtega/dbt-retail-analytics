{{
    config(
        materialized = 'table',
        tags = ['silver', 'supply_chain']
    )
}}

with source as (
    select * from {{ ref('bronze_sc_suppliers') }}
),

final as (
    select
        supplier_id,
        supplier_name,
        supplier_type,
        contact_name,
        contact_email,
        contact_phone,
        country,
        city,
        payment_terms,
        lead_time_days,
        minimum_order_qty,
        status,
        rating,
        preferred_shipping,
        annual_contract_value,
        onboarding_date,

        -- derived
        (status = 'ACTIVE')                     as is_active,

        case
            when rating >= 4.5  then 'Preferred'
            when rating >= 3.5  then 'Approved'
            when rating >= 2.5  then 'Standard'
            else                     'Under Review'
        end                                     as supplier_tier,

        case
            when annual_contract_value >= 1000000 then 'Strategic'
            when annual_contract_value >= 250000  then 'Key'
            when annual_contract_value >= 50000   then 'Standard'
            else                                       'Small'
        end                                     as contract_tier,

        datediff('year', onboarding_date, current_date()) as years_as_supplier,

        created_at,
        updated_at

    from source
)

select * from final
