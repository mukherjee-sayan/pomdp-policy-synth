# ===========================================
# some parts of the L* implementation is copied AND MODIFIED
# from the implementation of AALPY (https://github.com/DES-Lab/AALpy)
# Below is the LICENSE of AALPY
# ---------- LICENSE OF AALPY ---------------
# MIT License
# 
# Copyright (c) 2025 TU Graz - SAL Dependable Embedded Systems Lab (DES Lab),
#                    Edi Muskardin <edi.muskardin@silicon-austria.com>
# 
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
# 
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
# 
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.
# ===========================================


from multiprocessing.pool import Pool
import time
import os
import shutil
import argparse
from sys import platform
import subprocess
import logging

from aalpy.base import SUL
from aalpy.utils.HelperFunctions import extend_set, print_observation_table, all_prefixes

import config
import graph_preprocessing
from pObsTable import pObservationTable
from cex_processing import find_cex
from utils import *
from stats import stats

despot_queries = {} # global cache
invalid_words = {} # global cache of invalid prefixes


from aalpy.automata import MealyMachine

rivest_schapire = True
no_cexes = 1
test=1

# Need to optimize this function heavily
def checkActionForAllPrefixes(rep_prefix: tuple,
        prefix: tuple,
        suffix: tuple,
        hypothesis: MealyMachine,
        d_storm_strat: dict,
        despot_queries: dict,
        act_obs_seq: list,
        action_despot_cex: int): 
    
    suffix_length = len(suffix)
    newWord = rep_prefix + suffix

    act_obs_seq_prefix = create_sequence(d_storm_strat, despot_queries,
                newWord,
                output_query_despot()[0])
    action_despot = None
    if d_storm_strat is not None:
        action_despot = fetch_from_storm_strat(d_storm_strat, newWord)
    if action_despot is None:
        action_despot = output_query_despot(act_obs_seq_prefix)[0]
        despot_queries[str(newWord)] = tuple(act_obs_seq_prefix[i][0] for i in range(len(act_obs_seq_prefix))) + (action_despot, )
    
    for i in range(0, len(suffix)):
        if i == suffix_length-1:
            if action_despot != action_despot_cex:
                return suffix[:i+1]
        else:
            if act_obs_seq_prefix[len(rep_prefix)+i][0] != act_obs_seq[len(prefix)+i][0]:
                return suffix[:i+1]
    return None

def get_state_after_prefix(hypothesis: MealyMachine,
        prefix: tuple):
    ''' Given a prefix, find the state reached in the hypothesis Mealy machine.
    '''
    curr_state = hypothesis.initial_state
    for symbol in prefix:
        if symbol in curr_state.transitions:
           curr_state = curr_state.transitions[symbol]
        else:
            return None
    
    return curr_state

def get_row_representative(prefix: tuple,
        observation_table: pObservationTable, 
        hypothesis: MealyMachine):
    ''' Given a prefix, find the representative string in S that leads to the same state
        as the prefix in the hypothesis Mealy machine.
    '''
    curr_state = get_state_after_prefix(hypothesis, prefix)
    if curr_state is None:
        print("Error! Prefix not found in hypothesis!")
        return None
    else:
        for s in observation_table.S:
            state_s = get_state_after_prefix(hypothesis, s)
            if state_s == curr_state:
                return s
    
    return

class POMDP(SUL):
    '''
        we define a dummy class, just so that
        we can pass an object of this kind as sul
        when initializing an observation table
    '''
    def __init__(self):
        super().__init__()

    def query(self, word: tuple) -> list:
        pass
    
    def pre(self):
        pass

    def post(self):
        pass
    
    def step(self, letter):
        pass

sul = POMDP() # we use despot in place of SUL

overall_stat = stats() # object to store the overall stats


