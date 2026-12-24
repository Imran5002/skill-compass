-- Which trades talk about AI, by year, and how much of that is the small print about recruiting
select year(month) as year, field, count(*) as jobs, count(*) filter (mentions_ai) as mentions, count(*) filter (ai_talk = 'hiring') as small_print,
    count(distinct employer_key) filter (mentions_ai) as employers
from {{ ref('stg_jobs') }} where field is not null group by 1, 2
