class stats:
    def __init__(self) -> None:
        self.n_despot_calls = 0
        self.n_invalid_seq = 0
        self.n_found_in_cache = 0
        self.n_update_obs_call = 0
        self.t_despot = 0 # total time taken by despot
        self.t_storm = 0 # total time taken by storm
        self.t_close = 0 # total time taken to close the table
        self.t_consistency = 0 # total time taken to make the table consistent
        self.t_gen_hypothesis = 0 # time to generate hypotheses
        self.t_update_obs = 0 # time taken by update_obs
    
    def __str__(self) -> str:
        _output = ''
        _output += f'# of calls to update_obs      = {self.n_update_obs_call}\n'
        _output += f'# of DESPOT calls             = {self.n_despot_calls}\n'
        _output += f'# of invalid sequences        = {self.n_invalid_seq}\n'
        _output += f'# of times seq found in cache = {self.n_found_in_cache}\n'
        _output += f'total time of update_obs      = {self.t_update_obs}\n'
        _output += f'total time taken by DESPOT    = {self.t_despot}\n'
        _output += f'total time taken by Storm     = {self.t_storm}\n'
        _output += f'total time to close           = {self.t_close}\n'
        _output += f'total time for consistency    = {self.t_consistency}\n'
        _output += f'total time to gen hypotheses  = {self.t_gen_hypothesis}\n'
        return _output
