{{
    config(
        materialized = 'table',
        tags = ['gold', 'mdm', 'location'],
        cluster_by = ['store_type']
    )
}}

/*
  MDM — Location 360
  Sources: RETAIL (gold_dim_stores) + HR (silver_employees)
  Match key: store_id (employees with store_id = physical retail assignment)
  One row per store.
*/

with stores as (
    select
        store_id,
        store_key,
        store_name,
        store_code,
        store_type,
        city,
        state,
        country,
        postal_code,
        open_date,
        is_active
    from {{ ref('gold_dim_stores') }}
),

-- headcount per store from HR
store_headcount as (
    select
        store_id,
        count(*)                                            as total_employees,
        count(case when is_active then 1 end)              as active_employees,
        count(case when employment_type = 'FULL_TIME' then 1 end) as full_time_employees,
        count(case when employment_type = 'PART_TIME' then 1 end) as part_time_employees,
        count(case when employment_type = 'CONTRACT'  then 1 end) as contract_employees,
        avg(annual_salary)                                 as avg_salary,
        sum(annual_salary)                                 as total_salary_cost,
        avg(tenure_years)                                  as avg_tenure_years,
        count(distinct department_id)                      as departments_represented
    from {{ ref('silver_employees') }}
    where store_id is not null
    group by 1
),

-- most recent inventory snapshot per store
store_inventory as (
    select
        store_id,
        count(distinct product_id)                         as distinct_skus,
        sum(quantity_on_hand)                              as total_units_on_hand,
        sum(inventory_value)                               as total_inventory_value,
        count(case when is_out_of_stock then 1 end)        as oos_sku_count,
        count(case when is_low_stock    then 1 end)        as low_stock_sku_count
    from {{ ref('silver_inventory') }}
    where snapshot_date = (select max(snapshot_date) from {{ ref('silver_inventory') }})
    group by 1
),

final as (
    select
        {{ dbt_utils.generate_surrogate_key(['s.store_id']) }} as location_360_key,

        s.store_id,
        s.store_key,
        s.store_name,
        s.store_code,
        s.store_type,
        s.city,
        s.state,
        s.country,
        s.postal_code,
        s.open_date,
        s.is_active,

        -- HR workforce data
        coalesce(h.total_employees,       0)               as total_employees,
        coalesce(h.active_employees,      0)               as active_employees,
        coalesce(h.full_time_employees,   0)               as full_time_employees,
        coalesce(h.part_time_employees,   0)               as part_time_employees,
        coalesce(h.contract_employees,    0)               as contract_employees,
        coalesce(h.avg_salary,            0)               as avg_employee_salary,
        coalesce(h.total_salary_cost,     0)               as total_salary_cost,
        coalesce(h.avg_tenure_years,      0)               as avg_employee_tenure_years,
        coalesce(h.departments_represented, 0)             as departments_count,

        -- inventory snapshot
        coalesce(i.distinct_skus,          0)              as distinct_skus,
        coalesce(i.total_units_on_hand,    0)              as total_units_on_hand,
        coalesce(i.total_inventory_value,  0)              as total_inventory_value,
        coalesce(i.oos_sku_count,          0)              as oos_sku_count,
        coalesce(i.low_stock_sku_count,    0)              as low_stock_sku_count,

        -- combined KPIs
        round(coalesce(i.total_inventory_value, 0)
              / nullif(h.active_employees, 0), 2)          as inventory_per_employee,
        round(coalesce(h.total_salary_cost, 0)
              / 12, 2)                                     as monthly_payroll_cost,

        -- store profile
        case
            when s.store_type = 'PHYSICAL' and coalesce(h.active_employees, 0) >= 50 then 'Large Store'
            when s.store_type = 'PHYSICAL' and coalesce(h.active_employees, 0) >= 20 then 'Mid Store'
            when s.store_type = 'PHYSICAL' then 'Small Store'
            when s.store_type = 'ONLINE'   then 'E-Commerce'
            else 'Kiosk'
        end                                                as location_size_category

    from stores          s
    left join store_headcount  h on h.store_id = s.store_id
    left join store_inventory  i on i.store_id = s.store_id
)

select * from final
