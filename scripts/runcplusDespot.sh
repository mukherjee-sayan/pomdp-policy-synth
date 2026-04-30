#!/usr/bin/env bash

base="$1"
drn_file="$2"
props_file="$3"
dir="$4"
folder_name="$5"

# Pick timeout command depending on OS
TIMEOUT_CMD="timeout"
[[ "$(uname)" == "Darwin" ]] && TIMEOUT_CMD="gtimeout"

#=====================================================================================#
#RUNNING CPLUS FOR EACH DIRECTORY CONTAINING A .drn FILE   ✔
#=====================================================================================#

case "$folder_name" in
    grid*)
      thresholds=(0.5 0.8)
      path_len=500
      ;;
    hallway*)
      thresholds=(0.01)
      path_len=500
      ;;
    *-bounded)
      thresholds=(0.5)
      path_len=100
      ;;
    *-unbounded)
      thresholds=(0.5 0.8)
      path_len=300
      ;;
    *)
      #echo "Skipping (no rule): $folder_name"
      thresholds=(0.5 0.2)
      path_len=100
      #continue
      ;;
  esac

  for t in "${thresholds[@]}"; do
    #printf "%s,%s\n" "$(basename "$drn_file")" "$t" >> ./output/outputcplus.csv

    output_file="./output/outputCPDespot/log/${folder_name}_${t}.txt"

    $TIMEOUT_CMD 600 python3 learn.py \
      --inp "$drn_file" \
      --t "$t" \
      --path-max-length "$path_len" \
      > "$output_file" 2>&1
    # ---- move tmp contents ----
    target_dir="./output/outputCPDespot/fsc/${folder_name}_${t}"
    mkdir -p "$target_dir"

    if [ -d "./tmp" ] && [ "$(ls -A ./tmp 2>/dev/null)" ]; then
      mv ./tmp/* "$target_dir"/
    fi
  done

exit 1
#=====================================================================================#