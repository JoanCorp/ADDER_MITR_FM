""" Map out materials to cells to plates (plate nb and axial node) to elements

Get results for a specific position in the core

Specific to the MITR HEU core (15 plates / 16 axial nodes / no radial grouping) and MCODE results

Need remote folder path (where MCODE inputs)



build_dict_core -> use it to build the dictionary needed to use get_results (dict_core)

STEP 1 - Use regex to get a map of all the cells - element / plate / axial node (MCNP input file)



get_results -> use it to extract results once the dictionary has been built with build_dict_core

STEP 2 - Use 1 to match materials to their position in the core - element / plate / axial node



build_dict_results -> use it to build the dictionaries of the whole core and of each element for a specific result type (using get_result), which will be used by visualization scripts





DICTIONARIES DESCRIPTION



    dict_core:

        key: position (in list_pos)

        value: dict_element

    

        dict_element:

            keys: axial_node (in list_ax_node), 'element_name'

            value: dict_axial_node



            dict_axial_node:

                key: plate (in list_plate)

                value: [material, cell]

    

    dict_results_core:

        key: element (in list_elements)

        value: dict_element



        dict_element:

            key: plate (in list_plate)

            value: [result_plate]



    dict_results_element:

        key: axial_node (in list_ax_node)

        value: [result_node]

"""





import os

import re

import pickle

import pprint

import sys
import csv
import unicodedata as u

from periodictable import *

#import paramiko #used to access remote files



#used to access remote files

#host = ""

#username = ""

#password = ""



#client = paramiko.client.SSHClient()

#client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

#client.connect(host, username=username, password=password)

#sftp = client.open_sftp()



#File paths - script might need modification to access files locally instead of on a remote cluster (sftp), set them to be the mcode folder

dict_core_pkl_folder_path = '/home/eahuactz/cycle_runs/251A/MCODE/' #local

mcode_remote_folder_path = '/home/eahuactz/cycle_runs/251A/MCODE/'  #on cluster

dict_results_pkl_folder_path = '/home/eahuactz/cycle_runs/251A/MCODE/' #local






def element_flip_list(mcode_remote_folder_path, name_list):
    result = {name: False for name in name_list}  # Initialize all to False
    
    filename = mcode_remote_folder_path + 'export_0'
    
    try:
        with open(filename, 'r') as file:
            lines = file.readlines()
            
            for i, line in enumerate(lines):
                if line.startswith('name '):
                    # Extract the name after 'name '
                    parts = line.strip().split()
                    if len(parts) >= 2:
                        current_name = parts[1]
                        
                        if current_name in name_list:
                            # Check 13 lines after this line
                            target_line_index = i + 13
                            rot_target_line_index = i + 6
                            if target_line_index < len(lines):
                                target_line = lines[target_line_index]
                                rot_target_line = lines[rot_target_line_index]
                                rot_target_parts = rot_target_line.strip().split()
                                target_parts = target_line.strip().split()
                                
                                if len(target_parts) > 3:
                                 
                                    value = target_parts[3]
                                    #print("value " + str(value))
                                    if value == '7':
                                        result[current_name] = True
                                    elif value == '8':
                                        result[current_name] = False
                                if len(rot_target_parts) > 1:
                                        result[current_name] = not result[current_name]
    except FileNotFoundError:
        print(f"Error: File '{filename}' not found.")
    except Exception as e:
        print(f"An error occurred: {e}")
    
    return result    

    


def cell_adjust(cell_value, plate_num, element_name, flipped_list, clustered_plates):
    #print("mee")
    clustered_plates = True
    if clustered_plates == False:
        return cell_value
    else:
        is_flipped = flipped_list[element_name]
        #print(is_flipped)
        if plate_num == 1 or plate_num == 15:
            return cell_value
        elif plate_num == 3 or plate_num == 2 or plate_num == 14 or plate_num == 13:
            #print("ouchie")
            return cell_value/2 
        
        elif is_flipped == True:
            #print("cowe")
            if plate_num <=7:  #for some reason seem to be same
                return cell_value/4 
            return cell_value/5 
        else:
            if plate_num <=8:
                return cell_value/5 
            return cell_value/4


