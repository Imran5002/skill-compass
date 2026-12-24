-- One row per ad number. The yearly files overlap a little, and the newer file has the final version.
select * exclude (filename)
from {{ source('lake', 'ads') }}
qualify row_number() over (partition by ad_id order by filename desc) = 1
