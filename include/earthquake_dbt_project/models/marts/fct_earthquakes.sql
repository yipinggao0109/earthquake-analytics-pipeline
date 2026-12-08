with earthquakes as (
    select * from {{ ref('stg_earthquakes') }}
)

select
    event_id,
    event_time_utc,
    event_date,
    event_hour_utc,
    latitude,
    longitude,
    depth_km,
    magnitude,
    magnitude_type,
    place,
    has_tsunami_flag,
    significance,
    felt_reports,
    alert_level,
    review_status,
    detail_url,
    source_network,
    case
        when magnitude < 5 then 'Light'
        when magnitude < 6 then 'Moderate'
        when magnitude < 7 then 'Strong'
        when magnitude < 8 then 'Major'
        else 'Great'
    end as magnitude_category,
    case
        when depth_km <= 70 then 'Shallow'
        when depth_km <= 300 then 'Intermediate'
        else 'Deep'
    end as depth_category,
    case
        when latitude >= 0 then 'Northern'
        else 'Southern'
    end as hemisphere,
    loaded_at
from earthquakes
