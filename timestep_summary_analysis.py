import pickle
import csv
import os
import re
from collections import defaultdict
from pathlib import Path

# ========== CONFIGURATION ==========
# Set your paths and options here

# Directory paths
MCODE_DIRECTORY = "/home/eahuactz/cycle_runs/240/MCODE/results_fission_density_62149"  # Path to MCODE directory containing .pkl files
ADDER_DIRECTORY = "/home/eahuactz/cycle_runs/240/ADDER"  # Path to ADDER directory containing subfolders
OUTPUT_DIRECTORY = "/home/eahuactz/cycle_runs/240/results_summaries"  # Path to output directory for results

# ADDER subfolder configuration
ADDER_SUBFOLDERS = ['CRAM_P_005115237', 'CRAM_PC_005115237']
ADDER_USER_FOLDER = "results_fission_density"  # Name of the folder containing .pkl files within each subfolder

# Optional: Global list of ADDER case numbers to compare (applies to all subfolders).
# The i-th selected ADDER case is paired with the i-th MCODE timestep in order.
# Example: [2, 4, 7]
ADDER_CASES_TO_COMPARE = [2,4,7,8]

# Processing options
USE_ABSOLUTE_DIFF = True  # Set to True for absolute differences, False for percentage differences
USE_AVERAGES = True  # Set to True to compare averages instead of sums
USE_CORRECTION_FACTOR = True  # Set to True to apply correction factor from first timestep
USE_USER_CORRECTION_FACTOR = True  # Set to True to use user-defined correction factor

# Correction factor settings
USER_CORRECTION_FACTOR = 1.0002  # User-defined correction factor (used when USE_USER_CORRECTION_FACTOR = True)

# Output file names
ABSOLUTE_SUMMARY_FILENAME = "absolute_differences_summary_fd_TS7step.csv"
PERCENTAGE_SUMMARY_FILENAME = "percentage_differences_summary_fd_TS7step.csv"

# ===================================

def load_pkl(file_path):
    """Load data from a .pkl file."""
    with open(file_path, 'rb') as f:
        return pickle.load(f)

def extract_timestep_from_mcode_filename(filename):
    """Extract timestep from MCODE filename: dict_results_base_cycle_x_step_y.pkl"""
    pattern = r"dict_results_base_cycle_(\d+)_step_(\d+)\.pkl"
    match = re.match(pattern, filename)
    if match:
        cycle = int(match.group(1))
        step = int(match.group(2))
        # Create a unique identifier for sorting, but timestep will be assigned sequentially
        return (cycle, step)
    return None

def extract_timestep_from_adder_filename(filename):
    """Extract ADDER case number from filename: dict_results_base_case_x_operation_y_step_z.pkl"""
    pattern = r"dict_results_base_case_(\d+)_operation_\d+_step_\d+\.pkl"
    match = re.match(pattern, filename)
    if match:
        case_num = int(match.group(1))
        return case_num
    return None

def find_mcode_timesteps(mcode_dir):
    """Find all MCODE timestep files and their corresponding timestep numbers."""
    cycle_step_files = {}
    
    if not os.path.exists(mcode_dir):
        print(f"Warning: MCODE directory {mcode_dir} not found")
        return {}
    
    for filename in os.listdir(mcode_dir):
        if filename.endswith('.pkl'):
            cycle_step = extract_timestep_from_mcode_filename(filename)
            if cycle_step is not None:
                cycle_step_files[cycle_step] = os.path.join(mcode_dir, filename)
    
    # Sort by cycle, then by step to get sequential timesteps
    sorted_cycle_steps = sorted(cycle_step_files.keys())
    timestep_files = {}
    
    # Assign sequential timestep numbers starting from 1
    for i, cycle_step in enumerate(sorted_cycle_steps, 1):
        timestep_files[i] = cycle_step_files[cycle_step]
    
    return timestep_files

