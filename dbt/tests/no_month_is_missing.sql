-- A gap would mean that a file was cut short. Runs only on the full history.
with m as (select month, count(*) as jobs from {{ ref('stg_jobs') }} group by month)
select a.month from m a left join m b on b.month = a.month + interval 1 month
where b.month is null and a.month < (select max(month) from m) and (select count(*) from m) > 24
