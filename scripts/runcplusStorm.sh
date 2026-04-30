#!/usr/bin/env bash
TIMEOUT_CMD="timeout"

base="$1"
drn_file="$2"
props_file="$3"
dir="$4"
folder_name="$5"

#=====================================================================================#
#RUNNING CPLUS FOR EACH DIRECTORY CONTAINING A .drn FILE   ✔
#=====================================================================================#


if [[ $folder_name != grid* ]]; then
    echo "Running learn.py on: $drn_file"
fi

case "$folder_name" in
    grid*)
      thresholds=()
      path_len=0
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
      #continue
      thresholds=(0.5 0.2)
      path_len=100
      ;;
esac

  for t in "${thresholds[@]}"; do
    #printf "%s,%s, STORM\n" "$(basename "$drn_file")" "$t" >> ./output/outputcplus.csv

    output_file="./output/outputCPStorm/log/${folder_name}_${t}_storm.txt"

    $TIMEOUT_CMD 600 python3 learn.py \
      --inp "$drn_file" \
      --t "$t" \
      --storm-strat "y" \
      --path-max-length "$path_len" \
      > "$output_file" 2>&1
    # ---- move tmp contents ----
    target_dir="./output/outputCPStorm/fsc/storm_${folder_name}_${t}"
    mkdir -p "$target_dir"

    if [ -d "./tmp" ] && [ "$(ls -A ./tmp 2>/dev/null)" ]; then
      mv ./tmp/* "$target_dir"/
    fi
  done

exit 1
#=====================================================================================#