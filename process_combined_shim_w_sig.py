import os
import re
from pathlib import Path

# ========== CONFIGURATION ==========
# Set your paths and flags here

# File paths
MCODE_DIRECTORY = "/home/eahuactz/cycle_runs/251A/MCODE_70day"  # Directory containing cycle_n folders
ADDER_DIRECTORY = "/home/eahuactz/cycle_runs/251A/ADDER_70day_corr/"  # ADDER directory with subfolders
SHIM_BANK_WORTH_FILE = "/home/eahuactz/cycle_runs/251A/shim_bank/positions/bladeworths.txt"
CYCLE_DIRECTORY = "/home/eahuactz/cycle_runs/251A/results_summaries"  # Directory for summary output file

# Flags
USE_WORTHS = True  # Set to True to calculate worths and excess reactivity

# Output file names
MCODE_OUTPUT_FILENAME = "shim_bank_results.csv"
ADDER_OUTPUT_FILENAME = "bankheights_corr.csv"
SUMMARY_OUTPUT_FILENAME = "bank_comparison_summary_70day_corr.csv"

# ADDER subfolders to process
#ADDER_SUBFOLDERS = ['CRAM_P', 'CRAM_PC', 'ORIGEN_P', 'ORIGEN_PC']

ADDER_SUBFOLDERS = ['CRAM_P', 'CRAM_PC']

def process_mcode_output_file(file_path, cycle_num):
    """Process MCODE output file and extract case data"""
    pattern_block_start = re.compile(r"mcnpFile: mc(\d+)i")
    pattern_position = re.compile(r"position=([\d.]+)")
    pattern_keff = re.compile(r"keff = ([\d.]+)\s*\+\/-\s*([\d.]+)")
    
    cases = []
    current_case = None
    case_counter = 1
    skip_next_mc000 = (cycle_num == 1)  # Only skip first mc000i in cycle 1
    skip_all_mc000 = (cycle_num > 1)    # Skip all mc000i in cycles 2+
    
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
        i = 0
        while i < len(lines):
            # Check for block start
            block_start = pattern_block_start.search(lines[i])
            if block_start:
                mc_num = block_start.group(1)
                
                # Special handling for mc000i
                if mc_num == '000':
                    if skip_next_mc000:  # For cycle 1, skip just the first one
                        skip_next_mc000 = False
                        i += 1
                        continue
                    elif skip_all_mc000:  # For cycles 2+, skip all
                        i += 1
                        continue
                
                # Skip next two lines after block start
                i += 3  # Skip block start line and next two lines
                
                # Process i= lines until blank line
                last_i_line = None
                while i < len(lines) and lines[i].strip() != "":
                    if lines[i].startswith("i="):
                        last_i_line = lines[i]
                    i += 1
                
                # Process the last i= line in block
                if last_i_line:
                    # Extract position
                    pos_match = pattern_position.search(last_i_line)
                    height = float(pos_match.group(1)) if pos_match else None
                    
                    # Extract keff (mean value and uncertainty)
                    keff_match = pattern_keff.search(last_i_line)
                    if keff_match:
                        keff = float(keff_match.group(1))
                        keff_uncertainty = float(keff_match.group(2))
                    else:
                        keff = None
                        keff_uncertainty = None
                    
                    if height is not None and keff is not None:
                        cases.append({
                            'case_num': case_counter,
                            'height': height,
                            'k_eff': keff,
                            'k_eff_uncertainty': keff_uncertainty
                        })
                        case_counter += 1
            else:
                i += 1
    
    return cases

def process_adder_log(log_path):
    """Process ADDER log file and extract case data"""
    pattern_converged = re.compile(
        r"Search Converged at ([\d.]+)\s*with a k-effective of\s*([\d.]+)\s*\+\/-\s*([\d.]+)\s*after (\d+) iterations"
    )
    pattern_case = re.compile(r"Writing case_(\d+)")
    
    cases = []
    current_case = None
    
    with open(log_path, 'r') as f:
        for line in f:
            match_conv = pattern_converged.search(line)
            if match_conv:
                height = float(match_conv.group(1))
                k_eff = float(match_conv.group(2))
                k_eff_uncertainty = float(match_conv.group(3))
                iterations = int(match_conv.group(4))
                current_case = {'height': height, 'k_eff': k_eff, 'k_eff_uncertainty': k_eff_uncertainty}
            
            if current_case and 'case_num' not in current_case:
                match_case = pattern_case.search(line)
                if match_case:
                    current_case['case_num'] = int(match_case.group(1))
                    cases.append(current_case)
                    current_case = None
    
    return cases

