


""" Map out ADDER materials to cells to plates (plate nb and axial node) to elements

Get results for a specific position in the core

Specific to the MITR HEU core (15 plates / 16 axial nodes) and ADDER results

Need ADDER output file (.h5), MCNP input file and adder.log file



build_dict_core -> use it to build the two dictionaries needed to use get_results (dict_mat_cell and dict_core)

STEP 1 - Get ADDER materials and their cell for cloned ones (ADDER output file)

STEP 2 - For first materials, find the corresponding cell with first regex match (MCNP input file)

STEP 3 - Use regex to get a map of all the cells - element / plate / axial node (MCNP input file)



get_results -> use it to extract results once the two dictionaries have been built with build_dict

STEP 4 - Use 2 and 3 to match materials to their position in the core - element / plate / axial node



build_dict_results -> use it to build the dictionaries of the whole core and of each element for a specific result type (using get_result), which will be used by visualization scripts





DICTIONARIES DESCRIPTION



    dict_mat_cell:

        key: cell

        value: material



    dict_core:

        key: position (in list_pos)

        value: dict_element



        dict_element:

            keys: axial_node (in list_ax_node), 'element_name'

            value: dict_axial_node



            dict_axial_node:

                key: plate (in list_plate)

                value: [material, cell]



    dict_results_base:

        key: element (in list_elements)

        value: dict_element



        dict_element:

            key: plate (in list_plate)

            value: dict_plate



            dict_plate:

                key: axial_node (in list_ax_node)

                value: value



    dict_results_core:

        key: element (in list_elements)

        value: dict_element_avg



        dict_element_avg:

            key: plate (in list_plate)

            value: result_plate



    dict_results_element:

        key: axial_node (in list_ax_node)s

        value: result_ax_node

"""
import sys
import os
sys.path.append('/home/eahuactz/adder/adder')
#import depletionlibrary
from depletionlibrary import *


from collections import OrderedDict
from copy import deepcopy
import math
import numpy as np
import scipy.sparse as sp


import h5py

import re

import pickle

import pprint


from periodictable import *



depleteLib = DepletionLibrary.from_hdf5('/home/eahuactz/adder/scripts/origen_lib.h5', 'PWRUE')

#File paths

isotope_library = '/home/eahuactz/scripts/isotope_lib.csv'

adder_file_path = '/home/eahuactz/cycle_runs/244/ADDER/CRAM_P/results_cram_p_244.h5' #.h5 file path

adder_folder_path = '/home/eahuactz/cycle_runs/244/ADDER_fixed/' #file path for all adder runs

adder_subfolders = ['CRAM_P', 'CRAM_PC'] #names of adder run subfolders

#adder_subfolders = ['CRAM_P_01237', 'CRAM_PC_01237']

#h5_names = ['results_cram_p_240.h5', 'results_cram_pc_240.h5']

h5_names = ['results_cram_p_244.h5', 'results_cram_pc_244.h5'] #names of h5 results files, change manually

mcnp_file_path = '/home/eahuactz/cycle_runs/244/ADDER_fixed/244_ADDER' #mcnp input file path

log_file_path = '/home/eahuactz/cycle_runs/240/ADDER/CRAM_P/adder.log' #adder.log file path

dict_core_pkl_folder_path = '/home/eahuactz/cycle_runs/240/ADDER/CRAM_P' #where to put core pickle - note for iterator will be built from folder path and subfolders

dict_results_pkl_folder_path = '/home/eahuactz/cycle_runs/240/ADDER/CRAM_P' #where to put output pickle -note for iterator will be built from folder path and subfolders



#Useful lists

list_pos = ['experiment', 'A2', 'B1', 'B2', 'B4', 'B5', 'B6', 'B7', 'B8',

            'B9', 'C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7', 'C8', 'C9', 'C10', 'C11', 'C12', 'C13', 'C14', 'C15'] #dummy elements positions removed

list_elements = ['A2', 'B1', 'B2', 'B4', 'B5', 'B6', 'B7', 'B8', 'B9', 'C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7', 'C8', 'C9', 'C10', 'C11', 'C12', 'C13', 'C14', 'C15']

list_plate = range(1, 16)

list_ax_node = range(1,17)

list_res_type = ['keff', 'blades_height', 'flux', 'power_density', 'power_rxn', 'fission_density', 'atom_inventory', 'isotope_mass', 'cell_power']

