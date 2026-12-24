-- The same, for ads that are open right now. Copies of one text count once.
with one as (
    select * from {{ source('lake', 'live') }} where role is not null and has_text
    qualify row_number() over (partition by employer_key, text_key order by published desc, ad_id) = 1
)
select o.ad_id, o.role, o.language, o.level, list_sort(list(k.skill)) as skills
from one o, unnest(o.skills) as s(skill) join {{ source('lake', 'skills') }} k using (skill)
where k.category <> 'practice'
group by all having count(*) >= 2
