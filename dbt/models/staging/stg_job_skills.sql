select j.ad_id, j.month, j.role, j.language, s.skill, k.category
from {{ ref('stg_jobs') }} j, unnest(j.skills) as s(skill)
join {{ source('lake', 'skills') }} k using (skill)
where j.role is not null
