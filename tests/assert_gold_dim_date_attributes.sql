/*
  Singular test: assert_gold_dim_date_attributes
  Returns rows where known dates have wrong attributes — test passes when result is empty.

  Verified dates:
    2023-01-01  Sunday,  Q1, Jan, week 1,  first day of year
    2023-07-04  Tuesday, Q3, Jul, week 27, NOT first day of year
    2023-12-31  Sunday,  Q4, Dec, last day of year (not tested here as last_day logic differs)
*/

-- 2023-01-01 should be a Sunday in Q1
select '2023-01-01 attributes wrong' as test_case
from {{ ref('gold_dim_date') }}
where calendar_date = '2023-01-01'
  and not (
      date_key            = 20230101
      and year_number     = 2023
      and quarter_number  = 1
      and month_number    = 1
      and month_name      = 'Jan'
      and year_month      = '2023-01'
      and day_name        = 'Sun'
      and is_weekend      = true
      and day_of_month    = 1
      and is_first_day_of_year = true
  )

union all

-- 2023-07-04 should be a Tuesday in Q3
select '2023-07-04 attributes wrong' as test_case
from {{ ref('gold_dim_date') }}
where calendar_date = '2023-07-04'
  and not (
      date_key            = 20230704
      and year_number     = 2023
      and quarter_number  = 3
      and month_number    = 7
      and month_name      = 'Jul'
      and year_month      = '2023-07'
      and day_name        = 'Tue'
      and is_weekend      = false
      and day_of_month    = 4
      and is_first_day_of_year = false
  )

union all

-- 2023-04-30 should be last day of April
select '2023-04-30 last-day-of-month wrong' as test_case
from {{ ref('gold_dim_date') }}
where calendar_date = '2023-04-30'
  and not (
      is_last_day_of_month = true
      and month_number     = 4
      and day_of_month     = 30
  )
