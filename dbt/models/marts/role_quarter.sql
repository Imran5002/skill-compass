select date_trunc('quarter', month)::date as quarter, role, count(*) as jobs, count(*) filter (language = 'en') as in_english,
    count(*) filter (level = 'junior') as junior, count(*) filter (level = 'senior') as senior
from {{ ref('stg_jobs') }} where role is not null group by all