#Useful lists

list_pos = ['experiment', 'A2', 'B1', 'B2', 'B4', 'B5', 'B6', 'B7', 'B8', 'B9', 'C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7', 'C8', 'C9', 'C10', 'C11', 'C12', 'C13', 'C14', 'C15'] #dummy elements positions removed

list_plate = range(1, 16)

list_ax_node = range(1,17)

list_res_type = ['keff', 'blades_height', 'flux', 'power_density', 'fission_density', 'atom_inventory', 'isotope_mass', 'cell_power']

list_actinides = [88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100] # ['Ra', 'Ac', 'Th', 'Pa', 'U', 'Np', 'Pu', 'Am', 'Cm', 'Bk', 'Cf', 'Es', 'Fm']

list_elements = ['A2', 'B1', 'B2', 'B4', 'B5', 'B6', 'B7', 'B8', 'B9', 'C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7', 'C8', 'C9', 'C10', 'C11', 'C12', 'C13', 'C14', 'C15']

volume = 1.43135114939 #all cells have the same volume in the HEU model

clustered_plates = True


flipped_list = element_flip_list(mcode_remote_folder_path, list_elements)

print(flipped_list)


def build_dict_core(mcode_remote_folder_path:str, dict_core_pkl_folder_path:str):

    

    #cells/materials do not depend on the cycle -> use cycle_1

    mcnp_file_path = f'{mcode_remote_folder_path}cycle_1/tmpdir11/mc000i'

    mcnp_file = open(mcnp_file_path, 'rb')

    mcnp_read = mcnp_file.read().decode('utf-8')

    mcnp_file.close()



    # STEP 1

    reg_str_element_info = "MCODE-FM path name: (\w+).+\nc\s+Element Name: (\w+)" #captures the element position and name - 1 per element (22 matches in total)

    reg_pat_element_info = re.compile(reg_str_element_info)

    list_element_info = reg_pat_element_info.findall(mcnp_read)



    reg_str_one_plate = "\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n"

    #captures the cells and materials of a plate - 15 per element (330 matches in total)

    reg_pat_one_plate = re.compile(reg_str_one_plate)

    list_plates_info = reg_pat_one_plate.findall(mcnp_read)



    nb_elements = len(list_element_info)

    nb_plates_tot = len(list_plates_info)

    nb_plates_per_element = int(nb_plates_tot/nb_elements)

    nb_axial_nodes = len(list_plates_info[0])



    dict_core = {}

    for element in range(nb_elements):

        element_pos = list_element_info[element][0]

        element_name = list_element_info[element][1]

        dict_element = {}

        dict_element['element_name'] = element_name

        for axial_node in range(nb_axial_nodes):

            dict_axial_node = {}

            for plate in range(nb_plates_per_element):

                cell = int(list_plates_info[element*nb_plates_per_element+plate][axial_node].split()[0])

                material = list_plates_info[element*nb_plates_per_element+plate][axial_node].split()[1]

                dict_axial_node[plate+1] = [f"m{material}", cell]

            dict_element[axial_node+1] = dict_axial_node

        dict_core[element_pos] = dict_element



    dict_core_pkl_file = open(f"{dict_core_pkl_folder_path}/dict_core.pkl", 'wb')

    pickle.dump(dict_core, dict_core_pkl_file)

    dict_core_pkl_file.close()

    print("core built")

    return f"{dict_core_pkl_folder_path}/dict_core.pkl"