list_actinides = ['Ra', 'Ac', 'Th', 'Pa', 'U', 'Np', 'Pu', 'Am', 'Cm', 'Bk', 'Cf', 'Es', 'Fm']

volume = 1.43135114939 #all cells have the same volume in the HEU model





def build_dict_core(adder_file_path:str, mcnp_file_path:str, dict_core_pkl_folder_path:str):



    mcnp_file = open(mcnp_file_path, 'r')

    mcnp_read = mcnp_file.read()

    mcnp_file.close()



    with h5py.File(adder_file_path, 'r') as adder_file:



        # STEP 1 - stick to case 1 / operation 1 / step 1 to map materials and cells

        try:

            path_mat = adder_file['case_1/operation_1/step_1/materials']

        except KeyError:

            path_mat = adder_file['case_2/operation_1/step_1/materials']

        dict_mat_cell = {}

        list_mat_undef = []

        for mat in path_mat:

            if '_reg_' in mat:

                material = mat.split('_reg_')[0]

                cell = int(mat.split('_reg_')[1])

                dict_mat_cell[cell] = f"m{material}"

            else: #cell to get in the MCNP input file

                material = mat

                list_mat_undef.append(material)



        # STEP 2

        list_mat_not_used = []

        for material in list_mat_undef:

            reg_str = f"\n(\d+)\s+{material}\s+-?\d+"

            reg_pat = re.compile(reg_str)

            cells = reg_pat.findall(mcnp_read)

            if len(cells) == 0:

                list_mat_not_used.append(material)

            for cell_str in cells:

                cell_int = int(cell_str)

                if cell_int in dict_mat_cell.keys(): #cell already attributed to this material

                    continue

                else:

                    dict_mat_cell[cell_int] = f"m{material}_0" #_0 to mark which material was not cloned in the ADDER file

        print(f"{len(path_mat)} materials in the ADDER file")

        print(f"{len(dict_mat_cell)} materials used in the model")

        print(f"{len(list_mat_not_used)} materials not used in the model: {list_mat_not_used}")



        # STEP 3

        reg_str_element_info = "MCODE-FM path name: (\w+).+\nc\s+Element Name: (\w+)" #captures the element position and name - 1 per element (22 matches in total)

        reg_pat_element_info = re.compile(reg_str_element_info)

        list_element_info = reg_pat_element_info.findall(mcnp_read)



        reg_str_one_plate = "\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n(\d+\s+\d+).+\n\s\s\s\s\s\s\s.+\n"

        #captures the cells and materials of a plate (16 axial nodes) - 15 per element (330 matches in total)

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



        dict_mat_cell_pkl_file = open(f"{dict_core_pkl_folder_path}/dict_mat_cell.pkl", 'wb')

        pickle.dump(dict_mat_cell, dict_mat_cell_pkl_file)

        dict_mat_cell_pkl_file.close()



        dict_core_pkl_file = open(f"{dict_core_pkl_folder_path}/dict_core.pkl", 'wb')

        pickle.dump(dict_core, dict_core_pkl_file)

        dict_core_pkl_file.close()



        return f"{dict_core_pkl_folder_path}/dict_mat_cell.pkl", f"{dict_core_pkl_folder_path}/dict_core.pkl"





