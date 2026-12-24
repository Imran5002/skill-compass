-- The jobs behind the skill picker: tech jobs of the last 12 months that name at least two skills
select j.ad_id, j.month, j.role, j.language, j.level, list_sort(list(s.skill)) as skills
from {{ ref('stg_jobs') }} j join {{ ref('stg_job_skills') }} s using (ad_id)
where j.month > (select max(month) from {{ ref('stg_jobs') }}) - interval 12 month and s.category <> 'practice'
group by all having count(*) >= 2
