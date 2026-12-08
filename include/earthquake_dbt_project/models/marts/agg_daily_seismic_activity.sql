select
    event_date,
    count(*) as earthquake_count,
    round(avg(magnitude), 2) as average_magnitude,
    max(magnitude) as largest_magnitude,
    round(avg(depth_km), 2) as average_depth_km,
    sum(iff(has_tsunami_flag, 1, 0)) as tsunami_flag_count,
    sum(iff(magnitude >= 6, 1, 0)) as magnitude_6_plus_count
from {{ ref('fct_earthquakes') }}
group by event_date