def run_cplus(alphabet: list, actions: dict, init_action: int,
              graph: graph_preprocessing.graph_view_of_pomdp,
              bad_obs: list,
              threshold: int,
              in_cex_processing: str,
              d_storm_strat: dict,
              max_length: int,
              n_threads: int,
              filename: str):
    
    csvfile = None
    if (d_storm_strat == None):
        csvfile=open('./output/outputcplusDespot.csv', 'a')  # open output file
    else:
        csvfile=open('./output/outputcplusStorm.csv', 'a')
    csvfile.write("\n"+filename.split('/')[-1]+','+str(max_length)+','+str(threshold)+',')  # write filename, max path length and threshold
        
    original_start_time = time.time()

    global invalid_words
    global despot_queries

    # ============= L* =============
    # the below implementation is a modification of the  
    # L* implementation in AALpy (https://github.com/DES-Lab/AALpy)
    # we modify how membership and equivalence queries are performed

    # fixing the parameters for the learning algorithm
    closing_strategy = 'shortest_first'
    e_set_suffix_closed = False
    all_prefixes_in_obs_table = True
    max_learning_rounds = None
    cache_and_non_det_check = True
    print_level = 1
    cex_processing = in_cex_processing
    if(rivest_schapire):
        cex_processing = 'rs'

    start_time = time.time()
    eq_query_time = 0
    learning_rounds = 0
    hypothesis = None

    observation_table = pObservationTable(alphabet, sul, 'mealy', all_prefixes_in_obs_table)
    
    logging.info(f'initializing obs table')
    t_update_obs = time.time()

    logging.info('calling observation_table.update()')
    observation_table.update(graph, invalid_words, d_storm_strat, despot_queries, init_action, overall_stat, n_threads, s_set=None, e_set=None, init_round=True)
    logging.info('calling observation_table.update() - done')

    overall_stat.t_update_obs += round(time.time() - t_update_obs, 4)
    overall_stat.n_update_obs_call += 1
    logging.info(f'initializing obs table - done')

    cex = None
    iteration = 0
    cplus_status = None # flag to denote if cplus failed

    while True:        
        print(f'\nGenerating hypothesis #{iteration}')
        logging.info(f'observation table #{iteration} created, now starting the learning loop')
        iteration += 1

        if max_learning_rounds and learning_rounds == max_learning_rounds:
            break

        # Make observation table consistent (iff there is no counterexample processing)
        start_time = time.time()
        if rivest_schapire == False: 
            # Not required for Rivest-Schapire cex processing
            logging.info('getting causes of consistency')
            inconsistent_rows = observation_table.get_causes_of_inconsistency()
            logging.info('getting causes of consistency - done')
            
            while inconsistent_rows is not None:
                added_suffix = extend_set(observation_table.E, inconsistent_rows)
                
                t_update_obs = time.time()
                logging.info('calling observation_table.update')
                observation_table.update(graph, invalid_words, d_storm_strat, despot_queries, init_action, overall_stat, n_threads, e_set=added_suffix)
                logging.info('calling observation_table.update - done')

                overall_stat.t_update_obs += round(time.time() - t_update_obs, 4)
                overall_stat.n_update_obs_call += 1

                inconsistent_rows = observation_table.get_causes_of_inconsistency()
        
        overall_stat.t_consistency += round(time.time() - start_time, 4)
        
        # Close observation table
        start_time = time.time()
        rows_to_close = observation_table.get_rows_to_close(closing_strategy)
        
        while rows_to_close is not None:
            rows_to_query = []
            for row in rows_to_close:
                observation_table.S.append(row)
                rows_to_query.extend([row + (a,) for a in alphabet])
            
            t_update_obs = time.time()
            observation_table.update(graph, invalid_words, d_storm_strat, despot_queries, init_action, overall_stat, n_threads, s_set=rows_to_query)
            overall_stat.t_update_obs += round(time.time() - t_update_obs, 4)
            overall_stat.n_update_obs_call += 1

            rows_to_close = observation_table.get_rows_to_close(closing_strategy)
            
        overall_stat.t_close += round(time.time() - start_time, 4)

        # Generate hypothesis
        start_time = time.time()
        hypothesis = observation_table.gen_hypothesis(no_cex_processing_used=cex_processing is None)
        overall_stat.t_gen_hypothesis += round(time.time() - start_time, 4)

        if cex is None:
            learning_rounds += 1

            if print_level > 1:
                print(f'Hypothesis {learning_rounds}: {len(hypothesis.states)} states.')

            if print_level == 3:
                print_observation_table(observation_table, 'det')
        
        print(f'building hypothesis ...')
        hypothesis.save('./tmp/hypothesis.dot', 'dot')
        print(f'# states in hypothesis = {len(hypothesis.states)} ')
        time_elapsed = round(time.time() - original_start_time, 2)
        print("Time elapsed till now: ", time_elapsed)

        # post-processing of the hypothesis

        observations = ["obs"] 

        post_process_dot('./tmp/hypothesis.dot', actions, observations)

        # Querying storm for finding if model-checking succeeds
        # if it fails, we get a counter-example in tmp/counterexample.txt

        start_time = time.time() # start counting time
        subprocess.run([config.STORM_DIR+os.sep+'/build/bin/storm-pomdp', '--explicit-drn', config.drn_filename(tmp_folder), '--prop', f'Pmax<={threshold} [F \"bad\"]', '--evaluate-policy-as-dot', './tmp/hypothesis.dot', '--buildobsval', '--buildchoicelab', '--buildstateval', '--get-counterexample', './tmp/counterexample.txt', '--counterexample-max-length', str(max_length)], text=True)
        overall_stat.t_storm += round(time.time() - start_time, 4)
        
        cex_file = './tmp/counterexample.txt'
        
        # fetch observation sequences from cex_file
        observation_sequences = extract_observation_sequences(cex_file)
        
        print(f'found {len(observation_sequences)} observation sequences in the counterexample file')
        if len(observation_sequences) == 0:
            cplus_status = 1
            break
        
        cexes = []
        for obs_seq in observation_sequences:
            cex = find_cex(observation_table, hypothesis, obs_seq, bad_obs, d_storm_strat, despot_queries, init_action)
            if cex is not None and cex not in cexes:
                cexes.append(cex)
                if len(cexes) == no_cexes:
                    break

        if len(cexes) == 0:
            cplus_status = 0
            break
        
        # Tracking suffices added in this iteration
        added_suffices = []
   
        flag_added=False
        lastPrefix = None

        for cex in cexes:
            cex = tuple(cex)

            if print_level == 3:
                print('Counterexample', cex)

            # Rivest and Schapire style processing

            if rivest_schapire:
                logging.info('Processing counterexample using Rivest and Schapire method')

                # Construct the action-observation sequence for the counterexample
                act_obs_seq = create_sequence(d_storm_strat, despot_queries,
                                cex,
                                output_query_despot()[0])
                
                action_despot_cex = None
                if d_storm_strat is not None:
                    action_despot_cex = fetch_from_storm_strat(d_storm_strat, cex)
                # Final action taken by despot
                else:
                    action_despot_cex = output_query_despot(act_obs_seq)[0] 

                # store the comptuted output in cache
                despot_queries[str(cex)] = tuple(act_obs_seq[i][0] for i in range(len(act_obs_seq))) + (action_despot_cex, )
                
                m = len(cex)
                low = 1
                high = m
                suffixIndex = 0 
                distinguishingSuffix = []
                
                rep_cache = {}
                
                if test==1:
                    # linear search for finding the breakpoint.
                    while low<=high:
                        prefix= cex[:low]
                        suffix= cex[low:]
                        if low not in rep_cache:
                            rep_cache[low] = get_row_representative(prefix, observation_table, hypothesis)
                        rep_prefix = rep_cache[low]
                        if print_level == 3:
                            print("Counterexample: ", cex)
                            print("prefix, Rep Prefix: ", prefix,rep_prefix)
                            print("suffix: ", suffix)
                        suffixDist = checkActionForAllPrefixes(rep_prefix, prefix, suffix, hypothesis, d_storm_strat, despot_queries, act_obs_seq, action_despot_cex)
                        if suffixDist is None:
                            low = low+1
                        else:
                            suffixIndex = low
                            distinguishingSuffix = suffix
                            break

                else:
                    #binary search for finding the breakpoint in the counterexample
                    while low <= high:
                        mid = (low+high)//2
                        
                        prefix = cex[:mid]
                        suffix = cex[mid:]
                        
                        # Find the state of the hypothesis after reading the prefix
                        # Find the representative string in S that leads to the same state
                        if mid not in rep_cache:
                            rep_cache[mid] = get_row_representative(prefix, observation_table, hypothesis)
            
                        rep_prefix = rep_cache[mid]
                        if print_level == 3:
                            print("Counterexample: ", cex)
                            print("prefix, Rep Prefix: ", prefix,rep_prefix)
                            print("suffix: ", suffix)

                        suffixDist = checkActionForAllPrefixes(rep_prefix, prefix, suffix, hypothesis, d_storm_strat, despot_queries, act_obs_seq, action_despot_cex)
                        

                        if suffixDist is None:
                            # Discrepancy is in the second half
                            low = mid+1
                        else:
                            # Potential breakpoint, go left to find smaller index
                            suffixIndex = mid
                            high = mid-1
                        lastPrefix = prefix
                        distinguishingSuffix = suffix
                
                
                newColumn = [tuple(distinguishingSuffix)] 

                added_suffix = extend_set(observation_table.E, newColumn)

                if print_level == 3:
                    print("New Suffix: ", added_suffix)
                
                if((len(added_suffix)==0 or added_suffix==[()])): 
                    if newColumn not in added_suffices:
                        logging.info('No new suffix added, continuing to next counterexample')
                else:
                    flag_added=True
        
                t_update_obs = time.time()
                logging.info('calling observation_table.update')
                
                if(flag_added== True):
                    if(len(added_suffix)!=0 and added_suffix!=[()]): # change if using more than 1 cex
                        observation_table.update(graph, invalid_words, d_storm_strat, despot_queries, init_action, overall_stat, n_threads, e_set=added_suffix)
      
                    logging.info('calling observation_table.update - done')
                    logging.info('Updated table, breaking out of loop to generate new hypothesis')
                    break   
                
            else:
                # Process counterexample and ask membership queries
                s_to_update = []
    
                added_rows = extend_set(observation_table.S, all_prefixes(cex))
                s_to_update.extend(added_rows)
                for p in added_rows:
                    s_to_update.extend([p + (a,) for a in alphabet])

                t_update_obs = time.time()
                observation_table.update(graph, invalid_words, d_storm_strat, despot_queries, init_action, overall_stat, n_threads, s_set=s_to_update)
                overall_stat.t_update_obs += round(time.time() - t_update_obs, 4)
                overall_stat.n_update_obs_call += 1
        if flag_added == False:
            print("Failed! Stopping learning")
            exit()
        if print_level == 3:
            print_observation_table(observation_table, 'det')
        continue

    total_time = round(time.time() - start_time, 2)
    learning_time = round(total_time - eq_query_time, 2)

    info = {
        'learning_rounds': learning_rounds,
        'automaton_size': hypothesis.size,
        'queries_learning': sul.num_queries,
        'steps_learning': sul.num_steps,
        'queries_eq_oracle': 0,
        'steps_eq_oracle': 0, 
        'learning_time': learning_time,
        'eq_oracle_time': eq_query_time,
        'total_time': total_time,
        'characterization_set': observation_table.E
    }
    if cache_and_non_det_check:
        info['cache_saved'] = sul.num_cached_queries

    # ============= L* =============
    if print_level == 3:
        print_observation_table(observation_table, 'det')
    
    print(f'------------------------------')
    print(f'L* finished')
    print(f'Final hypothesis saved to ./tmp/hypothesis.dot')
    post_process_dot('./tmp/hypothesis.dot', actions, observations)
    prune_dot_file('./tmp/hypothesis.dot', './tmp/counterexample_onpair.txt')
    print('Size of observation table:', len(observation_table.S), 'x', len(observation_table.E))
    print('Iterations:', iteration)

    assert cplus_status != None
    if (cplus_status == 0):
        print(f'\nFAIL: CPlus could not manage to find a satisfying policy :( ')
        csvfile.write("\n")
    else:
        print(f'\nSUCCESS: CPlus managed to find a satisfying policy !\n')
        csvfile.write(f"{round(time.time() - original_start_time, 4)}, {str(len(observation_table.S))+'x'+str(len(observation_table.E))}, {hypothesis.size}, {iteration} \n")
    csvfile.flush()


