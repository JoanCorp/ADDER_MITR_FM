import pickle
import textwrap

# --- CONFIGURABLE INPUTS ---
inp_file = "/home/eahuactz/cycle_runs/251A/ADDER_70day_corr/CRAM_PC/endMCNP.inp"
mat_cell_pkl = "/home/eahuactz/cycle_runs/251A/ADDER_70day_corr/CRAM_PC/resultsisotope_mass_U235/dict_mat_cell.pkl"
core_pkl = "/home/eahuactz/cycle_runs/251A/ADDER_70day_corr/CRAM_PC/resultsisotope_mass_U235/dict_core.pkl"
out_inp_file = "/home/eahuactz/cycle_runs/251A/ADDER_70day_corr/CRAM_PC/power_step_end/251A_stepEnd_CRAMPC.inp"

# --- LOAD PICKLES ---
with open(core_pkl, "rb") as f:
    dict_core = pickle.load(f)
with open(mat_cell_pkl, "rb") as f:
    dict_mat_cell = pickle.load(f)

# --- READ .INP FILE ---
with open(inp_file, "r", encoding="utf-8") as f:
    inp_lines = f.readlines()

# --- REPLACEMENT LOGIC (from replace_core_values_with_inp.py) ---
def find_new_value(searchstr, inp_lines):
    target_line = f"c ADDER Material Name: {searchstr}"
    for i, line in enumerate(inp_lines):
        if line.strip() == target_line:
            if i + 1 < len(inp_lines):
                return inp_lines[i + 1].strip().split()[0]
    return None

# Step 1: Replace using dict_mat_cell
intermediate_dict_core = {}
for position, axial_nodes in dict_core.items():
    intermediate_dict_core[position] = {}
    for axial_node, plates in axial_nodes.items():
        if not isinstance(plates, dict):
            intermediate_dict_core[position][axial_node] = plates
            continue
        intermediate_dict_core[position][axial_node] = {}
        for plate, values in plates.items():
            new_values = list(values)
            mat_cell_key = values[1]
            if mat_cell_key in dict_mat_cell:
                new_values[0] = dict_mat_cell[mat_cell_key]
            else:
                new_values[0] = values[0]
            intermediate_dict_core[position][axial_node][plate] = new_values

# Step 2: Use .inp file logic to further update the values
new_dict_core = {}
for position, axial_nodes in intermediate_dict_core.items():
    new_dict_core[position] = {}
    for axial_node, plates in axial_nodes.items():
        if not isinstance(plates, dict):
            new_dict_core[position][axial_node] = plates
            continue
        new_dict_core[position][axial_node] = {}
        for plate, values in plates.items():
            new_values = list(values)
            val = new_values[0]
            key_val = new_values[1]
            if isinstance(val, str):
                if val.endswith("_0"):
                    searchstr = val[:-2]
                    if searchstr.startswith("m"):
                        searchstr = searchstr[1:]
                else:
                    if val.startswith("m"):
                        searchstr = f"{val[1:]}_reg_{key_val}"
                    else:
                        searchstr = f"{val}_reg_{key_val}"
                found = find_new_value(searchstr, inp_lines)
                if found is not None:
                    new_values[0] = found
            new_dict_core[position][axial_node][plate] = new_values

# --- TALLY GENERATION LOGIC (updated to match current create_tallies_from_core.py) ---
TRANSLATE = {"A1": "101", "A2": "102", "A3": "103", "B1": "104", "B2": "105",
             "B3": "106", "B4": "107", "B5": "108", "B6": "109", "B7": "110",
             "B8": "111", "B9": "112", "C1": "113", "C2": "114", "C3": "115",
             "C4": "116", "C5": "117", "C6": "118", "C7": "119", "C8": "120",
             "C9": "121", "C10": "122", "C11": "123", "C12": "124",
             "C13": "125", "C14": "126", "C15": "127", "N": "100"}

tally_lines = []
tally = 14
for element in new_dict_core:
    if element not in TRANSLATE:
        continue
    locationNum = TRANSLATE[element]
    tally_lines.append("fc{0!s:<8}{1}\n".format(tally, locationNum))
    cellLine = "{0:<9}".format("f{0}:n".format(tally))
    matLine = "fm{0!s:<7}".format(tally)
    axial_keys = [k for k in new_dict_core[element] if isinstance(k, int)]
    for axial in sorted(axial_keys):
        if not isinstance(new_dict_core[element][axial], dict):
            continue
        for plate in sorted(new_dict_core[element][axial]):
            cell = new_dict_core[element][axial][plate][1]
            mat = new_dict_core[element][axial][plate][0]
            editmat = mat[1:]
            cellLine += f" {cell}"
            matLine += f" (-1 {editmat} -6)"
    for line in textwrap.wrap(cellLine, width=70, subsequent_indent=' '*10):
        tally_lines.append(line + "\n")
    for line in textwrap.wrap(matLine, width=70, subsequent_indent=' '*10):
        tally_lines.append(line + "\n")
    tally += 10

# --- STRIP .INP FILE AFTER FIRST m/F BLOCK (from strip_after_f_line_in_inp.py) ---
stripped_lines = []
found = False
for i in range(len(inp_lines) - 1):
    if inp_lines[i].lstrip().startswith("m") and inp_lines[i+1].lstrip().startswith("F"):
        stripped_lines.append(inp_lines[i])  # include the 'm' line
        found = True
        break
    stripped_lines.append(inp_lines[i])
if not found and inp_lines:
    stripped_lines.append(inp_lines[-1])

# --- WRITE NEW .INP FILE ---
with open(out_inp_file, "w", encoding="utf-8") as f:
    f.writelines(stripped_lines)
    f.write("c\n")
    f.writelines(tally_lines)

print(f"New .inp file with tallies written to {out_inp_file}") 
