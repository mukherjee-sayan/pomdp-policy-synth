import re
import os
from zipfile import Path

def get_val_from_line(l: str, value_to_be_reversed: bool):
    if l.startswith('optimum: '):
        val = re.search(r"optimum: (\d+.\d+)", l)
    else:
        val = re.search(r"opt = (\d+.\d+)", l)
    if val:
        if value_to_be_reversed:
            return round(1 - float(val.group(1)), 2)
        else:
            return round(float(val.group(1)), 2)
    return None

def get_time_from_line(l: str):
    time_taken = re.search(r"synthesis time: (\d+.\d+) s", l)
    if time_taken:
        time_taken = round(float(time_taken.group(1)), 2)
    else:
        time_taken = None
    
    elapsed_time = re.search(r"elapsed (\d+) s", l)
    if elapsed_time:
        elapsed_time = round(float(elapsed_time.group(1)), 2)
    else:
        elapsed_time = None

    return (time_taken, elapsed_time)

def get_fsc_size_from_line(l: str):
    fsc_size = re.search(r"Synthesizing optimal k=(\d+)", l)
    if fsc_size:
        return int(fsc_size.group(1))
    else:
        return None

def fetch_optimal_value(filename: str, reverse_val: bool):
    opt_val = None
    with open(str(filename), 'r') as paynt_output:
        for l in reversed(paynt_output.readlines()):
            opt_val = get_val_from_line(l, reverse_val)
            if opt_val != None:
                return opt_val

def find_time_taken_to_opt_val(filename: str, reverse_val: bool):
    time_taken_so_far = 0
    last_printed_elapsed_time = None
    curr_fsc_size = 0

    opt_val = fetch_optimal_value(filename, reverse_val)

    with open(str(filename), 'r') as paynt_output:
        for l in paynt_output.readlines():
            # check fsc size
            fsc_size = get_fsc_size_from_line(l)
            if fsc_size != None:
                curr_fsc_size = fsc_size

            time_taken, elapsed_time = get_time_from_line(l)
            if time_taken != None:
                time_taken_so_far += time_taken
            if elapsed_time != None:
                last_printed_elapsed_time = elapsed_time
            if l.startswith('--------------------'):
                # reset elapsed time
                if last_printed_elapsed_time != None:
                    time_taken_so_far += last_printed_elapsed_time
                    last_printed_elapsed_time = 0
            
            curr_val = get_val_from_line(l, reverse_val)
            if curr_val != None:
                if curr_val == opt_val:
                    return str(opt_val), round(time_taken_so_far, 2), curr_fsc_size
        
        raise ValueError('could not compute optimal value!')

def find_time_taken_to_exceed(filename: str, thres: float, 
                              reverse_val: bool):
    time_taken_so_far = 0
    last_printed_elapsed_time = None
    curr_fsc_size = 0

    with open(str(filename), 'r') as paynt_output:
        for l in paynt_output.readlines():
            # check fsc size
            fsc_size = get_fsc_size_from_line(l)
            if fsc_size != None:
                curr_fsc_size = fsc_size
            
            # fetch details about time
            time_taken, elapsed_time = get_time_from_line(l)
            if time_taken != None:
                time_taken_so_far += time_taken
            if elapsed_time != None:
                last_printed_elapsed_time = elapsed_time
            if l.startswith('--------------------'):
                # reset elapsed time
                if last_printed_elapsed_time != None:
                    time_taken_so_far += last_printed_elapsed_time
                    last_printed_elapsed_time = 0
            
            # see if curr_val exceeds the threshold
            curr_val = get_val_from_line(l, reverse_val)
            if curr_val != None:
                if curr_val > thres:
                    return time_taken_so_far, curr_fsc_size
        
        return None, None

def type_of_objective(filename: str):
    with open(str(filename), 'r') as paynt_output:
        for l in paynt_output.readlines():
            pmin = 'Pmin' in l
            pmax = 'Pmax' in l
            if pmin != False or pmax != False:
                assert pmin != pmax
                if pmin == True:
                    return 'Pmin'
                elif pmax == True:
                    return 'Pmax'
                else:
                    raise ValueError
        raise TypeError('File does not contain a formula!')

