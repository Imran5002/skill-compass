-- One row per job. Employers post one text again and again, or once for every town, to stay at the top of the list.
-- Copies (same employer, same text) count once until {{ var('repost_days') }} days pass without a new copy.
with numbered as (
    select *,
        case when published - lag(published) over w <= {{ var('repost_days') }} then 0 else 1 end as is_new
    from {{ ref('stg_ads') }}
    where has_text and date_trunc('month', published) in (select month from {{ ref('full_months') }})
    window w as (partition by employer_key, text_key order by published, ad_id)
),
grouped as (
    select *, sum(is_new) over (partition by employer_key, text_key order by published, ad_id rows unbounded preceding) as posting
    from numbered
)
select * exclude (is_new, posting), date_trunc('month', published)::date as month,
    ai_talk is not null as mentions_ai, count(*) over (partition by employer_key, text_key, posting) as copies
from grouped
qualify row_number() over (partition by employer_key, text_key, posting order by published, ad_id) = 1
