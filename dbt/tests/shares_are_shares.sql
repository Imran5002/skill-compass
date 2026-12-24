select * from {{ ref('skill_quarter') }} where share not between 0 and 1 or with_skill > jobs