def find_adder_timesteps(adder_dir, subfolder):
    """Find all ADDER timestep files for a specific subfolder and their corresponding timestep numbers."""
    case_files = {}
    subfolder_path = os.path.join(adder_dir, subfolder)
    user_folder_path = os.path.join(subfolder_path, ADDER_USER_FOLDER)
    
    if not os.path.exists(subfolder_path):
        print(f"Warning: ADDER subfolder {subfolder_path} not found")
        return {}
    
    if not os.path.exists(user_folder_path):
        print(f"Warning: ADDER user folder {user_folder_path} not found")
        return {}
    
    for filename in os.listdir(user_folder_path):
        if filename.endswith('.pkl'):
            case_num = extract_timestep_from_adder_filename(filename)
            if case_num is not None:
                case_files[case_num] = os.path.join(user_folder_path, filename)
    
    # Sort by case number to get sequential timesteps
    sorted_cases = sorted(case_files.keys())
    timestep_files = {}
    
    # Assign sequential timestep numbers starting from 1
    for i, case_num in enumerate(sorted_cases, 1):
        timestep_files[i] = case_files[case_num]
    
    return timestep_files

def find_adder_case_files_map(adder_dir, subfolder):
    """Return a map of ADDER case_num -> file path for a specific subfolder."""
    case_files = {}
    subfolder_path = os.path.join(adder_dir, subfolder)
    user_folder_path = os.path.join(subfolder_path, ADDER_USER_FOLDER)
    
    if not os.path.exists(subfolder_path):
        print(f"Warning: ADDER subfolder {subfolder_path} not found")
        return {}
    
    if not os.path.exists(user_folder_path):
        print(f"Warning: ADDER user folder {user_folder_path} not found")
        return {}
    
    for filename in os.listdir(user_folder_path):
        if filename.endswith('.pkl'):
            case_num = extract_timestep_from_adder_filename(filename)
            if case_num is not None:
                case_files[case_num] = os.path.join(user_folder_path, filename)
    return case_files

def calculate_totals(data):
    """Calculate total or average for all cells in the data."""
    total = 0
    count = 0
    for element in data:
        for plate in data[element]:
            for node in data[element][plate]:
                total += data[element][plate][node]
                count += 1
    
    if USE_AVERAGES and count > 0:
        return total / count
    else:
        return total

def apply_correction_factor(data, correction_factor):
    """Apply correction factor to all values in the data."""
    if not USE_CORRECTION_FACTOR or correction_factor == 1.0:
        return data
    
    corrected_data = {}
    for element in data:
        corrected_data[element] = {}
        for plate in data[element]:
            corrected_data[element][plate] = {}
            for node in data[element][plate]:
                corrected_data[element][plate][node] = data[element][plate][node] * correction_factor
    
    return corrected_data

def calculate_element_totals(data):
    """Calculate totals or averages for each element."""
    element_totals = defaultdict(float)
    element_counts = defaultdict(int)
    
    for element in data:
        for plate in data[element]:
            for node in data[element][plate]:
                element_totals[element] += data[element][plate][node]
                element_counts[element] += 1
    
    if USE_AVERAGES:
        # Convert to averages
        for element in element_totals:
            if element_counts[element] > 0:
                element_totals[element] /= element_counts[element]
    
    return element_totals

def find_max_differences(mcode_data, adder_data):
    """Find the maximum differences between MCODE and ADDER data."""
    max_element_diff = {'value': -1, 'element': ''}
    max_cell_diff = {'value': -1, 'element': '', 'plate': 0, 'node': 0}
    
    # Store all cell differences to find the second largest if needed
    cell_differences = []
    
    for element in mcode_data:
        element_total_mcode = 0
        element_total_adder = 0
        
        for plate in mcode_data[element]:
            for node in mcode_data[element][plate]:
                mcode_val = mcode_data[element][plate][node]
                adder_val = adder_data.get(element, {}).get(plate, {}).get(node, 0)
                
                element_total_mcode += mcode_val
                element_total_adder += adder_val
                
                # Check cell-level difference
                cell_diff = abs(mcode_val - adder_val)
                cell_info = {
                    'value': cell_diff,
                    'element': element,
                    'plate': plate,
                    'node': node
                }
                cell_differences.append(cell_info)
                
                if cell_diff > max_cell_diff['value']:
                    max_cell_diff = {
                        'value': cell_diff,
                        'element': element,
                        'plate': plate,
                        'node': node
                    }
        
        # Check element-level difference
        element_diff = abs(element_total_mcode - element_total_adder)
        if element_diff > max_element_diff['value']:
            max_element_diff = {
                'value': element_diff,
                'element': element
            }
    
    # Check if the maximum difference cell is a problematic B7 cell and find the next largest
    problematic_cells = [
        ('B7', 9, 13),
        ('B7', 10, 13),
        ('B7', 11, 13),
        ('B7', 12, 13)
    ]
    
    current_cell = (max_cell_diff['element'], max_cell_diff['plate'], max_cell_diff['node'])
    if current_cell in problematic_cells:
        # Sort cell differences by value (descending)
        cell_differences.sort(key=lambda x: x['value'], reverse=True)
        
        # Find the next largest difference (skip problematic B7 cells)
        for cell_info in cell_differences:
            cell_key = (cell_info['element'], cell_info['plate'], cell_info['node'])
            if cell_key not in problematic_cells:
                max_cell_diff = cell_info
                skipped_cell = f"{current_cell[0]}_{current_cell[1]}_{current_cell[2]}"
                new_cell = f"{cell_info['element']}_{cell_info['plate']}_{cell_info['node']}"
                print(f"Warning: Skipping {skipped_cell} (diff: {cell_info['value']:.6f}), using next largest difference: {new_cell} (diff: {cell_info['value']:.6f})")
                break
    
    return max_element_diff, max_cell_diff

