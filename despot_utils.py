import subprocess
import time

def output_query_despot(act_obs_seq: list = []) -> int:
    ''' 
        Given a sequence of action, observation pairs
        use DESPOT to find out which action should be
        played next

        inputs:
            act_obs_seq : a list of (action, observation) pairs
        
        outputs:
            the next action to be played according to DESPOT
    '''
    with open(f'./tmp/temp.txt', 'r') as infile:
        pomdp_filename = infile.readline().strip() + '.drn'
    assert pomdp_filename != ''
    input_for_despot = str(pomdp_filename) + '\n'

    list_of_actions = []
    list_of_obs = []
    if act_obs_seq == []:
        input_for_despot += ' \n '
    else:
        list_of_actions = map(str, [act_obs_seq[i][0] for i in range(len(act_obs_seq))])
        list_of_obs = map(str, [act_obs_seq[i][1] for i in range(len(act_obs_seq))])
        input_for_despot += ' '.join(list_of_actions) + '\n' + ' '.join(list_of_obs)
    
    if '?' in [act_obs_seq[i][0] for i in range(len(act_obs_seq))]:
        return -1, 0.0

    start_time = time.time() # start timer
    output = subprocess.run('./tmp/a.out', input = input_for_despot, capture_output=True, text=True)
    time_taken = round(time.time() - start_time, 4)
    
    try:
        return int(output.stdout.strip().split('\n')[-1].strip()), time_taken
    
    except ValueError:
        print(f'querying for the act_obs_seq: {act_obs_seq, list(list_of_actions), list(list_of_obs)}')
        print(output.stdout.strip().split('\n')[-1].strip())
        return -1, 0.0

def fetch_from_storm_strat(d_storm_strat: dict, obs_seq: list = []):
    ''' d_storm_strat stores the strategy computed by storm
        in the following format:
        d_storm_strat[state] = {obs1: [next action, next state], obs2: ...}
    '''
    q = '0' # initial state of the storm strategy fsc
    
    for o in obs_seq[:-1]:
        try:
            q = d_storm_strat[q][str(o)][1]
            if q not in d_storm_strat:
                return None
        except KeyError:
            return None

    try:
        action = d_storm_strat[q][str(obs_seq[-1])][0]
        if action == -1:
            return None
        return action
    except KeyError:
        return None

def create_sequence(d_storm_strat: dict, despot_cache: dict,
                    obs_seq: list, init_action: int) -> list:
    ''' given a sequence of observations, this function constructs
        a sequence of appropriate action observation pairs 

        parameters:
            despot_cache : cache of despot queries
            obs : list of actions (in order of occurrence)
        
        returns:
            a list of (action, observation) pairs
    '''
    
    act_obs_seq = [] # list to store the (action, obs) sequence
    
    for i in range(1, len(obs_seq)):
        obs = obs_seq[i]
        if i == 1:
            act_obs_seq.append((init_action, obs))
            continue
        
        if obs_seq[:i] in despot_cache:
            action = despot_cache[obs_seq[:i]][-1]
        else:
            if d_storm_strat is not None:
                action = fetch_from_storm_strat(d_storm_strat, obs_seq[:i])
            # if could not fetch from storm strategy, call DESPOT
            if action is None: 
                action = output_query_despot(act_obs_seq)[0]
        act_obs_seq.append((action, obs))
    
    return act_obs_seq