def process_worth_file(worth_path, heights):
    """Calculate worths and excess reactivity from polynomial coefficients"""
    if not heights:
        return None, None, None
    
    # Find max worth (53.34 line)
    max_worth = None
    with open(worth_path, 'r') as f:
        for line in f:
            if line.startswith('     53.34'):
                parts = line.strip().split()
                if len(parts) >= 2:
                    max_worth = float(parts[1])
                
    
    # Get polynomial coefficients from last line
    poly_coeffs = None
    with open(worth_path, 'r') as f:
        last_line = None
        for line in f:
            last_line = line.strip()
        
        if last_line and last_line.startswith('f(x) = '):
            # Extract coefficients
            parts = last_line.split('=')[1].replace('x³', '').replace('x²', '').replace('x', '').split(' + ')
            coeffs = []
            for part in parts:
                part = part.strip()
                if part:
                    try:
                        coeffs.append(float(part))
                    except ValueError:
                        coeffs.append(0.0)
            
            # Ensure we have 4 coefficients (q, r, s, t)
            while len(coeffs) < 4:
                coeffs.append(0.0)
            
            poly_coeffs = coeffs[:4]
    
    # Calculate worths if we have coefficients
    worths = []
    excess_reactivities = []
    differential_worths = []
    
    if poly_coeffs and max_worth is not None:
        q, r, s, t = poly_coeffs
        for height in heights:
            worth = q * height**3 + r * height**2 + s * height + t
            worths.append(worth)
            excess_reactivities.append(max_worth - worth)
            
            # Calculate differential worth (derivative of worth equation)
            # d/dx(ax³ + bx² + cx + d) = 3ax² + 2bx + c
            differential_worth = 3 * q * height**2 + 2 * r * height + s
            differential_worths.append(differential_worth)
    else:
        worths = ['N/A'] * len(heights)
        excess_reactivities = ['N/A'] * len(heights)
        differential_worths = ['N/A'] * len(heights)
    
    return worths, excess_reactivities, max_worth, poly_coeffs

def process_mcode_directory():
    """Process all MCODE cycle folders and return combined results"""
    # Find all cycle_n folders
    cycle_folders = []
    for entry in os.listdir(MCODE_DIRECTORY):
        if entry.startswith('cycle_') and os.path.isdir(os.path.join(MCODE_DIRECTORY, entry)):
            try:
                cycle_num = int(entry.split('_')[1])
                cycle_folders.append((cycle_num, entry))
            except (IndexError, ValueError):
                continue
    
    # Sort by cycle number
    cycle_folders.sort()
    
    all_cases = []
    case_counter = 1
    
    for cycle_num, folder in cycle_folders:
        output_file = os.path.join(MCODE_DIRECTORY, folder, 'output_file')
        
        if not os.path.exists(output_file):
            print(f"Warning: {output_file} not found, skipping...")
            continue
        
        cases = process_mcode_output_file(output_file, cycle_num)
        
        # Update case numbers to be sequential across all cycles
        for case in cases:
            case['case_num'] = case_counter
            case_counter += 1
        
        all_cases.extend(cases)
    
    if USE_WORTHS:
        heights = [case['height'] for case in all_cases]
        worths, excess_reactivities, _, poly_coeffs = process_worth_file(SHIM_BANK_WORTH_FILE, heights)
    else:
        worths = ['N/A'] * len(all_cases)
        excess_reactivities = ['N/A'] * len(all_cases)
        poly_coeffs = None
    
    for case, worth, excess in zip(all_cases, worths, excess_reactivities):
        case['worth'] = worth
        case['excess_reactivity'] = excess
    
    # Store polynomial coefficients for statistical analysis
    if poly_coeffs:
        all_cases[0]['poly_coeffs'] = poly_coeffs  # Store in first case for access
    
    return all_cases