def create_axial_element_table(mcode_data, adder_data):
    """Create a table with axial positions as rows and element positions as columns."""
    # Get all unique axial nodes and elements
    axial_nodes = set()
    elements = set()
    
    for element in mcode_data:
        elements.add(element)
        for plate in mcode_data[element]:
            for node in mcode_data[element][plate]:
                axial_nodes.add(int(node))
    
    for element in adder_data:
        elements.add(element)
        for plate in adder_data[element]:
            for node in adder_data[element][plate]:
                axial_nodes.add(int(node))
    
    axial_nodes = sorted(axial_nodes)
    elements = sorted(elements)
    
    # Calculate differences for each axial-element combination
    table_data = {}
    for node in axial_nodes:
        table_data[node] = {}
        for element in elements:
            # Sum all plates for this axial node and element
            mcode_sum = 0
            adder_sum = 0
            mcode_count = 0
            adder_count = 0
            
            for plate in mcode_data.get(element, {}):
                for plate_node in mcode_data[element][plate]:
                    if int(plate_node) == node:
                        mcode_sum += mcode_data[element][plate][plate_node]
                        mcode_count += 1
            
            for plate in adder_data.get(element, {}):
                for plate_node in adder_data[element][plate]:
                    if int(plate_node) == node:
                        adder_sum += adder_data[element][plate][plate_node]
                        adder_count += 1
            
            # Calculate sum or average
            if USE_AVERAGES:
                mcode_val = mcode_sum / mcode_count if mcode_count > 0 else 0
                adder_val = adder_sum / adder_count if adder_count > 0 else 0
            else:
                mcode_val = mcode_sum
                adder_val = adder_sum
            
            table_data[node][element] = mcode_val - adder_val
    
    return table_data, axial_nodes, elements

