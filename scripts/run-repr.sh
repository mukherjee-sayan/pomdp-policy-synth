#!/usr/bin/env bash

#THE INPUTS DIRECTORY CONTAINING THE GENERATED FILES
PARENT_DIR="./inputs"
# Pick timeout command depending on OS
TIMEOUT_CMD="timeout"
[[ "$(uname)" == "Darwin" ]] && TIMEOUT_CMD="gtimeout"

ToRun=("grid_5_2_1_1" "grid_5_2_1_2" "grid_5_2_1_3" "grid_5_2_1_4" "grid_5_2_1_5" "grid_10_10_1_1" "grid_10_10_1_2" "grid_10_10_1_3" "grid_10_10_1_4" "grid_10_10_1_5")

find "$PARENT_DIR" -type f -name "*.drn" | while IFS= read -r drn_file; do
  # Full path without extension
    base="${drn_file%.drn}"
  
  # The corresponding .drn file
    drn_file="$base"
  
  #$TIMEOUT_CMD 60 
    dir="$(dirname "$drn_file")"
    folder_name="$(basename "$dir")"
    for prefix in "${ToRun[@]}"; do
      if [[ $folder_name == "$prefix" ]]; then
        ./scripts/runcplusStorm.sh "$base" "$drn_file" "$drn_file" "$dir" "$folder_name"
        ./scripts/runcplusDespot.sh "$base" "$drn_file" "$drn_file" "$dir" "$folder_name"

        # Running Paynt
        output_file="./output/outputpaynt/$folder_name.txt"

        echo "Running paynt on directory: $dir → $output_file"

        # Run Python command with 60s timeout
        $TIMEOUT_CMD 60 python3 -m paynt "$dir" --fsc-synthesis 2>&1 | grep -v "Expected VI operator" > "$output_file"
        fi
    done

done

#Running Storm.
# Find all .props files
find "$PARENT_DIR" -type f -name "*.props" | while IFS= read -r props_file; do
    # Skip sketch.props
    [[ "$(basename "$props_file")" == "sketch.props" ]] && continue

    # Get the directory containing the .props file
    dir="$(dirname "$props_file")"

    # Use the folder name as the base filename
    folder_name="$(basename "$dir")"
    output_log="./output/outputstorm/$folder_name.log"
    
    # Paths to .prism and .props files (assuming they have the same name as the folder)
    prism_file="$dir/${folder_name}.prism"
    prop_file="$dir/${folder_name}.props"

    for prefix in "${ToRun[@]}"; do
      if [[ $folder_name == "$prefix" ]]; then
        echo "Running storm-pomdp for folder: $folder_name"

        $TIMEOUT_CMD 600 ./storm/build/bin/storm-pomdp \
            --prism "$prism_file" \
            --prop "$prop_file" \
            --belief-exploration unfold \
            > "$output_log" 2>&1
        fi
    done
done

#Generate paynt and storm output csv from logs
rm ./output/outputstorm.csv
rm ./output/outputpaynt.csv

rm ./output/outputpaynt/.DS_Store 
rm ./output/outputstorm/.DS_Store 

# Create paynt output csv from logs
python3 ./output/fetch-paynt-stats.py

# Create storm output csv from logs
python3 ./output/fetch-storm-stats.py


# Generate Table 1

rm ./output/Table1.csv


row () {
    model="$1"
    alpha="$2"

    echo "$model,$alpha" >> ./output/skel1.csv
}


# data
row "grid_5" 0.2
row "grid_5" 0.5

row "grid_10" 0.2
row "grid_10" 0.5


###############
#Combining Output Files

file0="./output/skel1.csv"
file1="./output/outputcplusDespot.csv"
file3="./output/outputpaynt.csv"
file4="./output/outputstorm.csv"
output="./output/Table1.csv"

echo ",,Cplus(D-S),,,,Paynt,,,Storm,," >> "$output"
echo "Model,alpha,Suc,Hyp,Iter,Time,Succ,Iter,Time,Bel,Val,Time" >> "$output"

awk -F',' '
# Increment file_count every time we start a new file
FNR == 1 { file_count++ }

# 1. Process file1.csv (Rules)
file_count == 1 {
    c++;
    p_list[c] = $1;
    m_list1[c] = $2;
    m_list[c] = (1-$2);
    keys[c] = $1 SUBSEP $2;
    next;
}

