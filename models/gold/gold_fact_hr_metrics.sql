{{
    config(
        materialized = 'table',
        tags = ['gold', 'hr', 'fact'],
        cluster_by = ['department_id', 'review_year']
    )
}}

-- Grain: department × year × quarter
-- Aggregates headcount, salary totals, and performance from silver layers.

with employees as (
    select * from {{ ref('silver_employees') }}
),

reviews as (
    select * from {{ ref('silver_performance_reviews') }}
),

dept_year_quarter as (
    select
        e.department_id,
        e.department_name,
        e.department_category,
        r.review_year,
        r.review_quarter,

        -- headcount (distinct employees with a review this period)
        count(distinct e.employee_id)                           as reviewed_employee_count,
        count(distinct case when e.is_active then e.employee_id end)
                                                                as active_employee_count,

        -- salary
        avg(e.annual_salary)                                    as avg_annual_salary,
        sum(e.annual_salary)                                    as total_salary_cost,
        min(e.annual_salary)                                    as min_salary,
        max(e.annual_salary)                                    as max_salary,

        -- performance
        avg(r.performance_rating)                               as avg_performance_rating,
        count(case when r.performance_rating = 5 then 1 end)   as outstanding_count,
        count(case when r.performance_rating >= 4 then 1 end)   as high_performer_count,
        count(case when r.performance_rating <= 2 then 1 end)   as low_performer_count,

        -- goals & raises
        avg(r.goals_achieved_pct)                               as avg_goals_achieved_pct,
        count(case when r.is_promoted then 1 end)               as promotions,
        avg(r.salary_change_pct)                                as avg_salary_change_pct,

        -- tenure
        avg(e.tenure_years)                                     as avg_tenure_years

    from employees e
    join reviews r using (employee_id)
    group by 1, 2, 3, 4, 5
),

keyed as (
    select
        {{ dbt_utils.generate_surrogate_key([
            'department_id', 'review_year', 'review_quarter'
        ]) }}                                                   as hr_metric_key,
        *
    from dept_year_quarter
)

select * from keyed
