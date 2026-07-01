{{ config(materialized='view', tags=['bronze','hr']) }}

select
    EMPLOYEE_ID,
    FIRST_NAME,
    LAST_NAME,
    EMAIL,
    PHONE,
    DATE_OF_BIRTH,
    HIRE_DATE,
    TERMINATION_DATE,
    DEPARTMENT_ID,
    JOB_TITLE,
    EMPLOYMENT_TYPE,
    STATUS,
    ANNUAL_SALARY,
    STORE_ID,
    MANAGER_ID,
    CITY,
    STATE,
    COUNTRY,
    CREATED_AT,
    UPDATED_AT,
    current_timestamp()  as _loaded_at
from {{ source('hr_raw', 'RAW_EMPLOYEES') }}
