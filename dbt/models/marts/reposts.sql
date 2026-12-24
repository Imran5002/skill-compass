-- How often one job is advertised, by year
select year(month) as year, count(*) as jobs, sum(copies) as ads, count(*) filter (copies >= 10) as jobs_with_10_copies, max(copies) as most_copies
from {{ ref('stg_jobs') }} where role is not null group by 1