def get_result(mcode_remote_folder_path:str, dict_core_pkl_path:str, cycle:int, step:int, res_type:str, position='', plate=0, axial_node=0, isotope='', cycle_prev=-1, step_prev=-1): 

    #For a full power cycle (only cycle 1): step: 0 (day 0), 1 (day 1), 2 (day 3), 3 (day 40 or EOC) or 4 (EOC)


    #print("cyclePrev" + str(cycle_prev))
    #print("stepPrev " + str(step_prev))

    '''List of result_types (res_type):\n

        keff (+/- sigma)\n

        blades_height [cm]\n

        flux [n/(cm2.s)]\n

        atom_inventory [at]\n

        power_density [MW/cm3]\n

        fission_density [fis/cm3]\n

       If the position is given for an in-core experiment, the results will be evaluated in the experimental sample (material 5001).\n

       For atom_inventory, the isotope of interest need to be specified ('ZZAAA').\n

       Power_density and fission_density are not available for the very first step of the calculation.

        '''



    if res_type not in list_res_type:

        raise ValueError('Wrong result type')

    elif res_type != 'keff' and res_type != 'blades_height' and position not in list_pos:

        raise ValueError('Wrong position')

    elif res_type != 'keff' and res_type != 'blades_height' and position != 'experiment' and plate not in list_plate:

        raise ValueError('Wrong plate')

    elif res_type != 'keff' and res_type != 'blades_height' and position != 'experiment' and axial_node not in list_ax_node:

        raise ValueError('Wrong axial node')

    elif res_type == 'atom_inventory' and isotope == '':

        raise ValueError('Specify isotope')



    dict_core_pkl_file = open(dict_core_pkl_path, 'rb')

    dict_core = pickle.load(dict_core_pkl_file)

    dict_core_pkl_file.close()





    # STEP 2   

    # keff

    if res_type == 'keff':

        correct_step = False

        prev_line_empty = False

        curr_step = -1

        output_file = open(f'{mcode_remote_folder_path}cycle_{cycle}/output_file','r')

        line = output_file.readline()

        line = output_file.readline() #skip first line (step 0 twice)

        line_comp = line.split()

        while True:

            if len(line_comp) == 0 and prev_line_empty == True:

                output_file.close()

                return float(keff), float(std_dev)

            if len(line_comp) > 0:

                prev_line_empty = False

            if len(line_comp) == 0:

                prev_line_empty = True

            if len(line_comp) > 0 and line_comp[0] == 'mcnpFile:':

                curr_step = int(line_comp[1][4])

                if correct_step == True: #changed from correct to incorrect step

                    output_file.close()

                    return float(keff), float(std_dev)

                if correct_step == False and curr_step == step: #entered correct step

                    correct_step = True

            if len(line_comp) > 0 and line_comp[0][0] == 'i':

                keff = line_comp[5]

                std_dev = line_comp[7]

            line = output_file.readline()

            line_comp = line.split()

        

    # Blades_height

    if res_type == 'blades_height':

        correct_step = False

        prev_line_empty = False

        curr_step = -1

        output_file = open(f'{mcode_remote_folder_path}cycle_{cycle}/output_file','r')

        line = output_file.readline()

        line = output_file.readline() #skip first line

        line_comp = line.split()

        while True:

            if len(line_comp) == 0 and prev_line_empty == True:

                output_file.close()

                return float(blades_height)

            if len(line_comp) > 0:

                prev_line_empty = False

            if len(line_comp) == 0:

                prev_line_empty = True

            if len(line_comp) > 0 and line_comp[0] == 'mcnpFile:':

                curr_step = int(line_comp[1][4])

                if correct_step == True: #changed from correct to incorrect step

                    output_file.close()

                    return float(blades_height)

                if correct_step == False and curr_step == step: #entered correct step

                    correct_step = True

            if len(line_comp) > 0 and line_comp[0][0] == 'i':

                blades_height = line_comp[1].split("=")[1]

            line = output_file.readline()

            line_comp = line.split()



    # Find material of interest

    if position == 'experiment': #in-core experiment sample

        material = 5001

    else:

        cell = dict_core[position][axial_node][plate][1]

        material = dict_core[position][axial_node][plate][0]

        if step < 10:

            pch_file_path = f"{mcode_remote_folder_path}cycle_{cycle}/tmpdir11/{material}_00{step}.PCH"

        else:

           pch_file_path = f"{mcode_remote_folder_path}cycle_{cycle}/tmpdir11/{material}_0{step}.PCH" 

        pch_file = open(pch_file_path, 'rb')



    # Flux

    if res_type == 'flux':

        #print("cows")

        line = pch_file.readline().decode('utf-8')
        #print(line)

        line_comp = line.split()

        #print(line_comp)
        i = 0
        while True:
        #while i < 100:
            #print(line_comp[0])
            if len(line_comp) > 0 and line_comp[0] == '0':

                #print("bees")
                flux = float(line_comp[2])

                pch_file.close()

                return flux

            line = pch_file.readline().decode('utf-8')

            line_comp = line.split()
            i = i + 1


    # Atom inventory

    if res_type == 'atom_inventory':

        pch_read = pch_file.read().decode('utf-8')

        pch_file.close()

        list_atom_inventory_tot = []

        reg_str_atom_inventory = f"{isotope}0\s+(\d.\d+E(?:-|\+)\d+)" #only ground state, change 0 to \d to also capture excited state

        reg_pat_atom_inventory = re.compile(reg_str_atom_inventory)

        list_atom_inventory = reg_pat_atom_inventory.findall(pch_read)

        for value in list_atom_inventory:
            
            corr_value = cell_adjust(float(value), plate, position, flipped_list, clustered_plates)

            list_atom_inventory_tot.append(float(corr_value))

        tot_atoms = sum(list_atom_inventory_tot)*(6.02214076e23)
        

        return tot_atoms

    if res_type == 'isotope_mass':

        pch_read = pch_file.read().decode('utf-8')

        pch_file.close()

        list_atom_inventory_tot = []

        reg_str_atom_inventory = f"{isotope}0\s+(\d.\d+E(?:-|\+)\d+)" #only ground state, change 0 to \d to also capture excited state

        reg_pat_atom_inventory = re.compile(reg_str_atom_inventory)

        list_atom_inventory = reg_pat_atom_inventory.findall(pch_read)

        for value in list_atom_inventory:
            
            corr_value = cell_adjust(float(value), plate, position, flipped_list, clustered_plates)

            list_atom_inventory_tot.append(float(corr_value))

        num_mols = sum(list_atom_inventory_tot)
        
        isotope_name = isotope[-3:]
        
        element_num = int(isotope.replace(isotope_name, ''))
        
        element_name = str(elements[element_num])
        
        search_label = isotope_name + '-' + element_name

        my_isotope = elements.isotope(search_label)
        
        molar_mass = my_isotope.mass
        
        iso_mass = molar_mass*num_mols
        

        return iso_mass

    if step == 0 and cycle == 1:

        raise ValueError('Power_density and fission_density unavailable for the very first step of the calculation.')

    elif step == 0:  #if multiple cycles in the MCODE calculation

        raise ValueError('Power_density and fission_density unavailable for the first step of the cycle -> go to the last step of the previous cycle.')    

    #step_prev = int(step - 1) #commented out for fission density

    if step_prev < 10:
        #print(cycle_prev)
        #print(step_prev)
        pch_prev_file_path = f"{mcode_remote_folder_path}cycle_{cycle_prev}/tmpdir11/{material}_00{step_prev}.PCH"

    else:

        pch_prev_file_path = f"{mcode_remote_folder_path}cycle_{cycle_prev}/tmpdir11/{material}_0{step_prev}.PCH"

    pch_prev_file = open(pch_prev_file_path, 'rb')

    pch_prev_read = pch_prev_file.read().decode('utf-8')

    pch_prev_file.close()

    list_atom_inventory_prev_tot = []

    for atomic_number in list_actinides:

        reg_str_atom_inventory = f"{atomic_number}\d\d\d0\s+(\d.\d+E(?:-|\+)\d+)" #only ground state, change 0 to \d to also capture excited state

        reg_pat_atom_inventory = re.compile(reg_str_atom_inventory)

        list_atom_inventory = reg_pat_atom_inventory.findall(pch_prev_read)

        for value in list_atom_inventory:
            
            corr_value = cell_adjust(float(value), plate, position, flipped_list, clustered_plates)

            list_atom_inventory_prev_tot.append(float(corr_value))

    tot_atoms_prev = sum(list_atom_inventory_prev_tot)*(6.02214076e23)



    if step < 10:

        pch_curr_file_path = f"{mcode_remote_folder_path}cycle_{cycle}/tmpdir11/{material}_00{step}.PCH"

    else:

        pch_curr_file_path = f"{mcode_remote_folder_path}cycle_{cycle}/tmpdir11/{material}_0{step}.PCH"

    pch_curr_file = open(pch_curr_file_path, 'rb')

    pch_curr_read = pch_curr_file.read().decode('utf-8')

    pch_curr_file.close()

    list_atom_inventory_curr_tot = []

    for atomic_number in list_actinides:

        reg_str_atom_inventory = f"{atomic_number}\d\d\d0\s+(\d.\d+E(?:-|\+)\d+)" #only ground state, change 0 to \d to also capture excited state

        reg_pat_atom_inventory = re.compile(reg_str_atom_inventory) 

        list_atom_inventory = reg_pat_atom_inventory.findall(pch_curr_read)

        for value in list_atom_inventory:
            
            corr_value = cell_adjust(float(value), plate, position, flipped_list, clustered_plates)

            list_atom_inventory_curr_tot.append(float(corr_value))

    tot_atoms_curr = sum(list_atom_inventory_curr_tot)*(6.02214076e23)

    fissions = tot_atoms_prev - tot_atoms_curr

    

    # Power density

    #specific to a modified version of subs.py (increase number of steps for low power cycles)

    if res_type == 'power_density':

        if fissions == 0:

            return 0

        else:

            export_file_path = f"{mcode_remote_folder_path}/export_0"

            export_file = open(export_file_path, 'r')

            line = export_file.readline()

            line_comp = line.split()

            while True:

                if len(line_comp) > 0 and line_comp[0] == 'time':

                    list_timesteps = line_comp[1:]

                    time_cycle_curr = float(list_timesteps[cycle - 1])

                    if cycle == 1:

                        time_cycle_prev = 0

                    else:

                        time_cycle_prev = float(list_timesteps[cycle - 2])

                    delta_t = time_cycle_curr - time_cycle_prev

                    break

                line = export_file.readline()

                line_comp = line.split()

            export_file.close()

            if delta_t <= 1: #low power - 30 min substep

                time = 1800.

            else:

                if step == 1: #day 1

                    time = 1*86400.

                elif step == 2: #day 3

                    time = 2*86400.

                else:

                    if delta_t < 40: #EOC

                        time = (delta_t - 3)*86400.

                    else:

                        if step == 3: #day 40

                            time = 37*86400.

                        else: #EOC

                            time = (delta_t - 40)*86400.

            q_recoverable = 201.70 #hardcoded in this script for the current version of the core - does not depend on the cycle or the in-core experiment

            power = (fissions * ((q_recoverable * 1.6021766208e-13)/1e6)) / time

            power_density = power/volume

            return power_density

    if res_type == 'cell_power':

        if fissions == 0:

            return 0

        else:

            export_file_path = f"{mcode_remote_folder_path}/export_0"

            export_file = open(export_file_path, 'r')

            line = export_file.readline()

            line_comp = line.split()

            while True:

                if len(line_comp) > 0 and line_comp[0] == 'time':

                    list_timesteps = line_comp[1:]

                    time_cycle_curr = float(list_timesteps[cycle - 1])

                    if cycle == 1:

                        time_cycle_prev = 0

                    else:

                        time_cycle_prev = float(list_timesteps[cycle - 2])

                    delta_t = time_cycle_curr - time_cycle_prev

                    break

                line = export_file.readline()

                line_comp = line.split()

            export_file.close()

            if delta_t <= 1: #low power - 30 min substep

                time = 1800.

            else:

                if step == 1: #day 1

                    time = 1*86400.

                elif step == 2: #day 3

                    time = 2*86400.

                else:

                    if delta_t < 40: #EOC

                        time = (delta_t - 3)*86400.

                    else:

                        if step == 3: #day 40

                            time = 37*86400.

                        else: #EOC

                            time = (delta_t - 40)*86400.

            q_recoverable = 201.70 #hardcoded in this script for the current version of the core - does not depend on the cycle or the in-core experiment

            power = (fissions * ((q_recoverable * 1.6021766208e-13)/1e6)) / time

           

            return power   

    # Fission density

    if res_type == 'fission_density':

        fission_density = fissions/volume

        return fission_density



