-- The skill dictionary in its own order, so the dashboard can use short numbers instead of names
select skill, category from {{ source('lake', 'skills') }}
