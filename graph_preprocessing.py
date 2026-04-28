import igraph as ig
import sys
from typing import List, Tuple

def create_graph(drnFile:str, d_actions: dict) -> Tuple[ig.Graph, int, List[int], List[int]]:
    g = ig.Graph(directed=True)
    f = open(drnFile, 'r')
    data = f.readlines()
    f.close()
    states = []
    obs = []
    edges = []
    edges_labels = []
    initNode = None
    badObs = []
    goodObs = []

    current_state = None
    current_action = None
    for line in data:
        if line.startswith("state"):
            stateLabels = line.split('}')[-1].strip()
            line = line.split()
            current_state = int(line[1])
            current_obs = int(line[2][1:-1])
            states.append(current_state)
            obs.append(current_obs)           
            
            if "init" in stateLabels:
                initNode = current_state
            if "bad" in stateLabels:
                badObs.append(current_obs)
            if "goal" in stateLabels:
                goodObs.append(current_obs)

        elif line.startswith("\taction"):
            line = line.strip().split(" ")
            current_action = line[-1]

        elif line.startswith("\t\t"):
            line = line.strip().split(':')
            next_state = int(line[0].strip())
            edges.append((current_state, next_state))
            edges_labels.append(d_actions[current_action])
 
    g.add_vertices(len(states))
    g.vs['label'] = obs
    g.add_edges(edges)
    g.es['label'] = edges_labels
    return g, initNode, badObs, goodObs

def check_obs(G:ig.Graph, initial_node:int, badObs, goodObs, act_obs_seq:List[tuple]) -> bool:
    if len(act_obs_seq) == 0:
        return False
    
    if act_obs_seq[0][0] == '!' and G.vs[initial_node]["label"] != act_obs_seq[0][1]:
        return False

    current_states = [initial_node]

    for (act, obs) in act_obs_seq[1:]:
        if act == '?':
            return False
        if obs in goodObs + badObs:
            return False
        next_states = []
        for state in current_states:
            outgoings = G.es.select(_source=state)
            for edge in outgoings:
                if edge['label'] == act and G.vs[edge.target]['label'] == obs:
                    next_states.append(edge.target)
        current_states = next_states
        if len(current_states) == 0:
            return False
        
    return True

def main(drnFile:str, label_sequence:List[int]) -> bool:
    g, init, bad, good = create_graph(drnFile)
    return check_obs(g, init, bad, good, label_sequence)

class graph_view_of_pomdp:
    def __init__(self, drnFile: str, d_actions: dict) -> None:
        g, init, good, bad = create_graph(drnFile, d_actions)
        self.graph = g
        self.init  = init
        self.good_states = good
        self.bad_states  = bad
    
    def is_valid(self, act_obs_seq: list) -> bool:
        return check_obs(self.graph, self.init, 
                         self.bad_states, self.good_states,
                         act_obs_seq)

if __name__ == "__main__":
    drnFile = sys.argv[1]
    label_sequence = [int(x) for x in sys.argv[2:]]
    print(main(drnFile, label_sequence))