def parse_storm_strat(storm_strat: str,
                      d_actions: dict) -> dict:
    '''this function parses the strategy 
       computed by storm so that learning algorithm
       can use it before relying on despot 
    '''
    d = dict()
    with open(storm_strat, 'r') as storm:
        for l in storm:
            curr_state = l[:l.find(':')].replace(' ', '')
            split_string = l[l.find(':')+1:].split(',')
            i = 0
            next_triples = []
            for x in split_string:
                if i == 0:
                    # x is of the form ([obs=*]
                    obs = (x.strip().split('='))[1].replace(']','')
                    i = 1
                elif i == 1:
                    if '|' in x or x.strip().startswith("sched"): # this means, storm reached cutoff
                        act = -1
                    try:
                        act = d_actions[x.strip()]
                    except KeyError: 
                        for _str_a, _a in d_actions.items():
                            if not _str_a.startswith('_') and _str_a != 'INIT':
                                act = _a
                                break
                    i = 2
                elif i == 2:
                    nxt_state = x.strip().replace(')','')
                    next_triples.append((obs, act, nxt_state))
                    i = 0

            for obs, act, nxt_state in next_triples:
                if curr_state not in d:
                    d[curr_state] = {}
                d[curr_state][obs] = (act, nxt_state)
    
    if d == {}:
        return None
    return d

