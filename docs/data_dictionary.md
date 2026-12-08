# Data dictionary

## Raw table: `EARTHQUAKE_DB.RAW.USGS_EARTHQUAKES`

| Column | Description |
| --- | --- |
| `EVENT_ID` | Unique event identifier assigned by USGS |
| `EVENT_TIME` | Reported event time with time zone |
| `UPDATED_AT` | Most recent USGS update time |
| `LONGITUDE`, `LATITUDE` | Event coordinates |
| `DEPTH_KM` | Reported depth in kilometers |
| `MAGNITUDE` | Preferred event magnitude |
| `MAGNITUDE_TYPE` | Magnitude calculation method |
| `PLACE` | USGS location description |
| `TSUNAMI` | Whether the source record includes a tsunami flag |
| `SIGNIFICANCE` | USGS significance score |
| `FELT_REPORTS` | Number of submitted felt reports when available |
| `ALERT_LEVEL` | USGS alert value when available |
| `REVIEW_STATUS` | Automatic or reviewed status |
| `DETAIL_URL` | Link to the USGS event page |
| `SOURCE_NETWORK` | Reporting seismic network |
| `LOADED_AT` | Pipeline load timestamp |

## Analytics categories

`MAGNITUDE_CATEGORY` groups events into Light, Moderate, Strong, Major, and Great ranges. `DEPTH_CATEGORY` groups depth into Shallow, Intermediate, and Deep ranges. These labels support dashboard exploration and are not predictions of damage or risk.
