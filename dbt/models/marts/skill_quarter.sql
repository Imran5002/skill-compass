-- Share of tech jobs that name each skill, by quarter and role. Shares, because the number of ads swings a lot.
with jobs as (
    select date_trunc('quarter', month)::date as quarter, role, ad_id from {{ ref('stg_jobs') }} where role is not null
),
totals as (
    select quarter, coalesce(role, 'All tech') as role, count(*) as jobs from jobs group by grouping sets ((quarter, role), (quarter))
),
named as (
    select date_trunc('quarter', month)::date as quarter, coalesce(role, 'All tech') as role, skill, count(*) as with_skill
    from {{ ref('stg_job_skills') }}
    group by grouping sets ((date_trunc('quarter', month)::date, role, skill), (date_trunc('quarter', month)::date, skill))
)
select t.quarter, t.role, k.skill, k.category, t.jobs, coalesce(n.with_skill, 0) as with_skill, coalesce(n.with_skill, 0) / t.jobs as share
from totals t
cross join {{ source('lake', 'skills') }} k
left join named n on n.quarter = t.quarter and n.role = t.role and n.skill = k.skill