def write_summary_tables(mcode_dir, adder_dir, output_dir, correction_factor=1.0):
    """Write the main summary tables."""
    mcode_timesteps = find_mcode_timesteps(mcode_dir)
    
    # Prepare data structures for summary tables
    absolute_summary_data = []
    percentage_summary_data = []
    
    # Precompute ADDER case maps if selection is provided
    adder_case_maps = {}
    if ADDER_CASES_TO_COMPARE:
        for subfolder in ADDER_SUBFOLDERS:
            adder_case_maps[subfolder] = find_adder_case_files_map(adder_dir, subfolder)
    
    for timestep in sorted(mcode_timesteps.keys()):
        mcode_file = mcode_timesteps[timestep]
        mcode_data = load_pkl(mcode_file)
        mcode_total = calculate_totals(mcode_data)
        
        row_absolute = [timestep, mcode_total]
        row_percentage = [timestep, mcode_total]
        
        for subfolder in ADDER_SUBFOLDERS:
            if ADDER_CASES_TO_COMPARE:
                # Pair i-th selection with i-th MCODE timestep
                idx = timestep - 1
                adder_case_num = ADDER_CASES_TO_COMPARE[idx] if idx < len(ADDER_CASES_TO_COMPARE) else None
                adder_file = None
                if adder_case_num is not None:
                    adder_file = adder_case_maps.get(subfolder, {}).get(adder_case_num)
                    if adder_file is None:
                        print(f"Warning: Selected ADDER case {adder_case_num} not found for subfolder {subfolder}")
                if adder_file is None:
                    # No matching ADDER file for this selection
                    row_absolute.extend(['N/A', 'N/A', 'N/A', 'N/A', 'N/A'])
                    row_percentage.extend(['N/A', 'N/A', 'N/A', 'N/A', 'N/A'])
                    continue
            else:
                # Fallback to matching by timestep index
                adder_timesteps = find_adder_timesteps(adder_dir, subfolder)
                adder_file = adder_timesteps.get(timestep)
                if adder_file is None:
                    row_absolute.extend(['N/A', 'N/A', 'N/A', 'N/A', 'N/A'])
                    row_percentage.extend(['N/A', 'N/A', 'N/A', 'N/A', 'N/A'])
                    continue
            
            adder_data = load_pkl(adder_file)
            
            # Apply correction factor if enabled
            if USE_CORRECTION_FACTOR:
                adder_data = apply_correction_factor(adder_data, correction_factor)
            
            adder_total = calculate_totals(adder_data)
            
            # Calculate differences
            total_diff = adder_total - mcode_total
            
            # Find maximum differences
            max_element_diff, max_cell_diff = find_max_differences(mcode_data, adder_data)
            
            # Calculate element totals
            mcode_element_totals = calculate_element_totals(mcode_data)
            adder_element_totals = calculate_element_totals(adder_data)
            
            # Find the most different element
            most_diff_element = max_element_diff['element']
            element_diff = adder_element_totals.get(most_diff_element, 0) - mcode_element_totals.get(most_diff_element, 0)
            
            # Find the most different cell
            most_diff_cell = f"{max_cell_diff['element']}_{max_cell_diff['plate']}_{max_cell_diff['node']}"
            mcode_cell_val = mcode_data.get(max_cell_diff['element'], {}).get(max_cell_diff['plate'], {}).get(max_cell_diff['node'], 0)
            adder_cell_val = adder_data.get(max_cell_diff['element'], {}).get(max_cell_diff['plate'], {}).get(max_cell_diff['node'], 0)
            cell_diff = adder_cell_val - mcode_cell_val
            
            # Add to absolute row
            row_absolute.extend([total_diff, most_diff_element, element_diff, most_diff_cell, cell_diff])
            
            # Calculate percentage differences
            if mcode_total != 0:
                total_percent = (total_diff / mcode_total) * 100
            else:
                total_percent = 0
            
            if mcode_element_totals.get(most_diff_element, 0) != 0:
                element_percent = (element_diff / mcode_element_totals.get(most_diff_element, 1)) * 100
            else:
                element_percent = 0
            
            if mcode_cell_val != 0:
                cell_percent = (cell_diff / mcode_cell_val) * 100
            else:
                cell_percent = 0
            
            # Add to percentage row
            row_percentage.extend([total_percent, most_diff_element, element_percent, most_diff_cell, cell_percent])
        
        absolute_summary_data.append(row_absolute)
        percentage_summary_data.append(row_percentage)
    
    # Write absolute differences summary
    absolute_file = os.path.join(output_dir, ABSOLUTE_SUMMARY_FILENAME)
    with open(absolute_file, 'w', newline='') as f:
        writer = csv.writer(f)
        
        # Write header
        header = ['Timestep', 'MCODE_Total']
        for subfolder in ADDER_SUBFOLDERS:
            header.extend([
                f'{subfolder}_Total_Diff',
                f'{subfolder}_Max_Diff_Element',
                f'{subfolder}_Element_Diff',
                f'{subfolder}_Max_Diff_Cell',
                f'{subfolder}_Cell_Diff'
            ])
        writer.writerow(header)
        writer.writerows(absolute_summary_data)
    
    # Write percentage differences summary
    percentage_file = os.path.join(output_dir, PERCENTAGE_SUMMARY_FILENAME)
    with open(percentage_file, 'w', newline='') as f:
        writer = csv.writer(f)
        
        # Write header
        header = ['Timestep', 'MCODE_Total']
        for subfolder in ADDER_SUBFOLDERS:
            header.extend([
                f'{subfolder}_Total_Percent',
                f'{subfolder}_Max_Diff_Element',
                f'{subfolder}_Element_Percent',
                f'{subfolder}_Max_Diff_Cell',
                f'{subfolder}_Cell_Percent'
            ])
        writer.writerow(header)
        writer.writerows(percentage_summary_data)
    
    print(f"Summary tables written to {output_dir}")