def get_result(adder_file_path:str, dict_mat_cell_pkl_path:str, dict_core_pkl_path:str, case_curr:int, operation_curr:int, step_curr:int, res_type:str, position='',

               plate=0, axial_node=0, isotope='', case_prev=0, operation_prev=0, step_prev=0):

    '''List of result_types (res_type):\n

        keff (+/- sigma)\n

        blades_height [cm]\n

        flux [n/(cm2.s)]\n

        atom_inventory [at]\n

        power_density [MW/cm3]\n

        fission_density [fis/cm3]\n

       If the position is given for an in-core experiment, the results will be evaluated in the experimental sample (material 5001).\n

       For atom_inventory, the isotope of interest need to be specified ('XAAA').\n
       
       Same for isotope_mass

       For power_density and fission_density, case_prev / operation_prev / step_prev are needed to retrieve the previous actinides (not available for very first step of the calculation).\n

        '''


    #print(isotope)
    if res_type not in list_res_type:

        raise ValueError('Wrong result type')

    elif res_type != 'keff' and res_type != 'blades_height' and position not in list_pos:

        raise ValueError('Wrong position')

    elif res_type != 'keff' and res_type != 'blades_height' and position != 'experiment' and plate not in list_plate:

        raise ValueError('Wrong plate')

    elif res_type != 'keff' and res_type != 'blades_height' and position != 'experiment' and axial_node not in list_ax_node:

        raise ValueError('Wrong axial node')

    elif (res_type == 'atom_inventory' or res_type == 'isotope_mass') and isotope == '':

        raise ValueError('Specify isotope')



    dict_mat_cell_pkl_file = open(dict_mat_cell_pkl_path, 'rb')

    dict_mat_cell = pickle.load(dict_mat_cell_pkl_file)

    dict_mat_cell_pkl_file.close()



    dict_core_pkl_file = open(dict_core_pkl_path, 'rb')

    dict_core = pickle.load(dict_core_pkl_file)

    dict_core_pkl_file.close()



    with h5py.File(adder_file_path, 'r') as adder_file:



        # STEP 4

        # keff

        if res_type == 'keff':

            #requires adder.log file to get the correct standard deviation (bug in the .h5 file)

            log_file = open(log_file_path, 'r')

            log_read = log_file.read()

            log_file.close()

            reg_str_keff = "k-effective\sof\s(\d.\d+)\+/-(\d.\d+)"

            reg_pat_keff = re.compile(reg_str_keff)

            list_keff_std_dev = reg_pat_keff.findall(log_read)

            keff = list_keff_std_dev[int(case_curr-1)][0]

            std_dev = list_keff_std_dev[int(case_curr-1)][1]

            return keff, std_dev



        # blades_height

        if res_type == 'blades_height':

            blades_height = adder_file[f'case_{case_curr}/operation_{operation_curr}/step_{step_curr}/control_groups/control_blades/'].attrs['displacement']

            return blades_height



        #Find ADDER material of interest

        if position == 'experiment': #in-core experiment sample

            mat_ADDER = 5001

        else:

            cell = dict_core[position][axial_node][plate][1]

            material = dict_mat_cell[cell]

            if "_0" in material:

                mat_ADDER = f"{material.split('_0')[0].split('m')[1]}"

            else:

                mat_ADDER = f"{material.split('m')[1]}_reg_{cell}"



        # Flux

        if res_type == 'flux':

            flux = adder_file[f'case_{case_curr}/operation_{operation_curr}/step_{step_curr}/materials/{mat_ADDER}']['flux'][0][0] #1-group flux

            return flux



        #Data needed for atom inventory / power density / fission density

        density_curr = adder_file[f'case_{case_curr}/operation_{operation_curr}/step_{step_curr}/materials/{mat_ADDER}']['density'][0] #at/(b.cm)

        atom_tot_curr = (volume*density_curr)/(1e-24) #at

        list_isotopes_curr = adder_file[f'case_{case_curr}/operation_{operation_curr}/step_{step_curr}/materials/{mat_ADDER}']['iso_data'][0]

        isolist = [row[0].decode() for row in list_isotopes_curr]

        nb_isotopes_curr = len(list_isotopes_curr)

        list_frac_curr = adder_file[f'case_{case_curr}/operation_{operation_curr}/step_{step_curr}/materials/{mat_ADDER}']['atom_fractions'][0]

        concentration_curr = [x * density_curr for x in list_frac_curr]

        multigroup_flux = adder_file[f'case_{case_curr}/operation_{operation_curr}/step_{step_curr}/materials/{mat_ADDER}']['flux'][0] 

        kitten = adder_file[f'case_{case_curr}/operation_{operation_curr}/step_{step_curr}/materials/{mat_ADDER}']['iso_data']

        #print(kitten)
        #print(multigroup_flux[0])
        #print(multigroup_flux[0][0])
        # Atom inventory

        if res_type == 'atom_inventory':

            i = 0

            while i<nb_isotopes_curr:

                if list_isotopes_curr[i][0].decode() == isotope: #does not take into account isotopes in excited states

                    index = i

                    break

                i = i + 1

            if i == nb_isotopes_curr:

                #raise ValueError('Isotope not present in the cell')
                return 0

            isotope_frac = list_frac_curr[index] #at fraction

            atom_nb = isotope_frac*atom_tot_curr

            return atom_nb


        # Isotope mass
        if res_type == 'isotope_mass':

            i = 0

            while i<nb_isotopes_curr:

                if list_isotopes_curr[i][0].decode() == isotope: #does not take into account isotopes in excited states

                    index = i

                    break

                i = i + 1

            if i == nb_isotopes_curr:

                #raise ValueError('Isotope not present in the cell')
                return 0

            isotope_frac = list_frac_curr[index] #at fraction

            atom_nb = isotope_frac*atom_tot_curr
            
            num_moles = atom_nb/6.02214076e23
            
            
            
            isotope_name = isotope[-3:]
            
            element_name = isotope.replace(isotope_name, '')
            
            search_label = isotope_name + '-' + element_name

            my_isotope = elements.isotope(search_label)
            
            molar_mass = my_isotope.mass

            iso_mass = molar_mass*num_moles
            
            return iso_mass


        #Data needed for power density / fission density (previous and current actinides inventories)

        if case_prev == 0 or operation_prev == 0 or step_prev == 0:

            raise ValueError("Specify previous step (case_prev / operation_prev / step_prev)")

        density_prev = adder_file[f'case_{case_prev}/operation_{operation_prev}/step_{step_prev}/materials/{mat_ADDER}']['density'][0] #at/(b.cm)

        atom_tot_prev = (volume*density_prev)/(1e-24) #at

        list_isotopes_prev = adder_file[f'case_{case_prev}/operation_{operation_prev}/step_{step_prev}/materials/{mat_ADDER}']['iso_data'][0]

        

        nb_isotopes_prev = len(list_isotopes_prev)

        list_frac_prev = adder_file[f'case_{case_prev}/operation_{operation_prev}/step_{step_prev}/materials/{mat_ADDER}']['atom_fractions'][0]



        tot_atoms_prev = 0

        for i in range(nb_isotopes_prev):

            if (list_isotopes_prev[i][0].decode()[:1] in list_actinides) or (list_isotopes_prev[i][0].decode()[:2] in list_actinides): #does not take into account isotopes in excited states

                isotope_frac = list_frac_prev[i]

                tot_atoms_prev = tot_atoms_prev + isotope_frac*atom_tot_prev



        tot_atoms_curr = 0

        for i in range(nb_isotopes_curr):

            if (list_isotopes_curr[i][0].decode()[:1] in list_actinides) or (list_isotopes_curr[i][0].decode()[:2] in list_actinides): #does not take into account isotopes in excited states

                isotope_frac = list_frac_curr[i]

                tot_atoms_curr = tot_atoms_curr + isotope_frac*atom_tot_curr



        fissions = tot_atoms_prev - tot_atoms_curr
        #print('foo')
        #print(fissions)
        #print('moo')
        #print(adder_file[f'case_{case_curr}/operation_{operation_curr}/step_{step_curr}/'].attrs['Q_recoverable'])

        # Power for each cell new methods

        if res_type == 'power_rxn':
            Q_cell = depleteLib.get_composition_Q_fiss_rate(isolist, concentration_curr, multigroup_flux) #MeV/cm^3s
            #print(Q_cell[1]*volume*86400)
            
            #print(fissions)
            MeV_pow = Q_cell[0]*volume #MeV/s
            cell_pow = MeV_pow * 1.6021766208e-13 
            return cell_pow

        #Power density old method

        if res_type == 'power_density':

            if fissions == 0:

                return 0

            else:

                time_prev = adder_file[f'case_{case_prev}/operation_{operation_prev}/step_{step_prev}/'].attrs['time']

                time_curr = adder_file[f'case_{case_curr}/operation_{operation_curr}/step_{step_curr}/'].attrs['time']

                time = (time_curr-time_prev)*86400.

                q_recoverable_prev = adder_file[f'case_{case_prev}/operation_{operation_prev}/step_{step_prev}/'].attrs['Q_recoverable']

                power = (fissions * ((q_recoverable_prev * 1.6021766208e-13)/1e6)) / time

                print('time' + str(time))

                power_density = power/volume

                return power_density



        # Cell power
        
        if res_type == 'cell_power':

            if fissions == 0:

                return 0

            else:

                time_prev = adder_file[f'case_{case_prev}/operation_{operation_prev}/step_{step_prev}/'].attrs['time']

                time_curr = adder_file[f'case_{case_curr}/operation_{operation_curr}/step_{step_curr}/'].attrs['time']

                time = (time_curr-time_prev)*86400.

                q_recoverable_prev = adder_file[f'case_{case_prev}/operation_{operation_prev}/step_{step_prev}/'].attrs['Q_recoverable']

                power = (fissions * ((q_recoverable_prev * 1.6021766208e-13)/1e6)) / time

                

                return power
        
        #Fission density

        if res_type == 'fission_density':

            fission_density = fissions/volume

            return fission_density