# 2. Process file2.csv (Data Set 1)
file_count == 2 {
    for (i = 1; i <= c; i++) {
        if (index($1, p_list[i]) == 1 && $3 == m_list[i]) {
            k = keys[i];
            sum4_f2[k] += $4; sum6_f2[k] += $6; sum7_f2[k] += $7;
            count_f2[k]++;
        }
    }
}

# 3. Process file3.csv (Data Set 2)
file_count == 3 {
    for (i = 1; i <= c; i++) {
        
        if (index($1, p_list[i]) == 1 && $2 == m_list1[i] && $3 !~ /None/) {
            k = keys[i];
            sum4_f3[k] += $3; sum6_f3[k] += $4;
            count_f3[k]++;
        }
        if (index($1, p_list[i]) == 1 && $5 == m_list1[i] && $6 !~ /None/) {
            k = keys[i];
            sum4_f3[k] += $6; sum6_f3[k] += $7;
            count_f3[k]++;
        }
    }
}

# 4. Process file4.csv (Data Set 3)
file_count == 4 {
    for (i = 1; i <= c; i++) {
        if (index($1, p_list[i]) == 1) {
            k = keys[i];
            sum8_f4[k] += $8; sum6_f4[k] += $6; sum7_f4[k] += (1-$7);
            count_f4[k]++;
        }
    }
}

# 5. Final Output
END {
    for (i = 1; i <= c; i++) {
        k = keys[i];
        
        # Helper logic to calculate averages for all three files
        # File 2
        if (count_f2[k] > 0) {
            a4_f2 = sum4_f2[k]/count_f2[k]; a6_f2 = sum6_f2[k]/count_f2[k]; a7_f2 = sum7_f2[k]/count_f2[k];
        } else { a4_f2 = a6_f2 = a7_f2 = 0; }

        # File 3
        if (count_f3[k] > 0) {
            a4_f3 = sum4_f3[k]/count_f3[k]; a6_f3 = sum6_f3[k]/count_f3[k]; 
        } else { a4_f3 = a6_f3 = 0; }

        # File 4
        if (count_f4[k] > 0) {
            a8_f4 = sum8_f4[k]/count_f4[k]; a6_f4 = sum6_f4[k]/count_f4[k]; a7_f4 = sum7_f4[k]/count_f4[k];
        } else { a8_f4 = a6_f4 = a7_f4 = 0; }

        # Print combined results
        print p_list[i] FS m_list1[i] FS count_f2[k] FS a6_f2 FS a7_f2 FS a4_f2 FS count_f3[k] FS a4_f3 FS a6_f3 FS a6_f4 FS a7_f4 FS a8_f4;
    }
}
' "$file0" "$file1" "$file3" "$file4">> "$output"

echo "Merged CSV written to $output"

#awk -F',' '{print "["$1"]|["$6"]|["$7"]|["$8"]"}' "$file3" | head
rm ./output/skel1.csv

# Generate Table 2

ToRun1=("hallway" "hallway-2" "hallway-simple-50" "cards-removed-2-bounded" "cards-removed-3-bounded" "cards-removed-4-bounded" "cards-removed-5-bounded" "cards-added-2-bounded" "cards-added-3-bounded" "cards-added-4-bounded" "cards-added-5-bounded" "cheese-maze" "cheese-maze-det" "refuel" "rocks")

find "$PARENT_DIR" -type f -name "*.drn" | while IFS= read -r drn_file; do
  # Full path without extension
    base="${drn_file%.drn}"
  
  # The corresponding .drn file
    drn_file="$base"
  
  #$TIMEOUT_CMD 60 
    dir="$(dirname "$drn_file")"
    folder_name="$(basename "$dir")"

    for prefix in "${ToRun1[@]}"; do
      if [[ $folder_name == "$prefix" ]]; then
        #Running CPLUS
        ./scripts/runcplusStorm.sh "$base" "$drn_file" "$drn_file" "$dir" "$folder_name"
        ./scripts/runcplusDespot.sh "$base" "$drn_file" "$drn_file" "$dir" "$folder_name"
      
        #Running Paynt
        output_file="./output/outputpaynt/$folder_name.txt"
        echo "Running paynt on directory: $dir → $output_file"

        # Run Python command with 60s timeout
        $TIMEOUT_CMD 60 python3 -m paynt "$dir" --fsc-synthesis 2>&1 | grep -v "Expected VI operator" > "$output_file"
        break
      fi
    done
done

