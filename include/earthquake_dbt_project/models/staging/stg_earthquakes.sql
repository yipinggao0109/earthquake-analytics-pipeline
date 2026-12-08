with cleaned as (
    select
        event_id,
        convert_timezone('UTC', event_time)::timestamp_ntz as event_time_utc,
        convert_timezone('UTC', updated_at)::timestamp_ntz as updated_at_utc,
        latitude,
        longitude,
        depth_km,
        magnitude,
        lower(magnitude_type) as magnitude_type,
        trim(place) as place,
        coalesce(tsunami, false) as has_tsunami_flag,
        significance,
        coalesce(felt_reports, 0) as felt_reports,
        lower(alert_level) as alert_level,
        lower(review_status) as review_status,
        detail_url,
        source_network,
        loaded_at
    from {{ source('raw', 'usgs_earthquakes') }}
    where event_id is not null
      and event_time is not null
      and magnitude is not null
)

select
    *,
    event_time_utc::date as event_date,
    hour(event_time_utc) as event_hour_utc
from cleaned