#print(get_result(adder_file_path=adder_file_path, dict_mat_cell_pkl_path=f"{dict_core_pkl_folder_path}/dict_mat_cell.pkl", dict_core_pkl_path=f"{dict_core_pkl_folder_path}/dict_core.pkl", case_curr=3, operation_curr=2, step_curr=1, res_type='power_rxn', position='C3',
#                plate=8, axial_node=6, isotope='Xe135', case_prev=2, operation_prev=2, step_prev=1))









def build_dict_results(adder_file_path:str, mcnp_file_path:str, dict_core_pkl_folder_path:str, dict_results_pkl_folder_path:str, res_type:str,

                       case_curr:int, operation_curr:int, step_curr:int, isotope='', case_prev=0, operation_prev=0, step_prev=0):


    #print(isotope)
    if res_type not in list_res_type:

        raise ValueError('Wrong result type')

    if res_type == 'keff' or res_type == 'blades_height':

        raise ValueError('Wrong result type (global)')

    #if res_type == 'atom_inventory' and isotope == '':

        #raise ValueError('Specify isotope')



    dict_mat_cell_pkl_path, dict_core_pkl_path = build_dict_core(adder_file_path=adder_file_path, mcnp_file_path=mcnp_file_path, dict_core_pkl_folder_path=dict_core_pkl_folder_path)

    #if res_type == 'atom_inventory':

        #os.makedirs(f"{dict_results_pkl_folder_path}/dict_results_{res_type}_{isotope}_{case_curr}_{operation_curr}_{step_curr}/", exist_ok=True)

        #os.makedirs(f"{dict_results_pkl_folder_path}/dict_results_{res_type}_{isotope}_case_{case_curr}_operation_{operation_curr}_step_{step_curr}/", exist_ok=True) #use this one

    #else:

        #os.makedirs(f"{dict_results_pkl_folder_path}/dict_results_{res_type}_case_{case_curr}_operation_{operation_curr}_step_{step_curr}/", exist_ok=True)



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
                #print(isotope) #debug

                value = get_result(adder_file_path=adder_file_path, dict_mat_cell_pkl_path=dict_mat_cell_pkl_path, dict_core_pkl_path=dict_core_pkl_path, case_curr=case_curr, operation_curr=operation_curr, step_curr=step_curr, res_type=res_type, position=element, plate=plate, axial_node=axial_node, isotope=isotope, case_prev=case_prev, operation_prev=operation_prev, step_prev=step_prev)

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

                result_ax_node = result_ax_node + get_result(adder_file_path=adder_file_path, dict_mat_cell_pkl_path=dict_mat_cell_pkl_path, dict_core_pkl_path=dict_core_pkl_path,

                                                case_curr=case_curr, operation_curr=operation_curr, step_curr=step_curr, res_type=res_type, position=element,

                                                plate=plate, axial_node=axial_node, isotope=isotope, case_prev=case_prev, operation_prev=operation_prev, step_prev=step_prev)

            if res_type != 'atom_inventory' and res_type != 'isotope_mass':

                result_ax_node = result_ax_node/15

            dict_results_element[axial_node] = result_ax_node

        if res_type == 'atom_inventory' or res_type == 'isotope_mass':

            dict_results_element_pkl_path = f"{dict_results_pkl_folder_path}/dict_results_{res_type}_{isotope}_case_{case_curr}_operation_{operation_curr}_step_{step_curr}/dict_results_{element}.pkl"

        else:

            dict_results_element_pkl_path = f"{dict_results_pkl_folder_path}/dict_results_{res_type}_case_{case_curr}_operation_{operation_curr}_step_{step_curr}/dict_results_{element}.pkl"

        #dict_results_element_pkl_file = open(dict_results_element_pkl_path, 'wb')

        #pickle.dump(dict_results_element, dict_results_element_pkl_file)

        #dict_results_element_pkl_file.close()



    if res_type == 'atom_inventory' or res_type == 'isotope_mass':

	#changed to add case, op, step labeling consistent with others

        dict_results_base_pkl_path = f"{dict_results_pkl_folder_path}/dict_results_base_case_{case_curr}_operation_{operation_curr}_step_{step_curr}.pkl"

        dict_results_core_pkl_path = f"{dict_results_pkl_folder_path}/dict_results_{res_type}_{isotope}_case_{case_curr}_operation_{operation_curr}_step_{step_curr}/dict_results_core.pkl"

    else:

        dict_results_base_pkl_path = f"{dict_results_pkl_folder_path}/dict_results_base_case_{case_curr}_operation_{operation_curr}_step_{step_curr}.pkl"

        dict_results_core_pkl_path = f"{dict_results_pkl_folder_path}/dict_results_{res_type}_case_{case_curr}_operation_{operation_curr}_step_{step_curr}/dict_results_core.pkl"

    dict_results_base_pkl_file = open(dict_results_base_pkl_path, 'wb')

    pickle.dump(dict_results_base, dict_results_base_pkl_file)

    dict_results_base_pkl_file.close()

    #dict_results_core_pkl_file = open(dict_results_core_pkl_path, 'wb')

    #pickle.dump(dict_results_core, dict_results_core_pkl_file)

    #dict_results_core_pkl_file.close()



    #return dict_results_base_pkl_path, dict_results_core_pkl_path
    
    return dict_results_base_pkl_path