def fetch_stats(filename: str):
    _type = type_of_objective(filename)
    assert _type in ['Pmin', 'Pmax']
    reverse_val = False
    if _type == 'Pmin':
        reverse_val = True

    # initialize stats
    stats = []
    
    # compute stats for threshold = 0.2
    time_taken, fsc_size = find_time_taken_to_exceed(filename, 0.2, reverse_val)
    stats.append(('0.2', fsc_size, time_taken))
    
    # compute stats for threshold = 0.5
    time_taken, fsc_size = find_time_taken_to_exceed(filename, 0.5, reverse_val)
    stats.append(('0.5', fsc_size, time_taken))
    
    # compute stats for threshold = 0.8
    from pathlib import Path

    if Path(filename).name.startswith("hallway"):
        time_taken, fsc_size = find_time_taken_to_exceed(filename, 0.99, reverse_val)
        stats.append(('0.99', fsc_size, time_taken))
    else:
        time_taken, fsc_size = find_time_taken_to_exceed(filename, 0.8, reverse_val)
        stats.append(('0.8', fsc_size, time_taken))
    
    # compute stats for optimal val
    opt_val, time_taken, fsc_size = find_time_taken_to_opt_val(filename, reverse_val)
    stats.append((opt_val, fsc_size, time_taken))

    try:
        assert len(stats) == 4
    except KeyError:
        print(f'did not compute enough stats for {filename}')
        raise KeyError
    return stats

def fetch_stats_1(filename: str):
    best_val = None
    time_to_get_best = None
    last_print_opt = None
    last_elapsed_time = None

    current_best_val = None

    values_increase = False
    # with open(str(filename), 'r') as paynt_output:

    with open(str(filename), 'r') as paynt_output:
        for l in reversed(paynt_output.readlines()):
            # if l.startswith("optimum: "):
            #     best_val = float(l.strip().split(':')[1].strip())
            #     # print(f'best val paynt could produce: {best_val}')
            #     break
            best_val = get_val_from_line(l)
            if best_val != None:
                break
    
    if best_val == None:
        # no optimum was printed
        with open(str(filename), 'r') as paynt_output:
            for l in reversed(paynt_output.readlines()):
                try:
                    assert l.startswith('> progress')
                except AssertionError:
                    break
                # opt_val = re.search(r"opt = (\d+.\d+)", l)
                # if opt_val:
                #     last_print_opt = float(opt_val.group(1))
                last_print_opt = get_val_from_line(l)

                elapsed_time = re.search(r"elapsed (\d+) s", l)
                if elapsed_time:
                    last_elapsed_time = round(float(elapsed_time.group(1)),2)
                
                if last_print_opt != best_val:
                    if best_val != None:
                        break
                    else:
                        best_val = last_print_opt
    
    if last_print_opt == None:
        assert last_elapsed_time == None
        assert best_val != None

    with open(str(filename), 'r') as paynt_output: 
        output_stat = ()
        current_fsc_size = 0
        time_taken_so_far = 0

        for l in paynt_output.readlines():
            fsc_size = re.search(r"Synthesizing optimal k=(\d+)", l)
            if fsc_size:
                fsc_size = int(fsc_size.group(1))
                assert int(fsc_size) >= current_fsc_size
                current_fsc_size = int(fsc_size)
                # print(f'current fsc size {current_fsc_size}')

            time_taken = re.search(r"synthesis time: (\d+.\d+) s", l)
            if time_taken:
                time_taken = float(time_taken.group(1))
                time_taken_so_far += time_taken
                # print(f'time taken by paynt so far = {time_taken_so_far}\n')
            
            # if l startswith optimum, check if the value is best_val
            # if so, we terminate, otherwise we continue
            if l.startswith('optimum'):
                curr_val = float(l.split(':')[1].strip())
                if curr_val == best_val:
                    return (round(best_val, 3), current_fsc_size, round(time_taken_so_far, 2))
        
        return (last_print_opt, current_fsc_size, last_elapsed_time)

if __name__ == "__main__":
    csvoutput = "./output/outputpaynt.csv"
    output_dir = "./output/outputpaynt/"
    stats_list = []
    for filename in os.listdir(output_dir):
        if filename.startswith('.'):
            continue
        path_plus_filename = os.path.join(output_dir, filename)
        stats = [str(filename.strip("()").replace("'","")).split('.')[0]]
        stats += fetch_stats(path_plus_filename)
        stats_list.append(stats)
    
    with open(csvoutput, 'w') as csvfile:
        csvfile.write('FName, 0.2, FSC_size, Time, 0.5, FSC_size, Time, 0.8, FSC_size, time, Opt_val, FSC_size, time\n')
        for stat in stats_list:
            csvfile.write(str(stat).replace('(','').replace(')','').replace('[','').replace(']','').replace("'","")+'\n')
        
    

