import os

path_init = 'mc000i' #mc000i path
path_1 = 'temp1' #temporary file that will be deleted
path_2 = 'temp2' #temporary file that will be deleted
path_3 = 'temp3' #temporary file that will be deleted
path_4 = 'temp4' #temporary file that will be deleted
path_5 = 'mc000iADDER' #final file



# Step 1: Erase MCODE tallies/materials/specs at the end of the file

file_init = open(path_init, 'r')
file_1 = open(path_1, 'w')

while True:
    line = file_init.readline()
    if line == "c  MCODE_TALLY_MATERIALS  \n":
        break
    file_1.write(line)

file_init.close()
file_1.close()



# Step 2: Convert tmp and imp from "vertical" to "cell by cell" format

file_1 = open(path_1, 'r')

list_cells_tmp_imp = []
list_cells = []
list_tmp = []
list_imp = []

#Get the cells, temperatures and importances
tmp_imp_specs_indic = False #indicator if we are in the tmp imp vertical definition block

while True:
    line = file_1.readline()
    if line == "c      TRANSFORMATIONS\n":
        break
    if line == "c      Cell Temperatures & Importances\n":
        tmp_imp_specs_indic = True
        continue
    if tmp_imp_specs_indic == False: #outside of the tmp imp vertical definition block
        continue
    line_components = line.split()
    if line_components[0] == "c" or line_components[0] == "#" : #commented line or {# tmp imp:n} line
        continue
    list_cells_tmp_imp.append([int(line_components[0]), line_components[1], line_components[2]])
    list_cells.append(line_components[0])
    list_tmp.append(line_components[1])
    list_imp.append(line_components[2])

file_1.close()

file_1 = open(path_1, 'r')
file_2 = open(path_2, 'w')

#Write the temperatures and importances for each cell
continuation = False
prev_line_temp = file_1.readline()
prev_line = prev_line_temp.replace("\n","")
cells_indic = False #indicator if we are in the cells definition block

while True:
    if prev_line == 'c     CELL DESCRIPTIONS':
        cells_indic = True
        file_2.write(f"{prev_line}\n")
        prev_line_temp = file_1.readline()
        prev_line = prev_line_temp.replace("\n","")
    if prev_line == "c     SURFACE SPECIFICATIONS":
        cells_indic = False
        file_2.write(f"{prev_line}\n")
        prev_line_temp = file_1.readline()
        prev_line = prev_line_temp.replace("\n","")
        continue
    if len(prev_line) == 0:
        next_line  = file_1.readline()
        if len(next_line) == 0: #two empty lines in a rows -> end of the file
            break
        else: #empty line between two blocks
            file_2.write(f"{prev_line}\n")
            prev_line_temp = file_1.readline()
            prev_line = prev_line_temp.replace("\n","")
            continue
    if cells_indic == False: #outside of the cells definition block
        file_2.write(f"{prev_line}\n")
        prev_line_temp = file_1.readline()
        prev_line = prev_line_temp.replace("\n","")
        continue  
    elif cells_indic == True:
        if continuation == True:
            next_line_temp = file_1.readline()
            next_line = next_line_temp.replace("\n","")
            if len(next_line) != 0 and next_line[0] == " ": #still a continuation line
                file_2.write(f"{prev_line}\n")
                prev_line = next_line
                continue
            else: #end of continuation line(s)
                index = list_cells.index(cell)
                tmp = list_tmp[index]
                imp = list_imp[index]
                check_comment = prev_line.split("$") #check if there is an end-of-line $ comment
                if len(check_comment) == 1: #no comment
                    new_line = f"{check_comment[0]} tmp={tmp} imp:n={imp}\n"
                    file_2.write(new_line)
                elif len(check_comment) == 2: #comment
                    new_line = f"{check_comment[0]} tmp={tmp} imp:n={imp} ${check_comment[1]}\n"
                    file_2.write(new_line)
                continuation = False #reset
                prev_line = next_line
                continue
        if len(prev_line) == 1 or len(prev_line) == 0: #empty lines
            file_2.write(f"{prev_line}\n")
            prev_line_temp = file_1.readline()
            prev_line = prev_line_temp.replace("\n","")
            continue
        if prev_line[0] == "c": #commented lines
            file_2.write(f"{prev_line}\n")
            prev_line_temp = file_1.readline()
            prev_line = prev_line_temp.replace("\n","")
            continue
        if prev_line[0] == " ": #continuation lines
            continuation = True
            continue
        next_line_temp = file_1.readline()
        next_line = next_line_temp.replace("\n","")
        if next_line[0] == " ": #continuation line
            file_2.write(f"{prev_line}\n")
            prev_line = next_line
            continue
        prev_line_components = prev_line.split()
        cell = prev_line_components[0]
        index = list_cells.index(cell)
        tmp = list_tmp[index]
        imp = list_imp[index]
        check_comment = prev_line.split("$") #check if there is an end-of-line $ comment
        if len(check_comment) == 1: #no comment
            new_line = f"{check_comment[0]} tmp={tmp} imp:n={imp}\n"
            file_2.write(new_line)
        elif len(check_comment) == 2: #comment
            new_line = f"{check_comment[0]} tmp={tmp} imp:n={imp} ${check_comment[1]}\n"
            file_2.write(new_line)
        prev_line = next_line

