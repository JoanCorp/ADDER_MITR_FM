import os
import numpy as np
import re

def get_keff_uncertainty(mctal_path):
    with open(mctal_path, 'r') as f:
        lines = f.readlines()
    words = lines[-2].split()
    return (float(words[1]), float(words[2]))

def main():
    # Get all folders in the current directory with the pattern "x.xxcm"
    folders = [f for f in os.listdir('.') if os.path.isdir(f) and re.match(r'^\d+\.\d{2}cm$', f)]
    
    # Sort folders by bank height and exclude 0.00cm
    folders = [f for f in folders]
    folders.sort(key=lambda x: float(x[:-2]))
    
    # Initialize lists to store data
    bank_heights = []
    keffs = []
    pcms = []
    uncertainties = []
    react_ref_pcm = None  # keff at 0 cm
    
    # Process each folder
    for folder in folders:
        bank_height = float(folder[:-2])
        mctal_path = os.path.join(folder, 'mctal')
        
        if not os.path.exists(mctal_path):
            print(f"Warning: mctal file not found in {folder}")
            continue
        
        keff, uncertainty = get_keff_uncertainty(mctal_path)
        bank_heights.append(bank_height)
        keffs.append(keff)
        reactivity = (keff-1)/keff
        pcm = reactivity* 1e5
        pcms.append(pcm)
        uncertainties.append(uncertainty)
        
        # Store the reference keff (0 cm)
        if bank_height == 0.0:
            react_ref_pcm = pcm
    
    if react_ref_pcm is None:
        print("Error: No 0.00cm folder found for reference reactivity")
        return
    
    # Calculate (pcm-reac_reff_pcm)
    pcm_deltas = [(p - react_ref_pcm)  for p in pcms]
    
    # Print first table
    print("\nTable 1: Bank Height vs keff and Uncertainty")
    print("{:>10} {:>15} {:>15}".format("Bank Height (cm)", "keff", "Uncertainty"))
    for h, k, u in zip(bank_heights, keffs, uncertainties):
        print("{:>10.2f} {:>15.5f} {:>15.5f}".format(h, k, u))
    
    # Print second table
    print("\nTable 2: Bank Height vs Reactivity")
    print("{:>10} {:>15}".format("Bank Height (cm)", "Reactivity (pcm)"))
    for h, p in zip(bank_heights, pcms):
        print("{:>10.2f} {:>15.2f}".format(h,p))
    
    print("\nTable 3: Bank Height vs Integral Bank Worth")
    print("{:>10} {:>15}".format("Bank Height (cm)", "Integral Worth (pcm)"))
    for h, d in zip(bank_heights, pcm_deltas):
        print("{:>10.2f} {:>15.2f}".format(h, d))
    
    # Perform polynomial fit (degree 3)
    if len(bank_heights) >= 4:  # Need at least 4 points for degree 3 fit
        coeffs = np.polyfit(bank_heights, pcm_deltas, 3)
        poly = np.poly1d(coeffs)
        
        print("\nThird degree polynomial fit:")
        print(f"f(x) = {coeffs[0]:.2e}x³ + {coeffs[1]:.2e}x² + {coeffs[2]:.2e}x + {coeffs[3]:.2e}")
    else:
        print("\nNot enough data points for third degree polynomial fit")

if __name__ == "__main__":
    main()