#Running Storm.
# Find all .props files
find "$PARENT_DIR" -type f -name "*.props" | while IFS= read -r props_file; do
    # Skip sketch.props
    [[ "$(basename "$props_file")" == "sketch.props" ]] && continue

    # Get the directory containing the .props file
    dir="$(dirname "$props_file")"

    # Use the folder name as the base filename
    folder_name="$(basename "$dir")"
    output_log="./output/outputstorm/$folder_name.log"
    
    # Paths to .prism and .props files (assuming they have the same name as the folder)
    prism_file="$dir/${folder_name}.prism"
    prop_file="$dir/${folder_name}.props"
    for prefix in "${ToRun1[@]}"; do
      if [[ $folder_name == "$prefix" ]]; then
          echo "Running storm-pomdp for folder: $folder_name"
          $TIMEOUT_CMD 600 ./storm/build/bin/storm-pomdp \
          --prism "$prism_file" \
          --prop "$prop_file" \
          --belief-exploration unfold \
          > "$output_log" 2>&1
          break
      fi
    done
done

#Generate paynt and storm output csv from logs

rm ./output/outputstorm.csv
rm ./output/outputpaynt.csv

rm ./output/outputpaynt/.DS_Store 
rm ./output/outputstorm/.DS_Store 

# Create paynt output csv from logs
python3 ./output/fetch-paynt-stats.py

# Create storm output csv from logs
python3 ./output/fetch-storm-stats.py

rm ./output/Table2Smoke.csv

row () {
    model="$1"
    s="$2"
    o="$3"
    alpha="$4"

    echo "$model,$s,$o,$alpha" >> ./output/skel.csv
}


# data
row "hallway" 16 3 0.99
row "hallway-2" 24 3 0.99
row "hallway-simple-50" 154 4 0.99


row "cards-removed-2-bounded" 9 6 0.5
row "cards-removed-3-bounded" 76 10 0.5
row "cards-removed-4-bounded" 165 12 0.5
row "cards-removed-5-bounded" 306 14 0.5


row "cards-added-2-bounded" 35 8 0.5
row "cards-added-3-bounded" 94 10 0.5
row "cards-added-4-bounded" 197 12 0.5
row "cards-added-5-bounded" 356 14 0.5

row "maze" 15 8 0.5
row "maze" 15 8 0.8


row "maze-det" 15 8 0.5
row "maze-det" 15 8 0.8


row "refuel" 270 36 0.5
row "refuel" 270 36 0.8


row "rocks" 332 66 0.5
row "rocks" 332 66 0.8


###############
#Combining Output Files

file0="./output/skel.csv"
file1="./output/outputcplusDespot.csv"
file2="./output/outputcplusStorm.csv"
file3="./output/outputstorm.csv"
file4="./output/outputpaynt.csv"
output="./output/Table2Smoke.csv"

echo ",,,,Cplus(D-S),,,Cplus(S-S),,,Paynt,,Storm,," >> "$output"
echo "Model,|S|,|O|,alpha,Hyp,Iter,Time,Hyp,Iter,Time,Hyp,Time,Bel,Val,Time" >> "$output"

awk -F',' '
function num(x) {
    return x + 0
}
# -------- file1 --------
FILENAME==ARGV[1] {
    key = $1 FS (1 - $3)
    f1[key] = $6 FS $7 FS $4
    next
}

# -------- file2 --------
FILENAME==ARGV[2] {
    key = $1 FS (1 - $3)
    f2[key] = $6 FS $7 FS $4
    next
}

# -------- file3 --------
FILENAME==ARGV[3] {
    key = $1
    f3[key] = $6 FS $7 FS $8
    next
}
# -------- file4 --------
FILENAME==ARGV[4] {
    key3 = $1 FS num($2)
    key4= $1 FS num($5)
    key5= $1 FS num($8)
    f4[key3] = $3 FS $4
    f4[key4] = $6 FS $7
    f4[key5] = $9 FS $10
    next
}

# -------- file0 (base file) --------
FILENAME==ARGV[5] {
    key = $1 FS $4
    key2= $1
    v1 = (key in f1) ? f1[key] : ",,"
    v2 = (key in f2) ? f2[key] : ",,"
    v4 = (key in f4) ? f4[key] : ","
    v3 = (key2 in f3) ? f3[key2] : ",,,"

    print $0 FS v1 FS v2 FS v4 FS v3
}
' "$file1" "$file2" "$file3" "$file4" "$file0" >> "$output"

echo "Merged CSV written to $output"

#awk -F',' '{print "["$1"]|["$6"]|["$7"]|["$8"]"}' "$file3" | head
rm ./output/skel.csv