def process_adder_directory():
    """Process all ADDER subfolders and return results by subfolder"""
    adder_results = {}
    
    for folder in ADDER_SUBFOLDERS:
        folder_path = os.path.join(ADDER_DIRECTORY, folder)
        log_path = os.path.join(folder_path, 'adder.log')
        
        if not os.path.exists(log_path):
            print(f"Warning: {log_path} not found, skipping...")
            continue
        
        cases = process_adder_log(log_path)
        
        if USE_WORTHS:
            heights = [case['height'] for case in cases]
            worths, excess_reactivities, _, poly_coeffs = process_worth_file(SHIM_BANK_WORTH_FILE, heights)
        else:
            worths = ['N/A'] * len(cases)
            excess_reactivities = ['N/A'] * len(cases)
            poly_coeffs = None
        
        for case, worth, excess in zip(cases, worths, excess_reactivities):
            case['worth'] = worth
            case['excess_reactivity'] = excess
        
        # Store polynomial coefficients for statistical analysis
        if poly_coeffs:
            cases[0]['poly_coeffs'] = poly_coeffs  # Store in first case for access
        
        adder_results[folder] = cases
    
    return adder_results

def save_mcode_csv(data, output_path):
    """Save MCODE results to CSV"""
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write("case,Height (cm),k-eff,k-eff uncertainty,Worth (pcm),Excess reactivity (pcm)\n")
        for row in data:
            f.write(f"{row['case_num']},{row['height']},{row['k_eff']},{row['k_eff_uncertainty']},{row['worth']},{row['excess_reactivity']}\n")

def save_adder_csv(data, output_path):
    """Save ADDER results to CSV"""
    with open(output_path, 'w') as f:
        f.write("case,Height (cm),k-eff,k-eff uncertainty,Worth (pcm),Excess reactivity (pcm)\n")
        for row in data:
            f.write(f"{row['case_num']},{row['height']},{row['k_eff']},{row['k_eff_uncertainty']},{row['worth']},{row['excess_reactivity']}\n")

def create_comparison_summary(mcode_cases, adder_results):
    """Create summary CSV comparing MCODE vs ADDER results"""
    # Create a dictionary to map case numbers to MCODE data
    mcode_dict = {case['case_num']: case for case in mcode_cases}
    
    # Get polynomial coefficients from MCODE data
    poly_coeffs = None
    if mcode_cases and 'poly_coeffs' in mcode_cases[0]:
        poly_coeffs = mcode_cases[0]['poly_coeffs']
    
    # Prepare header
    header_parts = ["case", "mcode_height"]
    for folder in ADDER_SUBFOLDERS:
        header_parts.extend([f"{folder}_height_diff", f"{folder}_worth_diff", f"{folder}_stat_significance"])
    
    # Prepare data rows
    summary_data = []
    for case_num in sorted(mcode_dict.keys()):
        mcode_case = mcode_dict[case_num]
        row = [case_num, mcode_case['height']]
        
        for folder in ADDER_SUBFOLDERS:
            if folder in adder_results:
                # Find corresponding ADDER case
                adder_case = None
                for acase in adder_results[folder]:
                    if acase['case_num'] == case_num:
                        adder_case = acase
                        break
                
                if adder_case:
                    # Calculate differences
                    height_diff = adder_case['height'] - mcode_case['height']
                    worth_diff = adder_case['worth'] - mcode_case['worth'] if (adder_case['worth'] != 'N/A' and mcode_case['worth'] != 'N/A') else 'N/A'
                    
                    # Calculate statistical significance
                    stat_significance = calculate_statistical_significance(mcode_case, adder_case, poly_coeffs)
                    
                    row.extend([height_diff, worth_diff, stat_significance])
                else:
                    row.extend(['N/A', 'N/A', 'N/A'])
            else:
                row.extend(['N/A', 'N/A', 'N/A'])
        
        summary_data.append(row)
    
    return header_parts, summary_data

