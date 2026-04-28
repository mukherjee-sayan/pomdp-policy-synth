# ===========================================
# some parts of this implementation is copied AND MODIFIED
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

from multiprocessing import Pool
from functools import partial
import logging

from aalpy.learning_algs.deterministic import ObservationTable
from aalpy.base import Automaton
from aalpy.automata import MealyState
from aalpy.automata.MealyMachine import MealyMachine

from utils import *
from stats import stats
import graph_preprocessing

# Observation Table for our algorithm
# with the membership checks now using DESPOT
class pObservationTable(ObservationTable.ObservationTable):

    def get_rows_to_close(self, closing_strategy='longest_first'):
        """
        Get rows for that need to be closed. Row selection is done according to closing_strategy.
        The length of the row is defined by the length of the prefix corresponding to the row in the S set.
        longest_first -> get all rows that need to be closed and ask membership queries for the longest row first
        shortest_first -> get all rows that need to be closed and ask membership queries for the shortest row first
        single -> find and ask membership query for the single row
        single_longest -> returns single longest row to close

        Args:

            closing_strategy: one of ['shortest_first', 'longest_first', 'single'] (Default value = 'longest_first')

        Returns:

            list if non-closed exist, None otherwise: rows that will be moved to S set and closed

        """
        closing_options = ['shortest_first', 'longest_first', 'single', 'single_longest']
        assert closing_strategy in closing_options
        rows_to_close = []
        row_values = set()

        s_rows = {self.T[s] for s in self.S}

        for t in self.s_dot_a():
            row_t = self.T[t]
            if len(row_t) == 0:
                continue
            if row_t not in s_rows and row_t not in row_values:
                rows_to_close.append(t)
                row_values.add(row_t)

                if closing_strategy == 'single':
                    return rows_to_close

        if not rows_to_close:
            return None

        if 'longest' in closing_strategy:
            rows_to_close.sort(key=len, reverse=True)
            if closing_strategy == 'longest_first':
                return rows_to_close
            if closing_strategy == 'single_longest':
                return [rows_to_close[0]]

        return rows_to_close
    
    def get_causes_of_inconsistency(self):
        """
        If the two rows in the S set are the same, but their one letter extensions are not, this method founds
        the cause of inconsistency and returns it.
        :return:

        Returns:

            a+e values that are the causes of inconsistency

        """
        for i, s1 in enumerate(self.S):
            for s2 in self.S[i + 1:]:
                if self.T[s1] == self.T[s2]:
                    for a in self.A:
                        if self.T[s1 + a] != self.T[s2 + a]:
                            if len(self.T[s1 + a]) == 0 or len(self.T[s2 + a]) == 0:
                                return [(a)]
                            for index, e in enumerate(self.E):
                                if self.T[s1 + a][index] != self.T[s2 + a][index]:
                                    return [(a + e)]

        return None
    
    def gen_hypothesis(self, no_cex_processing_used=False) -> Automaton:
        """
        Generate automaton based on the values found in the observation table.
        :return:

        Args:

            check_for_duplicate_rows:  (Default value = False)

        Returns:

            Automaton of type `automaton_type`

        """
        state_distinguish = dict()
        states_dict = dict()
        initial_state = None
        assert self.automaton_type == 'mealy'
        automaton_class = {'mealy': MealyMachine}

        s_set = self.S
        # Added check for the algorithm without counterexample processing
        if no_cex_processing_used:
            s_set = self._get_row_representatives()

        # create states based on S set
        stateCounter = 0
        for prefix in s_set:
            state_id = f's{stateCounter}'

            states_dict[prefix] = MealyState(state_id)

            states_dict[prefix].prefix = prefix
            state_distinguish[tuple(self.T[prefix])] = states_dict[prefix]

            if not prefix:
                initial_state = states_dict[prefix]
            stateCounter += 1

        # add transitions based on extended S set
        for prefix in s_set:
            for a in self.A:
                if len(self.T[prefix + a]) != len(self.E):
                    # if there is a partially filled row
                    if len(self.T[prefix + a]) != 0:
                        self.T[prefix + a] = () # reset
                    
                    assert len(self.T[prefix + a]) == 0
                    # it must be completely empty
                    
                    state_in_S = states_dict[prefix] # self loop
                    states_dict[prefix].transitions[a[0]] = state_in_S

                    states_dict[prefix].output_fun[a[0]] = self.T[tuple()][self.E.index(a)]
                    continue

                state_in_S = state_distinguish[self.T[prefix + a]]
                states_dict[prefix].transitions[a[0]] = state_in_S
                states_dict[prefix].output_fun[a[0]] = self.T[prefix][self.E.index(a)]


        automaton = automaton_class[self.automaton_type](initial_state, list(states_dict.values()))
        automaton.characterization_set = self.E

        return automaton
    
    def parallel_invalidity_check(self, d_storm_strat: dict, despot_cache: dict, init_action: int, graph: graph_preprocessing.graph_view_of_pomdp, _invalid: dict, s: tuple):
        if s in self.S and len(self.T[s]) == len(self.E):
            return None
        elif len(s) == 0 and len(self.T[s]) != len(self.E):
            return s
        elif is_invalid(d_storm_strat, despot_cache, s, tuple(), init_action, graph, _invalid):
            return 'Empty'
        else: 
            return s

    def update(self, graph: graph_preprocessing.graph_view_of_pomdp,
               invalid_words: set, d_storm_strat: dict, despot_queries: dict, init_action:int, overall_stat: stats, n_threads: int, s_set: list = None, e_set: list = None, init_round = False):
        update_S_t = s_set if s_set else list(self.S) + list(self.s_dot_a())
        update_S = []
        update_E = e_set if e_set else self.E

        logging.info('parallel checking of invalidy starts')
        # rule out all invalid words
        with Pool(n_threads) as p_invalid:
            _args = partial(self.parallel_invalidity_check, d_storm_strat, despot_queries, init_action, graph, invalid_words)
            logging.info('executing map() 1')
            chunksize = max(1, len(update_S_t) // (4 * n_threads))
            valid_words_s = p_invalid.map(_args, update_S_t, chunksize=chunksize)
            logging.info('executing map() 1- done')
        for i in range(len(update_S_t)):
            if update_S_t[i] in invalid_words:
                continue
            elif valid_words_s[i] == 'Empty':
                invalid_words[update_S_t[i]] = 0
            elif valid_words_s[i] == None:
                continue
            else:
                update_S.append(valid_words_s[i])
        logging.info('parallel checking of invalidy starts - done')

        # This could save few queries
        update_S.reverse()

        # words to query
        words = [(s,e) for s in update_S for e in update_E]

        # query despot for each word paralelly
        logging.info('parallel computation for membership queries starts')
        # === parallel compuation ===
        # NOTE: checked that this is saving time (3sec) on grid-no-target
        with Pool(n_threads) as p:
            arguments = partial(self.compute_value, graph, d_storm_strat, despot_queries, init_action, invalid_words)
            logging.info('executing map() 2')
            chunksize = max(1, len(words) // (4 * n_threads))
            despot_ans = p.map(arguments, words, chunksize=chunksize)
            logging.info('executing map() 2- done')
        # ===========================
        logging.info('parallel computation for membership queries ends')

        # === serial computation ====
        # despot_ans = [self.compute_value(graph, despot_queries, invalid_words, w) for w in words]
        # ===========================

        for s in update_S:
            if (len(self.T[s]) == len(self.E)): continue
            for e in update_E:
                se = s + e
                se_index = words.index((s,e))

                obs_table_entry = despot_ans[se_index][0]
                self.T[s] += obs_table_entry # update the table

                # update cache
                despot_queries[se] = despot_ans[se_index][1] 
                for w in despot_ans[se_index][3]: # add temporary cache 
                    despot_queries[w] = despot_ans[se_index][3][w]
                
                # update the overall stats
                se_stats = despot_ans[se_index][2]
                overall_stat.n_despot_calls += se_stats.n_despot_calls
                overall_stat.n_found_in_cache += se_stats.n_found_in_cache
                overall_stat.n_invalid_seq += se_stats.n_invalid_seq
                overall_stat.t_despot += se_stats.t_despot
    
    def find_index_of_absence(self, w: tuple) -> int:
        # given a sequence (w) of actions,
        # find the shortest prefix that is not present from the table
        for i in range(len(w)):
            prefix = w[:i+1]
            for j in range(len(prefix)):
                s = prefix[:j+1]
                e = prefix[j+1:]
                if len(e) == 0:
                    if (s in self.T.keys()):
                        break
                elif (s in self.T.keys()) and (e in self.E):
                    break
            else:
                return i # the word prefix has not been queried in the table
        # the whole word has been queried, in this case, return -1
        return -1 

    def compute_value(self, graph: graph_preprocessing.graph_view_of_pomdp,
                        d_storm_strat: dict, despot_queries: dict, init_action: int, invalid_words: set, 
                        se_tuple: tuple):
        ''' given a sequence of observations
            compute the next action to be played
            according to DESPOT

            (use the table for every prefix that is already
            computed)
        '''
        assert len(se_tuple) == 2
        s = se_tuple[0]
        e = se_tuple[1]
        se = s + e
        
        stat = stats() # object to store statistics
        new_cache = {} # temporary cache

        # if this has already been computed then we fetch from cache
        if se in despot_queries:
            # the ENTIRE observation seq has already been computed
            logging.info(f'{se} was found in despot_cache')
            output = despot_queries[se]
            stat.n_found_in_cache += 1 
        
        elif (len(se) == 1):
            if not graph.is_valid([('!', se[0])]):
                invalid_words[se] = 1
                output = tuple(('?', ))
            else:
                output = tuple((init_action, ))
        
        else:
            # the observation sequence is not invalid
            # some parts (if not all) of the sequence
            # has not been computed before, must go for DESPOT now
            act_obs_seq = create_sequence(d_storm_strat, despot_queries, s, init_action)
            output = tuple(act_obs_seq[i][0] for i in range(len(act_obs_seq)))
            _full_act_obs_seq = [('!', se[0])] + act_obs_seq
            curr_se = s
        
            if s in invalid_words or not graph.is_valid(_full_act_obs_seq):
                if s not in invalid_words:
                    invalid_words[s] = 1
                output += tuple('?' for _ in range(len(e)))
                new_cache[se] = output
            else:
                for i in range(len(e)):
                    if curr_se in despot_queries:
                        nxt_action = despot_queries[curr_se][-1]
                        stat.n_found_in_cache += 1
                        output += (nxt_action, )
                    
                    else:
                        if len(curr_se) == 1:
                            assert act_obs_seq == []
                            nxt_action = init_action
                            _t = 0
                        else:
                            nxt_action = None
                            if d_storm_strat is not None:
                                nxt_action = fetch_from_storm_strat(d_storm_strat, curr_se)
                            _t = 0
                            if not nxt_action:
                                nxt_action, _t = output_query_despot(act_obs_seq)
                                stat.n_despot_calls += 1
                        stat.t_despot += _t
                        output += (nxt_action, )
                        new_cache[curr_se] = output
                    
                    # next action to be played from curr_se has been computed
                    act_obs_seq.append((nxt_action, e[i]))
                    _full_act_obs_seq.append((nxt_action, e[i]))

                    # update curr_se 
                    curr_se = s + e[:i+1]

                    if curr_se in invalid_words or not graph.is_valid(_full_act_obs_seq):
                        if curr_se not in invalid_words:
                            invalid_words[curr_se] = 1
                        stat.n_invalid_seq += 1
                        new_cache[curr_se] = output + ('?',)
                        output += tuple('?' for _ in range(len(e[i:])))
                        new_cache[se] = output
                        break
                
                if len(output) == len(se) - 1:
                    if se in despot_queries:
                        nxt_action = despot_queries[se][-1]
                        stat.n_found_in_cache += 1
                    elif se in invalid_words or not graph.is_valid(_full_act_obs_seq):
                        nxt_action = '?'
                        raise
                    else:
                        nxt_action = None
                        if d_storm_strat is not None:
                            nxt_action = fetch_from_storm_strat(d_storm_strat, se)
                        _t = 0
                        if not nxt_action:
                            nxt_action, _t = output_query_despot(act_obs_seq)
                            stat.n_despot_calls += 1
                        stat.t_despot += _t
                    output += tuple((nxt_action, ))
                    new_cache[se] = output
                elif len(output) == len(se):
                    pass
                else:
                    raise ValueError("Unexpected output value computed")

        if self.prefixes_in_cell and len(e) > 1:
            obs_table_entry = (tuple(output[-len(e):],),)
        else:
            obs_table_entry = (output[-1],)

        return (obs_table_entry, output, stat, new_cache)