def write_detailed_tables(mcode_dir, adder_dir, output_dir, correction_factor=1.0):
    """Write detailed tables for each subfolder and timestep."""
    mcode_timesteps = find_mcode_timesteps(mcode_dir)
    
    for subfolder in ADDER_SUBFOLDERS:
        if ADDER_CASES_TO_COMPARE:
            adder_case_map = find_adder_case_files_map(adder_dir, subfolder)
        else:
            adder_timesteps = find_adder_timesteps(adder_dir, subfolder)
        
        # Create subfolder output directory inside the ADDER sub-subfolder
        subfolder_path = os.path.join(adder_dir, subfolder)
        user_folder_path = os.path.join(subfolder_path, ADDER_USER_FOLDER)
        subfolder_output_dir = user_folder_path
        os.makedirs(subfolder_output_dir, exist_ok=True)
        
        if ADDER_CASES_TO_COMPARE:
            # Iterate over all MCODE timesteps and pair with selected ADDER cases
            for timestep in sorted(mcode_timesteps.keys()):
                idx = timestep - 1
                if idx >= len(ADDER_CASES_TO_COMPARE):
                    continue
                adder_case_num = ADDER_CASES_TO_COMPARE[idx]
                adder_file = adder_case_map.get(adder_case_num)
                if adder_file is None:
                    print(f"Warning: Selected ADDER case {adder_case_num} not found for subfolder {subfolder}")
                    continue
                mcode_file = mcode_timesteps[timestep]
                mcode_data = load_pkl(mcode_file)
                adder_data = load_pkl(adder_file)
                if USE_CORRECTION_FACTOR:
                    adder_data = apply_correction_factor(adder_data, correction_factor)
                table_data, axial_nodes, elements = create_axial_element_table(mcode_data, adder_data)
                absolute_file = os.path.join(subfolder_output_dir, f'timestep_{timestep}_absolute_differences.txt')
                with open(absolute_file, 'w') as f:
                    f.write(f"Timestep {timestep} - Absolute Differences (MCODE - ADDER)\n")
                    f.write("=" * 60 + "\n\n")
                    f.write("Axial\\Element")
                    for element in elements:
                        f.write(f"\t{element}")
                    f.write("\tSum\n")
                    for node in axial_nodes:
                        f.write(f"Axial {node}")
                        row_sum = 0
                        for element in elements:
                            value = table_data[node].get(element, 0)
                            f.write(f"\t{value:.6f}")
                            row_sum += value
                        f.write(f"\t{row_sum:.6f}\n")
                    f.write("Sum")
                    for element in elements:
                        col_sum = sum(table_data[node].get(element, 0) for node in axial_nodes)
                        f.write(f"\t{col_sum:.6f}")
                    total_sum = sum(sum(table_data[node].get(element, 0) for element in elements) for node in axial_nodes)
                    f.write(f"\t{total_sum:.6f}\n")
                # Percentage differences
                percentage_table_data = {}
                for node in axial_nodes:
                    percentage_table_data[node] = {}
                    for element in elements:
                        mcode_sum = 0
                        adder_sum = 0
                        mcode_count = 0
                        adder_count = 0
                        for plate in mcode_data.get(element, {}):
                            for plate_node in mcode_data[element][plate]:
                                if int(plate_node) == node:
                                    mcode_sum += mcode_data[element][plate][plate_node]
                                    mcode_count += 1
                        for plate in adder_data.get(element, {}):
                            for plate_node in adder_data[element][plate]:
                                if int(plate_node) == node:
                                    adder_sum += adder_data[element][plate][plate_node]
                                    adder_count += 1
                        if USE_AVERAGES:
                            mcode_val = mcode_sum / mcode_count if mcode_count > 0 else 0
                            adder_val = adder_sum / adder_count if adder_count > 0 else 0
                        else:
                            mcode_val = mcode_sum
                            adder_val = adder_sum
                        if mcode_val != 0:
                            percentage_table_data[node][element] = ((mcode_val - adder_val) / mcode_val) * 100
                        else:
                            percentage_table_data[node][element] = 0
                percentage_file = os.path.join(subfolder_output_dir, f'timestep_{timestep}_percentage_differences.txt')
                with open(percentage_file, 'w') as f:
                    f.write(f"Timestep {timestep} - Percentage Differences ((MCODE - ADDER) / MCODE * 100)\n")
                    f.write("=" * 80 + "\n\n")
                    f.write("Axial\\Element")
                    for element in elements:
                        f.write(f"\t{element}")
                    f.write("\tSum\n")
                    for node in axial_nodes:
                        f.write(f"Axial {node}")
                        row_sum = 0
                        for element in elements:
                            value = percentage_table_data[node].get(element, 0)
                            f.write(f"\t{value:.2f}")
                            row_sum += value
                        f.write(f"\t{row_sum:.2f}\n")
                    f.write("Sum")
                    for element in elements:
                        col_sum = sum(percentage_table_data[node].get(element, 0) for node in axial_nodes)
                        f.write(f"\t{col_sum:.2f}")
                    total_sum = sum(sum(percentage_table_data[node].get(element, 0) for element in elements) for node in axial_nodes)
                    f.write(f"\t{total_sum:.2f}\n")
                print(f"Detailed tables written for {subfolder} timestep {timestep}")
        else:
            # Original behavior: use common timesteps based on sequential indexing
            common_timesteps = set(mcode_timesteps.keys()) & set(adder_timesteps.keys())
            if not common_timesteps:
                continue
            for timestep in sorted(common_timesteps):
                mcode_file = mcode_timesteps[timestep]
                adder_file = adder_timesteps[timestep]
                mcode_data = load_pkl(mcode_file)
                adder_data = load_pkl(adder_file)
                if USE_CORRECTION_FACTOR:
                    adder_data = apply_correction_factor(adder_data, correction_factor)
                table_data, axial_nodes, elements = create_axial_element_table(mcode_data, adder_data)
                absolute_file = os.path.join(user_folder_path, f'timestep_{timestep}_absolute_differences.txt')
                with open(absolute_file, 'w') as f:
                    f.write(f"Timestep {timestep} - Absolute Differences (MCODE - ADDER)\n")
                    f.write("=" * 60 + "\n\n")
                    f.write("Axial\\Element")
                    for element in elements:
                        f.write(f"\t{element}")
                    f.write("\tSum\n")
                    for node in axial_nodes:
                        f.write(f"Axial {node}")
                        row_sum = 0
                        for element in elements:
                            value = table_data[node].get(element, 0)
                            f.write(f"\t{value:.6f}")
                            row_sum += value
                        f.write(f"\t{row_sum:.6f}\n")
                    f.write("Sum")
                    for element in elements:
                        col_sum = sum(table_data[node].get(element, 0) for node in axial_nodes)
                        f.write(f"\t{col_sum:.6f}")
                    total_sum = sum(sum(table_data[node].get(element, 0) for element in elements) for node in axial_nodes)
                    f.write(f"\t{total_sum:.6f}\n")
                percentage_table_data = {}
                for node in axial_nodes:
                    percentage_table_data[node] = {}
                    for element in elements:
                        mcode_sum = 0
                        adder_sum = 0
                        mcode_count = 0
                        adder_count = 0
                        for plate in mcode_data.get(element, {}):
                            for plate_node in mcode_data[element][plate]:
                                if int(plate_node) == node:
                                    mcode_sum += mcode_data[element][plate][plate_node]
                                    mcode_count += 1
                        for plate in adder_data.get(element, {}):
                            for plate_node in adder_data[element][plate]:
                                if int(plate_node) == node:
                                    adder_sum += adder_data[element][plate][plate_node]
                                    adder_count += 1
                        if USE_AVERAGES:
                            mcode_val = mcode_sum / mcode_count if mcode_count > 0 else 0
                            adder_val = adder_sum / adder_count if adder_count > 0 else 0
                        else:
                            mcode_val = mcode_sum
                            adder_val = adder_sum
                        if mcode_val != 0:
                            percentage_table_data[node][element] = ((mcode_val - adder_val) / mcode_val) * 100
                        else:
                            percentage_table_data[node][element] = 0
                percentage_file = os.path.join(user_folder_path, f'timestep_{timestep}_percentage_differences.txt')
                with open(percentage_file, 'w') as f:
                    f.write(f"Timestep {timestep} - Percentage Differences ((MCODE - ADDER) / MCODE * 100)\n")
                    f.write("=" * 80 + "\n\n")
                    f.write("Axial\\Element")
                    for element in elements:
                        f.write(f"\t{element}")
                    f.write("\tSum\n")
                    for node in axial_nodes:
                        f.write(f"Axial {node}")
                        row_sum = 0
                        for element in elements:
                            value = percentage_table_data[node].get(element, 0)
                            f.write(f"\t{value:.2f}")
                            row_sum += value
                        f.write(f"\t{row_sum:.2f}\n")
                    f.write("Sum")
                    for element in elements:
                        col_sum = sum(percentage_table_data[node].get(element, 0) for node in axial_nodes)
                        f.write(f"\t{col_sum:.2f}")
                    total_sum = sum(sum(percentage_table_data[node].get(element, 0) for element in elements) for node in axial_nodes)
                    f.write(f"\t{total_sum:.2f}\n")
                print(f"Detailed tables written for {subfolder} timestep {timestep}")

