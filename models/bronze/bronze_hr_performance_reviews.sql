{{ config(materialized='view', tags=['bronze','hr']) }}

select
    REVIEW_ID,
    EMPLOYEE_ID,
    REVIEWER_ID,
    REVIEW_DATE,
    REVIEW_TYPE,
    PERFORMANCE_RATING,
    RATING_LABEL,
    GOALS_ACHIEVED_PCT,
    COMMENTS,
    SALARY_CHANGE_PCT,
    IS_PROMOTED,
    CREATED_AT,
    current_timestamp()  as _loaded_at
from {{ source('hr_raw', 'RAW_PERFORMANCE_REVIEWS') }}