# dict_core_pkl_path = build_dict_core(mcode_remote_folder_path=mcode_remote_folder_path, dict_core_pkl_folder_path=dict_core_pkl_folder_path)

# print(get_result(mcode_remote_folder_path=mcode_remote_folder_path, dict_core_pkl_path=dict_core_pkl_path, cycle=1, step=4, res_type='atom_inventory', isotope='54135', position='B4', plate=8, axial_node=10))





def build_dict_results(mcode_remote_folder_path:str, dict_core_pkl_folder_path:str, dict_results_pkl_folder_path:str, cycle:int, step:int, res_type:str, isotope='', cycle_prev=-1, step_prev=-1):



    if res_type not in list_res_type:

        raise ValueError('Wrong result type')

    if res_type == 'keff' or res_type == 'blades_height':

        raise ValueError('Wrong result type (global)')

    if res_type == 'atom_inventory' and isotope == '':

        raise ValueError('Specify isotope')

        

    dict_core_pkl_path = build_dict_core(mcode_remote_folder_path=mcode_remote_folder_path, dict_core_pkl_folder_path=dict_core_pkl_folder_path)

    #if res_type == 'atom_inventory':

        #os.makedirs(f"{dict_results_pkl_folder_path}/dict_results_{res_type}_{isotope}_cycle_{cycle}_step_{step}/", exist_ok=True)

    #else:

        #os.makedirs(f"{dict_results_pkl_folder_path}/dict_results_{res_type}_cycle_{cycle}_step_{step}/", exist_ok=True)



    dict_results_base = {}

    dict_results_core = {}

    for element in list_elements:

        print(f"element {element}")

        dict_element = {}

        dict_element_avg = {}

        for plate in list_plate:

            dict_plate = {}

            result_plate = 0

            for axial_node in list_ax_node:

                value = get_result(mcode_remote_folder_path=mcode_remote_folder_path, dict_core_pkl_path=dict_core_pkl_path, cycle=cycle, step=step, res_type=res_type, position=element, plate=plate, axial_node=axial_node, isotope=isotope, cycle_prev=cycle_prev, step_prev=step_prev)

                result_plate = result_plate + value

                dict_plate[axial_node] = value

            if res_type != 'atom_inventory' and res_type != 'isotope_mass':

                result_plate = result_plate/16

            dict_element[plate] = dict_plate

            dict_element_avg[plate] = result_plate

        dict_results_base[element] = dict_element

        dict_results_core[element] = dict_element_avg



        dict_results_element = {}

        for axial_node in list_ax_node:

            result_ax_node = 0

            for plate in list_plate:

                value = get_result(mcode_remote_folder_path=mcode_remote_folder_path, dict_core_pkl_path=dict_core_pkl_path, cycle=cycle, step=step, res_type=res_type, position=element, plate=plate, axial_node=axial_node, isotope=isotope, cycle_prev=cycle_prev, step_prev=step_prev)

                result_ax_node = result_ax_node + value

            if res_type != 'atom_inventory' and res_type != 'isotope_mass':

                result_ax_node = result_ax_node/15

            dict_results_element[axial_node] = result_ax_node

        if res_type == 'atom_inventory' or res_type == 'isotope_mass':

            dict_results_element_pkl_path = f"{dict_results_pkl_folder_path}/dict_results_{res_type}_{isotope}_cycle_{cycle}_step_{step}/dict_results_{element}.pkl"

        else:

            dict_results_element_pkl_path = f"{dict_results_pkl_folder_path}/dict_results_{res_type}_cycle_{cycle}_step_{step}/dict_results_{element}.pkl"

        #dict_results_element_pkl_file = open(dict_results_element_pkl_path, 'wb')

        #pickle.dump(dict_results_element, dict_results_element_pkl_file)

        #dict_results_element_pkl_file.close()



    if res_type == 'atom_inventory' or res_type == 'isotope_mass':

        dict_results_base_pkl_path = f"{dict_results_pkl_folder_path}/dict_results_base_cycle_{cycle}_step_{step}.pkl"

        dict_results_core_pkl_path = f"{dict_results_pkl_folder_path}/dict_results_{res_type}_{isotope}_cycle_{cycle}_step_{step}/dict_results_core.pkl"

    else:

        dict_results_base_pkl_path = f"{dict_results_pkl_folder_path}/dict_results_base_cycle_{cycle}_step_{step}.pkl"

        dict_results_core_pkl_path = f"{dict_results_pkl_folder_path}/dict_results_{res_type}_cycle_{cycle}_step_{step}/dict_results_core.pkl"

    dict_results_base_pkl_file = open(dict_results_base_pkl_path, 'wb')

    pickle.dump(dict_results_base, dict_results_base_pkl_file)

    dict_results_base_pkl_file.close()

    #dict_results_core_pkl_file = open(dict_results_core_pkl_path, 'wb')

    #pickle.dump(dict_results_core, dict_results_core_pkl_file)

    #dict_results_core_pkl_file.close()



    #return dict_results_base_pkl_path, dict_results_core_pkl_path

    return dict_results_base_pkl_path