if __name__ == "__main__":
    initial_start_time = time.time()

    open('info.log', 'w') # create an empty log file
    logger = logging.getLogger(__name__)
    logging.basicConfig(format='%(asctime)s %(message)s', datefmt='%m/%d/%Y %I:%M:%S', level=logging.DEBUG, filename="info.log", filemode='a')

    # parse command line arguments
    argparser = argparse.ArgumentParser(description="run cplus to synthesize fsc")
    argparser.add_argument('--inp', dest='filename', type=str, 
                            help='path to the folder containing the required files',
                            required=True, metavar='<str>')
    argparser.add_argument('--t', dest='threshold', type=str, 
                            help='threshold for the pctl formula',
                            required=True, metavar='<float>')
    argparser.add_argument('--storm-strat', dest='storm_strat', type=str, 
                            help="genearte and use storm's strategy (y/n)",
                            required=False, metavar='<str>', default='n')
    argparser.add_argument('--path-max-length', dest='max_length', type=int, 
                            help="max length of the path to be generated",
                            required=True, metavar='<int>')
    argparser.add_argument('--nt', dest='n_threads', type=int, 
                            help="number of threads to use",
                            required=False, metavar='<int>')
    args = argparser.parse_args()

    filename = args.filename

    # threshold for the pctl formula to be model checked
    threshold = args.threshold 
    
    # temporary folder
    tmp_folder = './tmp'
    if os.path.exists(tmp_folder): shutil.rmtree(tmp_folder)
    os.makedirs(tmp_folder)
    
    open('./tmp/counterexample_onpair.txt', 'w')
    
    with open(f'{tmp_folder}/temp.txt', 'w') as outfile:
        outfile.write(filename)

    alphabet = sorted(config.fetch_observations(tmp_folder))

    logger.info("despot file compilation starts")
    start_time = time.time() # time to build the pomdp model in despot
    if platform == "darwin": # on macOS
        subprocess.run(['g++', '-std=c++17', '-O3', '-Wall', '-Wno-sign-compare', './membership.cpp', config.filename_cpp, '-I', config.DESPOT_DIR+os.sep+'include', '-include', config.filename_myplanner, '-L', config.DESPOT_DIR+os.sep+'build', '-ldespot', f'-Wl,-rpath,{config.DESPOT_DIR + os.sep + "build"}', '-o', f'{tmp_folder}/a.out'])
    else:
        subprocess.run(['g++', '-std=c++17', '-O3', '-Wall', '-Wno-sign-compare', './membership.cpp', config.filename_cpp, '-I', config.DESPOT_DIR+os.sep+'include', '-include', config.filename_myplanner, '-L', config.DESPOT_DIR+os.sep+'build', '-ldespot', f'-Wl,-rpath={config.DESPOT_DIR+os.sep}build', '-o', f'{tmp_folder}/a.out'])
    overall_stat.t_despot += round(time.time() - start_time, 4)
    logger.info("despot file compilation ends")

    bad_obs = config.fetch_bad_obs(tmp_folder)

    d_actions = config.fetch_actions(tmp_folder)
    d_actions_inverted = {}
    for i, obs in d_actions.items():
        d_actions_inverted[obs] = i

    if args.storm_strat == 'y':
        use_storm_strat = True
    elif args.storm_strat == 'n':
        use_storm_strat = False
    else:
        raise TypeError('unexpected value for storm_strat, only y or n is allowed')

    max_length = args.max_length

    d_storm_strat = None
    if use_storm_strat:
        logger.info("generating strategy from storm")
        subprocess.run([config.STORM_DIR+os.sep+'/build/bin/storm-pomdp', '--explicit-drn', config.drn_filename(tmp_folder), '--prop', config.props_filename(tmp_folder), '--belief-exploration', 'unfold', '--buildfull', '--buildchoicelab', '--buildchoiceorig', '--buildstateval', '--buildobsval'], text=True)
        logger.info("storm strategy built")
        d_storm_strat = parse_storm_strat('./tmp/storm_policy', d_actions_inverted)

    # we store the pomdp as a graph, to check quickly
    # if an observation sequence is valid or not
    logger.info(f'creating the underlying graph')
    graph = graph_preprocessing.graph_view_of_pomdp(args.filename+'.drn', d_actions_inverted)
    logger.info(f'graph creation done')

    in_cex_processing = None

    init_action = output_query_despot()[0]

    if args.n_threads is not None:
        n_threads = int(args.n_threads)
    else:
        n_threads = os.cpu_count() - 2

    logger.info('calling run_cplus')
    run_cplus(alphabet, d_actions, init_action, graph, bad_obs, threshold, in_cex_processing, d_storm_strat, max_length, n_threads, filename)

    logger.info('run_cplus terminated')
    print('\n-------------------------------------')
    print(f'Total time taken by cplus = {round(time.time() - initial_start_time, 4)}')
    print('-------------------------------------')
    
    logger.info('learning finished ...')


