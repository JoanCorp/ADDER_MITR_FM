import pickle
import csv
import sys
import os

# TRANSLATE dictionary for element mapping
TRANSLATE = {"A1": "101", "A2": "102", "A3": "103", "B1": "104", "B2": "105",
             "B3": "106", "B4": "107", "B5": "108", "B6": "109", "B7": "110",
             "B8": "111", "B9": "112", "C1": "113", "C2": "114", "C3": "115",
             "C4": "116", "C5": "117", "C6": "118", "C7": "119", "C8": "120",
             "C9": "121", "C10": "122", "C11": "123", "C12": "124",
             "C13": "125", "C14": "126", "C15": "127", "N": "100"}

TRANSLATE_REVERSE = {v: k for k, v in TRANSLATE.items()}

def csv_to_pickle(csv_file_path, output_pkl_path):
    """
    Convert CSV file to pickle format.
    
    CSV structure:
    - 16 sub-tables (one for each axial position)
    - Each sub-table has 5 line header
    - First line: X,Y where X is axial position
    - Second line: column names (locations to translate back to elements)
    - 15 rows of data (one for each plate)
    """
    power_dict = {}
    
    with open(csv_file_path, 'r') as file:
        csv_reader = csv.reader(file)
        lines = list(csv_reader)
    
    current_line = 0
    sub_table_count = 0
    
    while current_line < len(lines) and sub_table_count < 16:
        # Skip blank lines between sub-tables
        while current_line < len(lines) and (not lines[current_line] or all(cell.strip() == '' for cell in lines[current_line])):
            current_line += 1
            
        # Read 5-line header
        if current_line + 5 >= len(lines):
            break
            
        # First line: X,Y where X is axial position
        axial_line = lines[current_line]
        if not axial_line or len(axial_line) < 1:
            current_line += 1
            continue
            
        axial_pos = int(axial_line[0])
        
        # Second line: column names (locations)
        location_line = lines[current_line + 1]
        
        # Skip lines 3-5 of header (lines 3, 4, 5)
        # Read 15 data rows
        data_start = current_line + 5
        data_end = data_start + 15
        
        if data_end > len(lines):
            break
            
        # Process each location (column) and plate (row)
        for col_idx, location in enumerate(location_line):
            if location not in TRANSLATE_REVERSE:
                continue
                
            element = TRANSLATE_REVERSE[location]
            
            # Initialize element if not exists
            if element not in power_dict:
                power_dict[element] = {}
            
            # Initialize axial if not exists
            if axial_pos not in power_dict[element]:
                power_dict[element][axial_pos] = {}
            
            # Read data for this location across all plates
            for plate_idx in range(15):
                if data_start + plate_idx < len(lines):
                    row = lines[data_start + plate_idx]
                    if col_idx < len(row):
                        try:
                            value = float(row[col_idx])
                            plate_num = plate_idx + 1
                            power_dict[element][axial_pos][plate_num] = value
                        except (ValueError, IndexError):
                            continue
        
        # Move to next sub-table (skip the blank line)
        current_line = data_end + 1
        sub_table_count += 1
    
    # Save as pickle
    with open(output_pkl_path, 'wb') as f:
        pickle.dump(power_dict, f)
    
    print(f"Converted CSV to pickle: {output_pkl_path}")
    return power_dict

def pickle_to_csv(pkl_file_path, output_csv_path):
    """
    Convert pickle file to CSV format.
    
    Creates CSV with 16 sub-tables, each with 5-line header and 15 data rows.
    """
    # Load pickle file
    with open(pkl_file_path, 'rb') as f:
        power_dict = pickle.load(f)
    
    csv_lines = []
    
    # Create 16 sub-tables (one for each axial position 1-16)
    for axial_pos in range(1, 17):
        # Header line 1: X,Y where X is axial position
        csv_lines.append([str(axial_pos), "1"])
        
        # Header line 2: column names (locations)
        locations = []
        for element in sorted(power_dict.keys()):
            if axial_pos in power_dict[element]:
                locations.append(TRANSLATE[element])
        csv_lines.append(locations)
        
        # Header lines 3-5: dummy values (15,15,15... and 1,1,1... and 16,16,16...)
        if locations:
            csv_lines.append(["15"] * len(locations))
            csv_lines.append(["1"] * len(locations))
            csv_lines.append(["16"] * len(locations))
        
        # Data rows (15 plates)
        for plate_num in range(1, 16):
            row_data = []
            for element in sorted(power_dict.keys()):
                if axial_pos in power_dict[element] and plate_num in power_dict[element][axial_pos]:
                    row_data.append(str(power_dict[element][axial_pos][plate_num]))
                else:
                    row_data.append("0.0")  # Default value if missing
            csv_lines.append(row_data)
        
        # Add blank line between sub-tables (except after the last one)
        if axial_pos < 16:
            csv_lines.append([])
    
    # Write CSV file
    with open(output_csv_path, 'w', newline='') as f:
        csv_writer = csv.writer(f)
        csv_writer.writerows(csv_lines)
    
    print(f"Converted pickle to CSV: {output_csv_path}")

def main():
    if len(sys.argv) != 4:
        print("Usage:")
        print("  python csv_pickle_converter.py csv_to_pkl <input.csv> <output.pkl>")
        print("  python csv_pickle_converter.py pkl_to_csv <input.pkl> <output.csv>")
        sys.exit(1)
    
    mode = sys.argv[1]
    input_file = sys.argv[2]
    output_file = sys.argv[3]
    
    if not os.path.exists(input_file):
        print(f"Error: Input file '{input_file}' does not exist.")
        sys.exit(1)
    
    if mode == "csv_to_pkl":
        csv_to_pickle(input_file, output_file)
    elif mode == "pkl_to_csv":
        pickle_to_csv(input_file, output_file)
    else:
        print("Error: Mode must be 'csv_to_pkl' or 'pkl_to_csv'")
        sys.exit(1)

if __name__ == "__main__":
    main() 