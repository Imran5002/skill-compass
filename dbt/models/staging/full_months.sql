-- The newest file also holds a few ads dated just after its quarter. Such a month has some hundred ads instead of
-- tens of thousands and would show up as a crash, so it waits until its own file is out.
with m as (select date_trunc('month', published)::date as month, count(*) as ads from {{ ref('stg_ads') }} group by 1)
select month, ads from m where ads > 0.1 * (select median(ads) from m)
