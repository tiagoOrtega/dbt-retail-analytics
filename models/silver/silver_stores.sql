{{
    config(
        materialized = 'table',
        tags = ['silver', 'stores']
    )
}}

with deduped as (
    select *,
        row_number() over (
            partition by store_id
            order by updated_at desc
        ) as rn
    from {{ ref('bronze_stores') }}
),

cleaned as (
    select
        store_id,
        store_code,
        store_name,
        store_type,
        city,
        state,
        country,
        postal_code,
        open_date,
        datediff('year', open_date, current_date()) as years_open,
        is_active,
        created_at,
        updated_at
    from deduped
    where rn = 1
)

select * from cleaned
