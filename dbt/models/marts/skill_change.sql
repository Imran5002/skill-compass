-- The last 12 months against the 12 months before, and against 2019
with last as (select max(quarter) as q from {{ ref('skill_quarter') }}),
yearly as (
    select role, skill, category,
        sum(with_skill) filter (quarter > q - interval 12 month) as now_n, sum(jobs) filter (quarter > q - interval 12 month) as now_jobs,
        sum(with_skill) filter (quarter <= q - interval 12 month and quarter > q - interval 24 month) as before_n,
        sum(jobs) filter (quarter <= q - interval 12 month and quarter > q - interval 24 month) as before_jobs,
        sum(with_skill) filter (year(quarter) = 2019) as first_n, sum(jobs) filter (year(quarter) = 2019) as first_jobs
    from {{ ref('skill_quarter') }}, last
    group by all
)
select *, now_n / now_jobs as share_now, before_n / nullif(before_jobs, 0) as share_before, first_n / nullif(first_jobs, 0) as share_2019,
    -- 95% interval of the change since the year before (two proportions)
    1.96 * sqrt(now_n / now_jobs * (1 - now_n / now_jobs) / now_jobs
              + before_n / before_jobs * (1 - before_n / before_jobs) / before_jobs) as change_margin
from yearly
where now_jobs >= {{ var('min_group') }}