def calculate_differential_worth(height, poly_coeffs):
    """Calculate differential worth at a given height using polynomial coefficients"""
    if not poly_coeffs or len(poly_coeffs) < 4:
        return None
    
    q, r, s, t = poly_coeffs
    # d/dx(ax³ + bx² + cx + d) = 3ax² + 2bx + c
    differential_worth = 3 * q * height**2 + 2 * r * height + s
    return differential_worth

def calculate_statistical_significance(mcode_case, adder_case, poly_coeffs):
    """Calculate statistical significance between MCODE and ADDER results"""
    try:
        # Get polynomial coefficients
        if not poly_coeffs or len(poly_coeffs) < 4:
            return 'N/A'
        
        # Step 1: Calculate average height
        avg_height = (mcode_case['height'] + adder_case['height']) / 2
        
        # Step 2: Calculate differential worth at average height
        differential_worth = calculate_differential_worth(avg_height, poly_coeffs)
        if differential_worth is None:
            return 'N/A'
        #print("diffworth " + str(differential_worth))
        # Step 3: Calculate reactivity difference from critical (1 - keff)
        mcode_reactivity_diff = 1 - mcode_case['k_eff']
        adder_reactivity_diff = 1 - adder_case['k_eff']
        
        #print("mcodereacdiff " + str(mcode_reactivity_diff))
        #print("adderreacdiff " + str(adder_reactivity_diff))

        # Step 4: Calculate exact critical heights
        mcode_critical_height = mcode_case['height'] + (differential_worth * mcode_reactivity_diff)
        adder_critical_height = adder_case['height'] + (differential_worth * adder_reactivity_diff)
        #print("mcode base height " + str(mcode_case['height']))
        #print("mcodecriticalheight " + str(mcode_critical_height))
        #print("adderbaseheight " + str(adder_case['height']))
        #print("addercritheight " + str(adder_critical_height))
        # Step 5: Calculate deltaP (difference in exact critical heights)
        deltaP = abs(adder_critical_height - mcode_critical_height)
        
        # Step 6: Calculate height errors
        mcode_height_error = mcode_case['k_eff_uncertainty'] * differential_worth
        adder_height_error = adder_case['k_eff_uncertainty'] * differential_worth
        #print("mherr " + str(mcode_height_error))
        #print("aherr " + str(adder_height_error))
        #print("deltap " + str(deltaP))
        
        # Step 7: Calculate z-score
        z_score = deltaP / ((adder_height_error**2 + mcode_height_error**2)**0.5)
        #print(z_score)
        # Step 8: Determine statistical significance
        if abs(z_score) < 1.96:
            return 0  # Not statistically significant
        else:
            return 1  # Statistically significant
            
    except (KeyError, TypeError, ValueError):
        return 'N/A'

def save_summary_csv(header, data, output_path):
    """Save summary comparison to CSV"""
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(','.join(header) + '\n')
        for row in data:
            f.write(','.join(str(cell) for cell in row) + '\n')

def main():
    """Main function to process both MCODE and ADDER data and create summary"""
    print("Processing MCODE data...")
    mcode_cases = process_mcode_directory()
    
    # Save MCODE results
    mcode_output_path = os.path.join(MCODE_DIRECTORY, MCODE_OUTPUT_FILENAME)
    save_mcode_csv(mcode_cases, mcode_output_path)
    print(f"MCODE results saved to {mcode_output_path}")
    
    print("Processing ADDER data...")
    adder_results = process_adder_directory()
    
    # Save ADDER results for each subfolder
    for folder, cases in adder_results.items():
        folder_path = os.path.join(ADDER_DIRECTORY, folder)
        adder_output_path = os.path.join(folder_path, ADDER_OUTPUT_FILENAME)
        save_adder_csv(cases, adder_output_path)
        print(f"ADDER {folder} results saved to {adder_output_path}")
    
    print("Creating comparison summary...")
    header, summary_data = create_comparison_summary(mcode_cases, adder_results)
    
    # Save summary to the cycle directory
    summary_output_path = os.path.join(CYCLE_DIRECTORY, SUMMARY_OUTPUT_FILENAME)
    save_summary_csv(header, summary_data, summary_output_path)
    print(f"Comparison summary saved to {summary_output_path}")
    
    print("Processing complete!")

if __name__ == '__main__':
    main() 