file_1.close()
file_2.close()



# Step 3: Erase tmp and imp in vertical format

file_2 = open(path_2, 'r')
file_3 = open(path_3, 'w')

prev_line = file_2.readline()
tmp_imp_indic = False

while True:
    if len(prev_line) == 0:
        next_line = file_2.readline()
        if len(next_line) == 0:
            break
        else:
            file_3.write(prev_line)
            prev_line = next_line
            file_3.write(prev_line)
    if prev_line == "c      Cell Temperatures & Importances\n":
        tmp_imp_indic = True
        prev_line = file_2.readline()
        continue
    if prev_line == "c      TRANSFORMATIONS\n":
        tmp_imp_indic = False
        file_3.write(prev_line)
        prev_line = file_2.readline()
        continue
    if tmp_imp_indic == True:
        prev_line = file_2.readline()
        continue
    elif tmp_imp_indic == False:
        file_3.write(prev_line)
        prev_line = file_2.readline()
        continue
    
file_2.close()
file_3.close()



# Step 4: Add nlib card to all materials

file_3 = open(path_3, 'r')
file_4 = open(path_4, 'w')

continuation = False
prev_line = file_3.readline()

while True:
    if len(prev_line) == 0: #empty line -> end of file
        break
    if continuation == True:
        next_line = file_3.readline()
        if len(next_line) != 0 and next_line[0] == " ": #still a continuation line
            file_4.write(prev_line)
            prev_line = next_line
            continue
        else: #end of continuation line(s)
            check_comment = prev_line.split("$") #check if there is an end-of-line $ comment
            if len(check_comment) == 1: #no comment
                line = check_comment[0].replace("\n","")
                new_line = f"{line} nlib={library}\n"
                file_4.write(new_line)
                continuation = False #reset
                prev_line = next_line
                continue
            elif len(check_comment) == 2: #comment
                new_line = f"{check_comment[0]} nlib={library} ${check_comment[1]}"
                file_4.write(new_line)
                continuation = False #reset
                prev_line = next_line
                continue
    if prev_line[0] == 'm' and prev_line[1] != 't': #not consider mt as m
        components = prev_line.split()
        first_iso = components[1].split(".")
        library = first_iso[1]
        continuation = True
    else: #not a material
        file_4.write(prev_line)
        prev_line = file_3.readline()
        continue

file_3.close()
file_4.close()



# Step 5: Change blades vertical transformations to 0

file_4 = open(path_4, 'r')
file_5 = open(path_5, 'w')

list_blades_tr = ['tr100', '*tr101', 'tr200', 'tr300', '*tr301', 'tr400', '*tr401', 'tr500', 'tr600', '*tr601']
prev_line = file_4.readline()

while True:
    if len(prev_line) == 0:
        next_line = file_4.readline()
        if len(next_line) == 0:
            break
        else:
            file_5.write(prev_line)
            prev_line = next_line
            file_5.write(prev_line)
            prev_line = file_4.readline()
            continue
    if len(prev_line) == 1: #empty line
        file_5.write(prev_line)
        prev_line = file_4.readline()
    line_components = prev_line.split()
    if line_components[0] in list_blades_tr:
        line_split = prev_line.split(line_components[3])
        new_line = f"{line_split[0]}  0.0  {line_split[1]}"
        file_5.write(new_line)
        prev_line = file_4.readline()
        continue
    file_5.write(prev_line)
    prev_line = file_4.readline()

file_4.close()
file_5.close()


os.remove(path_1)
os.remove(path_2)
os.remove(path_3)
os.remove(path_4)
