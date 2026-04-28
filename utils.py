import time
import subprocess
import networkx as nx
import re

import graph_preprocessing
from stats import stats
from despot_utils import create_sequence, output_query_despot, fetch_from_storm_strat

def extract_observation_sequences(inputfile: str) -> list:
    observation_sequences = [] # to store the paths

    with open(inputfile) as infile:
        s = infile.read().strip()
        if s == 'Empty' or s == '':
            return observation_sequences
        contents = s.strip().split('\n\n')
        obs_seq = tuple()
        for content in contents:
            lines = content.strip().split('\n')
            for line in lines:
                obs = re.search(r'obs = (\d+)', line).group(1) # TODO : support for strucutred observations
                obs_seq += (int(obs),)
            observation_sequences.append(obs_seq)
            obs_seq = tuple()
    return observation_sequences

def post_process_dot(dotFile: str, actions:dict, observations:list) -> None:
    ''' post processes the dot file to make it compatible
        with storm
    '''
    def replacement(match):
        obs = match.group(1)
        act_idx = match.group(2)
        act = '?'
        if act_idx != '?':
            act = actions[int(act_idx)]
        return f'label="[obs={obs}]/{act}"'
        
    expr = re.compile(r'label="(\d+)/([\d\?]+)"') 
    # s0 -> s1 [label="0/0"];
    
    with open(dotFile, 'r') as f:
        text = f.read()
        f.close()
        modified_text = expr.sub(replacement, text)

    with open(dotFile, 'w') as f:
        f.write(modified_text)
 
def prune_dot_file(dotFile: str, exploredObsNodeFile: str) -> None:
    ''' given a dot file, this function prunes the file
        to remove the unexplored nodes
    '''
    print(f'Pruning the dot file {dotFile} ... ')
    g = nx.drawing.nx_pydot.read_dot(dotFile)
    
    exploredObsNodes = []
    exprON = re.compile(r'Obs\s\=\s(\d+),\snode\s\=\s(s\d+)')
    f = open(exploredObsNodeFile, 'r')
    for line in f:
        if exprON.match(line):
            obs, node = exprON.match(line).groups()
            exploredObsNodes.append((f"[obs={obs}]", node))

    edges = list(g.edges(keys=True))

    # removing the edges that are not reachable in the Markov chain
    for u,v,k in edges:
        if not (u == "__start0") and (g[u][v][k].get('label').split('/')[0][1:], u) not in exploredObsNodes:
            g.remove_edge(u, v, key=k)
        elif '?' in g[u][v][k].get('label'):
            g.remove_edge(u, v, key=k)
        else:
            pass

    # removing the nodes that are not reachable in the FSM
    initial_node = [n for n in g.nodes() if n == "__start0"][0]
    reachable_nodes = nx.descendants(g, initial_node) | {initial_node}
    g.remove_nodes_from([n for n in g.nodes() if n not in reachable_nodes])

    nx.drawing.nx_pydot.write_dot(g, dotFile[:-4] + '_pruned.dot')

def compute_using_despot(obs_seq: list,
                         despot_queries: dict,
                         init_action: int, stat: stats) -> list:
    ''' given a sequence of observations
        search the table for the prefix of the sequence
        that has already been computed, for the rest, 
        use Despot to find the outputs
    '''
    # list to store the (action, obs) sequence
    act_obs_seq = [(init_action, obs_seq[1])] 
    
    # we keep a dict to store the new queries
    # this will be added to despot_queries later
    new_despot_queries_made = {} 
    
    for i in range(2, len(obs_seq)):
        obs = obs_seq[i]

        if obs_seq[:i] in despot_queries:
            action = despot_queries[obs_seq[:i]][-1]
            stat.n_found_in_cache += 1

        else:
            print(f'querying despot for {obs}')
            action, time_taken = output_query_despot(act_obs_seq)
            act_seq = tuple([act_obs_seq[i][0] 
                            for i in range(len(act_obs_seq))] + [action]) 
            # store in temporary cache
            new_despot_queries_made[obs_seq[:i]] = act_seq
            stat.n_despot_calls += 1
            stat.t_despot += time_taken
        
        act_obs_seq.append((action, obs))

    next_action, time_taken = output_query_despot(act_obs_seq)
    stat.n_despot_calls += 1
    stat.t_despot += time_taken

    output = ([act_obs_seq[i][0] for i in range(len(act_obs_seq))] + 
                [next_action])
    return output, new_despot_queries_made

def is_invalid(d_storm_strat: dict, despot_cache: dict, s: tuple, e: tuple, init_action: int,
               graph: graph_preprocessing.graph_view_of_pomdp,
               invalid_words: set):
    # search the cache to see if a prefix of se is invalid
    full_act_obs_seq = [('!',s[0])] # including the dummy initial action !
    if len(e) != 0:
        se = s + e
    else:
        se = s
    for i in range(0, len(se)): 
        # iterating from the end, because
        # longer words are more probable to be invalid(?)
        if se[:i] in invalid_words:
            return True

    full_act_obs_seq.extend(create_sequence(d_storm_strat, despot_cache, se, init_action))
    ans = not graph.is_valid(full_act_obs_seq)

    return ans
