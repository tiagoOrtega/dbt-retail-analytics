{{
    config(
        materialized = 'table',
        tags = ['silver', 'hr']
    )
}}

with source as (
    select * from {{ ref('bronze_hr_departments') }}
),

final as (
    select
        department_id,
        department_name,
        department_category,
        parent_dept_id,
        headcount_budget,
        opex_budget,

        -- derived
        (parent_dept_id is null)                    as is_top_level,
        round(opex_budget / nullif(headcount_budget, 0), 2) as budget_per_headcount,

        created_at,
        updated_at,
        _loaded_at
    from source
)

select * from final
