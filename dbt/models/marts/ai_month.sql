-- Talk about AI against work with AI. Every trade, and tech on its own.
--   mentions   AI is named anywhere in the ad
--   small_print  ... but only about recruiting, such as "do not let AI write your letter"
--   asks_skill the ad names an AI skill, such as machine learning, PyTorch or RAG (looked for in tech ads only)
--   ai_jobs    the headline itself is about AI
with jobs as (
    select j.month, j.role, j.ai_talk, j.role is not null and (j.role = 'ML / AI Engineer' or j.ai_in_headline) as ai_job,
        exists (select 1 from {{ ref('stg_job_skills') }} s where s.ad_id = j.ad_id and s.category = 'ai') as asks_skill
    from {{ ref('stg_jobs') }} j
),
scoped as (
    select 'All jobs' as scope, * from jobs
    union all
    select case when role is null then 'Other jobs' else 'Tech jobs' end, * from jobs
)
select scope, month, count(*) as jobs, count(*) filter (ai_talk is not null) as mentions, count(*) filter (ai_talk = 'hiring') as small_print,
    count(*) filter (asks_skill) as asks_skill, count(*) filter (ai_job) as ai_jobs
from scoped group by 1, 2
