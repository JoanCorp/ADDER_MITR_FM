#!/usr/bin/env python3

import sys, os, re
import shutil
import textwrap
import subprocess
from math import *

class search:
    """
    Represents a search rule for locating and modifying control device data in an MCNP input file.
    """
    def __init__(self, value, paragraph=1, find=1, change=3):
        self.value = str(value)
        self.paragraph = int(paragraph)
        self.find = int(find)
        self.change = int(change)

def parse_control_file(controlFile):
    """
    Parses the control input file and returns a list of Search objects.
    """
    searchList = []
    with open(controlFile, 'r') as f:
        for line in f:
            words = line.strip().split()
            if not words: continue
            
            # Material density (single cell)
            if words[0] == 'cell':
                searchList.append(search(words[1],1,1,3))
                
            # Surface value
            elif words[0] == 'surface':
                searchList.append(search(words[1],2,1,words[2]))
                
            # Material density (all cells)
            elif words[0] == 'material' and len(words) == 2:
                searchList.append(search(words[1],1,2,3))
                allCells = True
                
            # Material composition
            elif words[0] == 'material' and len(words) == 3:
                searchList.append(search(words[1]))
                
            # General search
            elif words[0] == 'general':
                searchList.append(search(words[1],eval(words[2]),
                                         eval(words[3]),eval(words[4])))

            elif words[0] == 'range':
                controlMin = eval(words[1])
                controlMax = eval(words[2])
    return searchList

def replace_word(line, n, new_word):
    """
    Replaces the n-th word in a sentence by newWord.
    """
    p = re.compile(r'(\s*)((\S+\s+){' + str(n-1) + r',' \
                   + str(n-1) + r'})(\S+)(.*)')
    return p.sub(r'\g<1>\g<2>' + new_word + r'\g<5>', line)

def move_control_device(mcnpFile, searchList, position):
    """
    Modifies the control device position in the specified MCNP file using the search rules.
    """
    paragraph = 1
    newfile = []
    for line in open(mcnpFile,'r'):
        line = line.rstrip()
        if line == '': paragraph += 1
        words = line.split()
        for item in searchList:
            try:
                if (paragraph == item.paragraph and
                    words[item.find-1] == item.value):
                    line = replace_word(line, item.change, str(position))
            except IndexError: pass
        newfile.append(line + '\n')
    with open(mcnpFile,'w') as f:
        f.writelines(newfile)

def create_modified_inputs(mcnpFile, controlFile, num_positions=22, step=2.54, base_dir='positions'):
    """
    Creates directories and modified MCNP input files for a sequence of control positions.
    """
    if not os.path.isfile(mcnpFile):
        raise FileNotFoundError(f"{mcnpFile} does not exist.")
    if not os.path.isfile(controlFile):
        raise FileNotFoundError(f"{controlFile} does not exist.")

    searchList = parse_control_file(controlFile)
    os.makedirs(base_dir, exist_ok=True)

    for i in range(num_positions):
        position = round(i * step, 3)
        folder_name = os.path.join(base_dir, f"{position:.2f}cm")
        os.makedirs(folder_name, exist_ok=True)

        input_filename = os.path.basename(mcnpFile)
        new_input_path = os.path.join(folder_name, input_filename)

        shutil.copyfile(mcnpFile, new_input_path)
        move_control_device(new_input_path, searchList, str(position))

        print(f"Created {folder_name} with control at {position} cm")

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Generate MCNP inputs with varied control positions.")
    parser.add_argument("mcnpFile", help="Path to the base MCNP input file")
    parser.add_argument("-c", "--control", default="control_input", help="Path to the control input file")
    parser.add_argument("-n", "--num", type=int, default=22, help="Number of positions (default: 22)")
    parser.add_argument("-s", "--step", type=float, default=2.54, help="Step size in cm (default: 2.54)")
    parser.add_argument("-d", "--directory", default="positions", help="Base output directory (default: 'positions')")

    args = parser.parse_args()
    create_modified_inputs(args.mcnpFile, args.control, args.num, args.step, args.directory)
