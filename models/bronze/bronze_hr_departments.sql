{{ config(materialized='view', tags=['bronze','hr']) }}

select
    DEPARTMENT_ID,
    DEPARTMENT_NAME,
    DEPARTMENT_CATEGORY,
    PARENT_DEPT_ID,
    HEADCOUNT_BUDGET,
    OPEX_BUDGET,
    CREATED_AT,
    UPDATED_AT,
    current_timestamp()  as _loaded_at
from {{ source('hr_raw', 'RAW_DEPARTMENTS') }}
