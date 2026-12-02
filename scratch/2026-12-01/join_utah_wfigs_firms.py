"""Starter script for joining Utah WFIGS wildfire incidents with NASA FIRMS VIIRS detections.

Inputs:
    - WFIGS incidents: data/wfigs_utah_2015_2024/wfigs_utah_2015_2024.json
      (under top-level key "records"; key columns: IrwinID, geometry_latitude,
       geometry_longitude, FireDiscoveryDateTime, FireOutDateTime, IncidentSize, FireCause)
    - FIRMS detections: data/DL_FIRE_SV-C2_858649/fire_archive_SV-C2_858649.json
      (JSON array; key columns: latitude, longitude, acq_date, acq_time,
       type [string '0' = vegetation fire], confidence ['l'/'n'/'h'], frp, daynight)

Run with:
    uv run python scratch/2026-12-01/join_utah_wfigs_firms.py
"""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
import json

output_path = "data/joined_wfigs_utah_2015_2024_with_firms.json"

# Input paths (relative to repo root)
WFIGS_PATH = Path("data/wfigs_utah_2015_2024/wfigs_utah_2015_2024.json")
FIRMS_PATH = Path("data/DL_FIRE_SV-C2_858649/fire_archive_SV-C2_858649.json")

# spatiotemporal matching buffers
RADIUS_KM = 2.0
BEFORE_HOURS = 48
AFTER_HOURS = 72
EARTH_RADIUS = 6371

def to_xyz(lat, lon):
    # scale earth radius to 1km 
    lat_rad = np.radians(lat)
    lon_rad = np.radians(lon)

    x = np.cos(lat_rad) * np.cos(lon_rad)
    y = np.cos(lat_rad) * np.sin(lon_rad)
    z = np.sin(lat_rad)

    return np.column_stack([x, y, z])

def get_spatial_bufffer_matches(spatial_set1, spatial_set2, buffer_radius=RADIUS_KM/EARTH_RADIUS):
    """
    for every spatial rectangular coord in spatial_set2, find every set of rectangular coords 
    in spatial_set1 that are within buffer_radius distance. Uses cKDTree for efficient searching
    """

    # constructingn KDTree for efficient searching of potential spatial matches
    kdtree = cKDTree(spatial_set1)

    # searching for all FIRM records that are within a RADIUS_KM distance from wfigs records
    neighbors = kdtree.query_ball_point(spatial_set2, r=buffer_radius)

    # array of lists (array[n] gives a list of record indices for that are neighbors for record n)
    return neighbors