def timestep_iterate(adder_folder_path, adder_subfolders, h5names, mcnp_file_path, res_type, isotope, num_cases):
    my_isotope = isotope
    for i in range(len(adder_subfolders)):
        #get names for all the paths
        subname = adder_subfolders[i]
        h5file = h5names[i]
        currfolder = adder_folder_path + subname
        adder_file_path = currfolder + '/' + h5file
        #print(isotope) #debug
        if res_type != 'atom_inventory' and res_type != 'isotope_mass':
            results_folder = currfolder + '/' + 'results_' + res_type 
        else:
            results_folder = currfolder + '/' + 'results' + res_type + '_' + isotope 
            
        os.makedirs(results_folder + '/', exist_ok=True)
        
        dict_core_pkl_folder_path = results_folder
        dict_results_pkl_folder_path = results_folder
        #print(isotope) #debug
        for x in range(num_cases):
            #print(isotope) #debug
            if x == 0:
                case_curr = x +1
                operation_curr = 1
                step_curr = 1
                
                case_prev = x
                operation_prev = 1 
                step_prev = 1
                
            elif x == 1:
                case_curr = x + 1 
                #operation_curr = 2  
                operation_curr = 1 #set for fixed blade run, change after
                step_curr = 1 
                
                case_prev = x
                operation_prev = 1 
                step_prev = 1
                
            else:
                case_curr = x + 1 
                #operation_curr = 2 
                operation_curr = 1 #set for fixed blade run
                step_curr = 1 
                
                case_prev = x
                operation_prev = 2 
                step_prev = 1
            my_isotope = isotope
            if res_type == 'fission_density' or res_type == 'cell_power' or res_type=='power_density':
                #print(isotope) #set case, op, step prev all to 1 for fission density #set case to 2 for fixed blade run
                if x != 0:
                    build_dict_results(adder_file_path=adder_file_path, mcnp_file_path=mcnp_file_path, dict_core_pkl_folder_path=dict_core_pkl_folder_path, dict_results_pkl_folder_path=dict_results_pkl_folder_path, res_type=res_type, isotope=isotope, case_curr=case_curr, operation_curr=operation_curr, step_curr=step_curr, case_prev=2, operation_prev=1, step_prev=1)
            
            #else:
            elif x != 0: #for fixed blade run
                #print(my_isotope) #debug
                build_dict_results(adder_file_path=adder_file_path, mcnp_file_path=mcnp_file_path, dict_core_pkl_folder_path=dict_core_pkl_folder_path, dict_results_pkl_folder_path=dict_results_pkl_folder_path, res_type=res_type, isotope=my_isotope, case_curr=case_curr, operation_curr=operation_curr, step_curr=step_curr, case_prev=case_prev, operation_prev=operation_prev, step_prev=step_prev)
        
        
timestep_iterate(adder_folder_path, adder_subfolders, h5_names, mcnp_file_path, 'fission_density', 'Pu239', 5)


#build_dict_results(adder_file_path=adder_file_path, mcnp_file_path=mcnp_file_path, dict_core_pkl_folder_path=dict_core_pkl_folder_path, dict_results_pkl_folder_path=dict_results_pkl_folder_path,

#                    res_type='cell_power', isotope='U238', case_curr=3, operation_curr=2, step_curr=1, case_prev=2, operation_prev=2, step_prev=1)


