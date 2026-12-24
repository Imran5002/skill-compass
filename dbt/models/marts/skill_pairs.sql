-- Which skills are asked for together, last 12 months. Lift 3 means: three times as often as chance.
with recent as (
    select ad_id, skill, category from {{ ref('stg_job_skills') }}
    where month > (select max(month) from {{ ref('stg_jobs') }}) - interval 12 month and category <> 'practice'
),
n as (select count(distinct ad_id) as jobs from recent),
single as (select skill, count(*) as c from recent group by skill)
select a.skill as skill_a, b.skill as skill_b, count(*) as together, count(*) * any_value(n.jobs) / (any_value(x.c) * any_value(y.c)) as lift
from recent a
join recent b on a.ad_id = b.ad_id and a.skill < b.skill
join single x on x.skill = a.skill
join single y on y.skill = b.skill
cross join n
group by 1, 2
having count(*) >= {{ var('min_group') }}
