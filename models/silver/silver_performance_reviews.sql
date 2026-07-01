{{
    config(
        materialized = 'table',
        tags = ['silver', 'hr']
    )
}}

with source as (
    select * from {{ ref('bronze_hr_performance_reviews') }}
),

final as (
    select
        review_id,
        employee_id,
        reviewer_id,
        review_date,
        review_type,
        performance_rating,
        rating_label,
        goals_achieved_pct,
        comments,
        salary_change_pct,
        is_promoted,

        -- derived
        year(review_date)                       as review_year,
        quarter(review_date)                    as review_quarter,
        month(review_date)                      as review_month,

        case
            when performance_rating >= 4 then 'High Performer'
            when performance_rating = 3  then 'Solid Performer'
            else                              'Needs Development'
        end                                     as performance_band,

        (goals_achieved_pct >= 100)             as goals_fully_met,
        (salary_change_pct > 0)                 as received_raise,

        created_at

    from source
)

select * from final
