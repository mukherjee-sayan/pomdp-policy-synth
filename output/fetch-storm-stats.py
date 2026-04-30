import os


# get states, transitions, choices, observations, number of states in the belief MDP approximation, result, and time taken
def fetch_stats(filename):
    with open(filename, 'r') as file:
        lines = file.readlines()

    stats = {}
    for line in lines:
        if "States:" in line:
            stats['states'] = int(line.split(":")[1].strip())
        elif "Transitions:" in line:
            stats['transitions'] = int(line.split(":")[1].strip())
        elif "Choices:" in line:
            stats['choices'] = int(line.split(":")[1].strip())
        elif "Observations:" in line:
            stats['observations'] = int(line.split(":")[1].strip())
        elif "Number of states in the belief MDP for the under-approximation" in line:
            stats['belief_mdp_states'] = int(line.split(":")[1].strip())
        elif "Result:" in line:
            result = line.split(":")[1].strip()
            if "≤" in result or "≥" in result:
                result = result.replace("≤", "").replace("≥", "").strip()
            stats['result'] = result
        elif "Time for POMDP analysis:" in line:
            time_taken = line.split(":")[1].strip()
            if "s." in time_taken:
                time_taken = float(time_taken.replace("s.", "").strip())
            stats['time_taken'] = time_taken

    print(stats)
    return stats

if __name__ == "__main__":
    csvoutput = "./output/outputstorm.csv"
    output_dir = "./output/outputstorm/"
    stats_list = []
    for filename in os.listdir(output_dir):
        if filename.startswith('.'):
            continue
        path_plus_filename = os.path.join(output_dir, filename)
        stats = fetch_stats(path_plus_filename)
        stats['filename'] = str(filename.strip("()")[:-4])
        stats_list.append(stats)

    with open(csvoutput, 'w') as csvfile:
        csvfile.write('FName, States, Transitions, Choices, Observations, BeliefMDPStates, Result, TimeTaken\n')
        for stat in stats_list:
            try:
                csvfile.write(f"{stat['filename']}, {stat['states']}, {stat['transitions']}, {stat['choices']}, {stat['observations']}, {stat['belief_mdp_states']}, {stat['result']}, {stat['time_taken']}\n")
            except KeyError as e:
                csvfile.write(f"{stat['filename']}, MissingData\n")
                print(f"Missing key {e} in stats for file {stat['filename']}")