#!/bin/bash
# Download FIRMS annual US files (public). Usage: get_firms.sh OUTDIR
cd "$1"
get() { [ -s "$2" ] || curl -sS -f -o "$2" "https://firms.modaps.eosdis.nasa.gov/data/country/$1/$2" || echo "MISSING $1/$2"; }
for y in $(seq 2014 2025); do get viirs-snpp/$y viirs-snpp_${y}_United_States.csv; done
for y in $(seq 2018 2025); do get viirs-jpss1/$y viirs-jpss1_${y}_United_States.csv; done
for y in 2024 2025; do get viirs-jpss2/$y viirs-jpss2_${y}_United_States.csv; done
for y in $(seq 2003 2019); do get modis/$y modis_${y}_United_States.csv; done
echo DONE; ls | wc -l; du -sh .
