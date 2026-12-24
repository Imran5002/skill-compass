-- Every ad with a text must be counted as a job or as a copy of one
select * from (select (select count(*) from {{ ref('stg_ads') }} where has_text
    and date_trunc('month', published) in (select month from {{ ref('full_months') }})) as ads, (select sum(copies) from {{ ref('stg_jobs') }}) as counted)
where ads <> counted
