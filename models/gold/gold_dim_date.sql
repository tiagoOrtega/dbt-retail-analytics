{{
    config(
        materialized = 'table',
        tags = ['gold', 'dimension', 'date']
    )
}}

with date_spine as (
    {{ dbt_utils.date_spine(
        datepart   = "day",
        start_date = "cast('2018-01-01' as date)",
        end_date   = "cast('2030-12-31' as date)"
    ) }}
),

enriched as (
    select
        to_char(date_day, 'YYYYMMDD')::integer  as date_key,
        date_day                                as calendar_date,
        year(date_day)                          as year_number,
        quarter(date_day)                       as quarter_number,
        'Q' || quarter(date_day)                as quarter_name,
        month(date_day)                         as month_number,
        monthname(date_day)                     as month_name,
        to_char(date_day, 'YYYY-MM')            as year_month,
        weekofyear(date_day)                    as week_of_year,
        dayofweek(date_day)                     as day_of_week,
        dayname(date_day)                       as day_name,
        dayofmonth(date_day)                    as day_of_month,
        dayofyear(date_day)                     as day_of_year,
        (dayofweek(date_day) in (0, 6))         as is_weekend,
        last_day(date_day)                      as last_day_of_month,
        (date_day = last_day(date_day))         as is_last_day_of_month,
        (date_day = date_trunc('year', date_day)) as is_first_day_of_year

    from date_spine
)

select * from enriched