def calculate_correction_factor(mcode_dir, adder_dir):
    """Calculate correction factor from first timestep and first ADDER subfolder, or use user-defined factor."""
    correction_factor = 1.0
    
    # Use user-defined correction factor if enabled
    if USE_USER_CORRECTION_FACTOR:
        correction_factor = USER_CORRECTION_FACTOR
        print(f"Using user-defined correction factor: {correction_factor:.6f}")
        return correction_factor
    
    # Calculate correction factor if enabled
    if not USE_CORRECTION_FACTOR:
        return correction_factor
    
    mcode_timesteps = find_mcode_timesteps(mcode_dir)
    if not mcode_timesteps:
        print("Warning: No MCODE timesteps found")
        return correction_factor
    
    # Get first timestep
    first_timestep = min(mcode_timesteps.keys())
    mcode_file = mcode_timesteps[first_timestep]
    mcode_data = load_pkl(mcode_file)
    mcode_total = calculate_totals(mcode_data)
    
    # Get first ADDER subfolder
    if not ADDER_SUBFOLDERS:
        print("Warning: No ADDER subfolders defined")
        return correction_factor
    
    first_subfolder = ADDER_SUBFOLDERS[0]

    adder_file = None
    if ADDER_CASES_TO_COMPARE:
        # Use first selected ADDER case
        first_case_num = ADDER_CASES_TO_COMPARE[0]
        adder_case_map = find_adder_case_files_map(adder_dir, first_subfolder)
        adder_file = adder_case_map.get(first_case_num)
        if adder_file is None:
            print(f"Warning: Selected ADDER case {first_case_num} not found in {first_subfolder}; falling back to timestep matching")
    if adder_file is None:
        # Fallback: match by first timestep index
        adder_timesteps = find_adder_timesteps(adder_dir, first_subfolder)
        if first_timestep not in adder_timesteps:
            print("Warning: No matching ADDER file for first timestep")
            return correction_factor
        adder_file = adder_timesteps[first_timestep]

    adder_data = load_pkl(adder_file)
    adder_total = calculate_totals(adder_data)
    
    if adder_total != 0:
        correction_factor = mcode_total / adder_total
        print(f"Correction factor calculated: {correction_factor:.6f} (MCODE/ADDER)")
        print(f"  MCODE total (timestep {first_timestep}): {mcode_total:.6f}")
        print(f"  ADDER total (timestep {first_timestep}, {first_subfolder}): {adder_total:.6f}")
    else:
        print("Warning: ADDER total is zero, using correction factor of 1.0")
    
    return correction_factor