def main() -> None:

    # Load WFIGS and FIRMS JSON files into dfs
    with WFIGS_PATH.open("r") as f:
        wfigs_json = json.load(f)

    wfigs_data = pd.DataFrame(wfigs_json["records"])
    firms_data = pd.read_json(FIRMS_PATH)
   
    # Filter FIRMS data vegetation fire records (type "0")
    firms_data = firms_data[firms_data["type"] == 0]

    # Keep non-low confidence records
    firms_data = firms_data[firms_data["confidence"] != "l"]

    
  
    # Make UTC time stamps for FIRMS
    firms_data["acq_time"] = firms_data["acq_time"].astype(str).str.zfill(4)
    firms_data["utc_timestamp"] = pd.to_datetime(
        firms_data["acq_date"] + " " + firms_data["acq_time"],
        format="%Y-%m-%d %H%M",
        utc=True
    )

    # Converting WFIGS discover time data to utc date time objects
    wfigs_data["discovery_utc_time"] = pd.to_datetime(wfigs_data["FireDiscoveryDateTime"], utc=True)
    
    # geting rectanglur coordinates for all records in FWIGS and FIRMS data
    firms_xyz = to_xyz(firms_data["latitude"], firms_data["longitude"])
    wfigs_xyz = to_xyz(wfigs_data["geometry_latitude"], wfigs_data["geometry_longitude"])
    
    # getting all FIRM spatial neighbors for each WFIG fire record    
    neighbors = get_spatial_bufffer_matches(firms_xyz, wfigs_xyz)
    
    # preallocating empty lists to save info on the first satellite detection for each wfigs fire
    n = len(wfigs_data)
    satellite_matched = [False] * n
    earliest_matched_sat_time = [pd.NaT] * n
    sat_detect_before_discovery = [np.nan] * n
    frp_first = [np.nan] * n
    npix_first = [0] * n
    daynight_first = [None] * n
    matched_detection_ids = [[] for _ in range(n)]
    
    # gathering all spatiotemporal matches and summarizing the information on the first detection given our time buffer
    for i, neighbor_fires in enumerate(neighbors):  

        # if neighbor_fires is empty list, no neighbors so skip
        if not neighbor_fires:
            continue

        candidate_matches = firms_data.iloc[neighbor_fires]

        discovery_time = wfigs_data["discovery_utc_time"].iloc[i]
        
        # creating mask for times that fall within a buffer range of the wfig fires discovery time
        time_window_mask = ((candidate_matches["utc_timestamp"] >= discovery_time - pd.Timedelta(hours=BEFORE_HOURS)) &
                            (candidate_matches["utc_timestamp"] <= discovery_time + pd.Timedelta(hours=AFTER_HOURS))
        )
        matches = candidate_matches[time_window_mask]

        if matches.empty:   
            continue

        # grabbing the first time of satellite detection given our buffer 
        first_time = matches["utc_timestamp"].min()
        first_pass_records = matches[matches["utc_timestamp"] == first_time]

        # summarizing info on the fire's first satellite detection of the fire (given our buffer)
        satellite_matched[i] = True
        earliest_matched_sat_time[i] = first_time
        sat_detect_before_discovery[i] = (discovery_time - first_time).total_seconds() / 3600.0
        frp_first[i] = first_pass_records["frp"].sum()
        npix_first[i] = len(first_pass_records)
        daynight_first[i] = first_pass_records["daynight"].iloc[0]
        matched_detection_ids[i] = matches.index.tolist()

    # adding the first satellite detection information to wfigs data
    wfigs_data["satellite_matched"] = satellite_matched
    wfigs_data["earliest_matched_sat_time"] = pd.to_datetime(earliest_matched_sat_time, utc=True)
    wfigs_data["sat_detect_before_discovery"] = sat_detect_before_discovery
    wfigs_data["frp_first"] = frp_first
    wfigs_data["npix_first"] = npix_first
    wfigs_data["daynight_first"] = daynight_first
    wfigs_data["matched_detection_ids"] = matched_detection_ids

    # saving joined data as json
    with open(output_path, "w") as file:
        json.dump(
            {"records": wfigs_data.to_dict(orient="records")},
            file,
            indent=2,
            default=str
        )
    # ------
    # PRINTS TO SEE OW MANY FIRES HAD MATCHING SATELLITE DATA 
    # ----
    # print("Total WFIGS fires:", len(wfigs_data))
    # print("Fires matched:", wfigs_data["satellite_matched"].sum())
    # print("Fires unmatched:", (~wfigs_data["satellite_matched"]).sum())
    # print("Match percentage:",
    #     wfigs_data["satellite_matched"].mean() * 100)

    # -------
    # PRINTS TO VERIFY A SINGLE FIRE AND ITS MATCHED INFO
    # --------------

    # matched_fire = wfigs_data[wfigs_data["satellite_matched"]].iloc[0]
    # print("Fire ID:", matched_fire["IrwinID"])
    # print("Discovery time:", matched_fire["FireDiscoveryDateTime"])
    # print("Earliest satellite detection:",
    #     matched_fire["earliest_matched_sat_time"])
    # print("Detection before discovery:",
    #     matched_fire["sat_detect_before_discovery"])
    # print("Matched FIRMS rows:",
    #     matched_fire["matched_detection_ids"])


if __name__ == "__main__":
    main()
