filename = './drn-simulator/despot/drn/src/drn'

# ---- set the paths to required files ----

DESPOT_DIR = './despot'
STORM_DIR = './storm-pomdp-mealy-machines'

assert filename != ''

# ---- Do not change anything below ----

filename_cpp = filename + '.cpp' # .cpp file on which DESPOT will be run
filename_h = filename + '.h'  # header file for the corresponding .cpp file
filename_myplanner = filename + '_myplanner.h'

# functions to compute available actions and observations from input
def fetch_observations(_tmp_folder_path : str) -> list:
    with open(f'{_tmp_folder_path}/temp.txt', 'r') as infile:
        # temp.txt contains the name of the drn file
        filename = infile.readline().strip() + '.drn'
    
    l_observations = set() # list to store all actions

    with open(filename, 'r') as infile:
        for l in infile.readlines():
            if '{' not in l:
                continue
            l = l.strip()
            l_observations.add(l[l.find('{')+1 : l.find('}')])
    return list(map(int, list(l_observations)))

def fetch_actions(_tmp_folder_path : str) -> dict:
    with open(f'{_tmp_folder_path}/temp.txt', 'r') as infile:
        filename = infile.readline().strip() + '.drn'
    
    # l_actions = set() # first we fetch the available actions
    l_actions = []

    with open(filename, 'r') as infile:
        for l in infile.readlines():
            if 'action' not in l:
                continue
            l = l.strip()
            if '(' in l:
                # l_actions.add(l[l.find('(')+1 : l.find(')')])
                actionName = l[l.find('(')+1 : l.find(')')]
                # ll.append(l[l.find('(')+1 : l.find(')')])
                if actionName not in l_actions:
                    l_actions.append(actionName)
            else:
                # l must be of the form 
                # action action_name
                words_in_l = l.split(' ')
                assert len(words_in_l) == 2
                # l_actions.add(words_in_l[1])
                # ll.append(words_in_l[1])
                if words_in_l[1] not in l_actions:
                    l_actions.append(words_in_l[1])

    d_actions = {}
    for i, a in enumerate(l_actions):
        d_actions[i] = a
    # print(f'computed actions {d_actions}')
    return d_actions

def fetch_bad_obs(_tmp_folder_path : str) -> list:
    with open(f'{_tmp_folder_path}/temp.txt', 'r') as infile:
        filename = infile.readline().strip() + '.drn'
    
    bad_obs = set()

    with open(filename, 'r') as infile:
        for l in infile.readlines():
            if 'bad' not in l:
                continue
            # l represents a bad observation
            bad_obs.add(int(l[l.find('{')+1 : l.find('}')]))
    
    return list(bad_obs)

def prism_filename(_tmp_folder_path : str) -> str:
    with open(f'{_tmp_folder_path}/temp.txt', 'r') as infile:
        return infile.readline().strip() + '.prism'

def drn_filename(_tmp_folder_path : str) -> str:
    with open(f'{_tmp_folder_path}/temp.txt', 'r') as infile:
        return infile.readline().strip() + '.drn'

def pctl_filename(_tmp_folder_path : str) -> str:
    with open(f'{_tmp_folder_path}/temp.txt', 'r') as infile:
        return infile.readline().strip() + '.pctl'

def props_filename(_tmp_folder_path : str) -> str:
    with open(f'{_tmp_folder_path}/temp.txt', 'r') as infile:
        return infile.readline().strip() + '.props'