def main():
    # Create output directory
    os.makedirs(OUTPUT_DIRECTORY, exist_ok=True)
    
    print("Starting timestep summary analysis...")
    print(f"MCODE directory: {MCODE_DIRECTORY}")
    print(f"ADDER directory: {ADDER_DIRECTORY}")
    print(f"Output directory: {OUTPUT_DIRECTORY}")
    print(f"Mode: {'Averages' if USE_AVERAGES else 'Sums'}")
    
    # Print correction factor status
    if USE_USER_CORRECTION_FACTOR:
        print(f"Correction factor: User-defined ({USER_CORRECTION_FACTOR:.6f})")
    elif USE_CORRECTION_FACTOR:
        print(f"Correction factor: Auto-calculated")
    else:
        print(f"Correction factor: Disabled")
    
    # Calculate correction factor
    correction_factor = calculate_correction_factor(MCODE_DIRECTORY, ADDER_DIRECTORY)
    
    # Write summary tables
    write_summary_tables(MCODE_DIRECTORY, ADDER_DIRECTORY, OUTPUT_DIRECTORY, correction_factor)
    
    # Write detailed tables
    write_detailed_tables(MCODE_DIRECTORY, ADDER_DIRECTORY, OUTPUT_DIRECTORY, correction_factor)
    
    print("\nTimestep summary analysis complete!")

if __name__ == '__main__':
    main() 
