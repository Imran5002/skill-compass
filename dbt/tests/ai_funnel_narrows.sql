select * from {{ ref('ai_month') }} where mentions > jobs or small_print > mentions or asks_skill > jobs or ai_jobs > jobs
