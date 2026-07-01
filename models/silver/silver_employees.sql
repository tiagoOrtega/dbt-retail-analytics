{{
    config(
        materialized = 'table',
        tags = ['silver', 'hr']
    )
}}

with source as (
    select * from {{ ref('bronze_hr_employees') }}
),

departments as (
    select department_id, department_name, department_category
    from {{ ref('silver_departments') }}
),

final as (
    select
        e.employee_id,
        e.first_name,
        e.last_name,
        e.email,
        e.phone,
        e.date_of_birth,
        e.hire_date,
        e.termination_date,
        e.department_id,
        d.department_name,
        d.department_category,
        e.job_title,
        e.employment_type,
        e.status,
        e.annual_salary,
        e.store_id,
        e.manager_id,
        e.city,
        e.state,
        e.country,

        -- derived fields
        datediff('year', e.date_of_birth, current_date())       as age_years,
        datediff('day',  e.hire_date, coalesce(e.termination_date, current_date())) as tenure_days,
        round(datediff('day', e.hire_date, coalesce(e.termination_date, current_date())) / 365.25, 1)
                                                                 as tenure_years,
        (e.status = 'ACTIVE')                                    as is_active,
        round(e.annual_salary / 12, 2)                           as monthly_salary,
        case
            when e.annual_salary <  50000 then 'Band 1: <50k'
            when e.annual_salary < 100000 then 'Band 2: 50-100k'
            when e.annual_salary < 150000 then 'Band 3: 100-150k'
            when e.annual_salary < 200000 then 'Band 4: 150-200k'
            else                               'Band 5: 200k+'
        end                                                      as salary_band,

        e.created_at,
        e.updated_at

    from source e
    left join departments d using (department_id)
)

select * from final