#build_dict_results(mcode_remote_folder_path=mcode_remote_folder_path, dict_core_pkl_folder_path=dict_core_pkl_folder_path, dict_results_pkl_folder_path=dict_results_pkl_folder_path,

#                   cycle=2, step=2, cycle_prev=1, step_prev=0, res_type='isotope_mass', isotope='54135')  


def timestep_iterate(mcode_remote_folder_path, res_type, isotope, num_cases):
    resultsfolder = mcode_remote_folder_path + 'results_' + res_type + '_' + isotope
    os.makedirs(resultsfolder, exist_ok=True)
    for i in range(num_cases):
        #modify this behavior for non-xenon decay things or single cycle with > 40 days
        if i <=1 :
            curr_cycle = 1
            curr_step = i
            
            prev_cycle = 1
            prev_step = i -1
        elif i <=4:
            curr_cycle = 2 
            curr_step = i - 1
            prev_cycle = 2 
            prev_step = i - 2 
        else:
            curr_cycle = 3
            curr_step = i - 4
            prev_cycle = 3
            prev_step = i - 5
        if res_type == 'power_density' or res_type == 'fission_density' or res_type == 'cell_power': #set step and cycle prev to 1 to get cumulative fission density
            if i != 0:
                print(i)
                print(curr_cycle)
                print(curr_step)
                build_dict_results(mcode_remote_folder_path=mcode_remote_folder_path, dict_core_pkl_folder_path=resultsfolder, dict_results_pkl_folder_path=resultsfolder, cycle=curr_cycle, step=curr_step, cycle_prev=1, step_prev=0, res_type=res_type, isotope=isotope)
        else:
            build_dict_results(mcode_remote_folder_path=mcode_remote_folder_path, dict_core_pkl_folder_path=resultsfolder, dict_results_pkl_folder_path=resultsfolder, cycle=curr_cycle, step=curr_step, cycle_prev=prev_cycle, step_prev=prev_step, res_type=res_type, isotope=isotope)


timestep_iterate(mcode_remote_folder_path, 'fission_density', '62149', 4)


# METHOD TO GET CELL VOLUME (same volume for all cells in the HEU model) - not used in this script

#

# input_file_path = f"{mcode_remote_folder_path}/cycle_{cycle}/input"

# input_file = sftp.file(input_file_path, 'r')

# input_read = input_file .read().decode('utf-8')

# input_file.close()

# reg_str_volume_tot = f"{material.split('m')[1]}\s+(\d+.\d+)\s+pwrue.lib"

# volume_info = re.compile(reg_str_volume_tot)

# list_volume_info = volume_info.findall(input_read)

# volume = float(list_volume_info[0])

