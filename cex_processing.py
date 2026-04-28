from aalpy.automata import MealyMachine

from despot_utils import create_sequence, output_query_despot, fetch_from_storm_strat
from pObsTable import pObservationTable

def find_cex(observation_table: pObservationTable, 
             mm: MealyMachine,
             obs_seq: tuple,
             bad_obs: list,
             d_storm_strat: dict,
             despot_queries: dict,
             init_action) -> tuple:
    
    ''' given a sequence of observations, find the smallest prefix for which

        the next action suggested by mm and despot are different
        
        input:
            observation_table
            mm: a mealy machine generated from the observation table
            obs_seq: a sequence of observations
        
        returns:
            a tuple of observations
    '''

    ind = observation_table.find_index_of_absence(obs_seq)
    if ind == -1: # the entire sequence is present in the table
        return None
    
    minimal_absent_prefix = obs_seq[:(ind+1)]
    act_obs_seq = create_sequence(d_storm_strat, despot_queries,
                                  minimal_absent_prefix,
                                  init_action)


    for j in range(ind, len(obs_seq)):
        if obs_seq[j] in bad_obs:
            break
        obs = obs_seq[:(j+1)]
        
        action_despot = None
        if d_storm_strat is not None:
            action_despot = fetch_from_storm_strat(d_storm_strat, obs)
        if action_despot is None:
            action_despot = output_query_despot(act_obs_seq)[0]

        action_mm     = mm.compute_output_seq(mm.initial_state, obs)[-1]
        
        despot_queries[str(obs)] = tuple(act_obs_seq[i][0] for i in range(len(act_obs_seq))) + (action_despot, )

        if action_despot != action_mm:
            return obs
        if j + 1 < len(obs_seq):
            act_obs_seq.append((action_despot, obs_seq[j+1]))
    
    return None
