import pickle
import sys


dict_core_file_path = "243A_dict_core.pkl"
mctal_file_path = "243A_xefree_actual/mctal"
cycle_power = 5.7*10**6
output_file_path = "243A_xefree_actual/power_dict.txt"
error_file_path = "243A_xefree_actual/adder_error_dict.txt"

TRANSLATE = {"A1": "101", "A2": "102", "A3": "103", "B1": "104", "B2": "105",
             "B3": "106", "B4": "107", "B5": "108", "B6": "109", "B7": "110",
             "B8": "111", "B9": "112", "C1": "113", "C2": "114", "C3": "115",
             "C4": "116", "C5": "117", "C6": "118", "C7": "119", "C8": "120",
             "C9": "121", "C10": "122", "C11": "123", "C12": "124",
             "C13": "125", "C14": "126", "C15": "127", "N": "100"}

TRANSLATE_REVERSE = {v: k for k, v in TRANSLATE.items()}


def create_empty_fission_rate_dict(dict_core_file_path):
    """
    Create a new dictionary with the same structure as dict_core but with 0 values.
    
    Args:

        dict_core_file_path (str): Path to the dict_core pickle file

    """
    
    # Load the dict_core file
    with open(dict_core_file_path, "rb") as f:
        dict_core = pickle.load(f)
    
    # Create new dictionary with same structure but 0 values
    new_dict = {}
    
    for element, element_data in dict_core.items():
        new_dict[element] = {}
        
        for axial_node, axial_data in element_data.items():
            # Skip 'element_name' keys
            if axial_node == 'element_name':
                continue
                
            new_dict[element][axial_node] = {}
            
            for plate, values in axial_data.items():
                # Replace the [material, cell] list with 0
                new_dict[element][axial_node][plate] = 0
    
    # Save the new dictionary
    return new_dict

def read_mctal_file(mctal_file_path):
    fission_rate_dict = create_empty_fission_rate_dict(dict_core_file_path)
    error_dict = create_empty_fission_rate_dict(dict_core_file_path)
    with open(mctal_file_path, 'r') as file:
        while True:
            line = file.readline()
            if line == "": break
            words = line.split()
            if words[0] == "tally":
                #print(words)
                location = file.readline().split()[0]
                #if location is not in TRANSLATE_REVERSE, break
                if location not in TRANSLATE_REVERSE:
                    break
                element = TRANSLATE_REVERSE[location]
                #print(location,element)
                while words[0] != "vals":
                    words = file.readline().split()
                    #print(words)
                tallyList = []
                REList = []
                words = file.readline().split()
                #print(words)
                while words[0] != "tfc":
                    for j in range(0,len(words),2):
                        tallyList.append(eval(words[j]))
                        REList.append(eval(words[j+1]))
                    words = file.readline().split()
                #print(len(tallyList))
                #put the tallyList values in the fission_rate_dict
                #iterate through the fission_rate_dict and add the tallyList values to the fission_rate_dict
                index = 0
                for axial in sorted(fission_rate_dict[element]):
                    for plate in sorted(fission_rate_dict[element][axial]):
                        fission_rate_dict[element][axial][plate] = tallyList[index]
                        error_dict[element][axial][plate] = REList[index]
                        index += 241
    return fission_rate_dict, error_dict

def get_adjust_factor(fission_rate_dict, cycle_power):
    #get the total fission rate from the fission_rate_dict
    total_fission_rate = 0
    for element in fission_rate_dict:
        for axial in fission_rate_dict[element]:
            for plate in fission_rate_dict[element][axial]:
                total_fission_rate += fission_rate_dict[element][axial][plate]
    #calculate the adjust factor
    adjust_factor = cycle_power / total_fission_rate
    return adjust_factor

def make_power_dict(fission_rate_dict, adjust_factor):
    power_dict = {}
    for element in fission_rate_dict:
        power_dict[element] = {}
        for axial in fission_rate_dict[element]:
            power_dict[element][axial] = {}
            for plate in fission_rate_dict[element][axial]:
                power_dict[element][axial][plate] = fission_rate_dict[element][axial][plate] * adjust_factor
    return power_dict

def write_power_dict(power_dict, output_file_path):
    # Write text file in original dictionary form
    with open(output_file_path, 'w') as file:
        file.write(str(power_dict))
    
    # Write pickle file
    pkl_output_path = output_file_path.replace('.txt', '.pkl')
    with open(pkl_output_path, 'wb') as file:
        pickle.dump(power_dict, file)



def main():
    fission_rate_dict, error_dict = read_mctal_file(mctal_file_path)
    #fission_rate_dict = create_empty_fission_rate_dict(dict_core_file_path)
    #print(fission_rate_dict)
    adjust_factor = get_adjust_factor(fission_rate_dict, cycle_power)
    power_dict = make_power_dict(fission_rate_dict, adjust_factor)
    #print(power_dict)
    write_power_dict(power_dict, output_file_path)
    write_power_dict(error_dict, error_file_path)

if __name__ == "__main__":
    main()
                
