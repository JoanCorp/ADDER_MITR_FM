import pickle
import os
from pathlib import Path

def load_pickle_file(file_path):
    """Load a pickle file and return the dictionary"""
    try:
        with open(file_path, 'rb') as f:
            data = pickle.load(f)
        return data
    except FileNotFoundError:
        print(f"Error: File {file_path} not found")
        return None
    except Exception as e:
        print(f"Error loading {file_path}: {e}")
        return None

def extract_ring_values(nested_dict):
    """Extract and sum values for each ring (A, B, C)"""
    ring_sums = {'A': 0.0, 'B': 0.0, 'C': 0.0}
    
    for element_key, element_data in nested_dict.items():
        # Extract ring identifier (first character)
        ring = element_key[0].upper()
        
        if ring in ring_sums:
            # Sum all values in this element across all plates and axial nodes
            element_sum = 0.0
            for plate_data in element_data.values():
                if isinstance(plate_data, dict):
                    for axial_node_data in plate_data.values():
                        if isinstance(axial_node_data, (int, float)):
                            element_sum += axial_node_data
                        elif isinstance(axial_node_data, dict):
                            # Handle case where axial node data might be another nested dict
                            for value in axial_node_data.values():
                                if isinstance(value, (int, float)):
                                    element_sum += value
                elif isinstance(plate_data, (int, float)):
                    element_sum += plate_data
            
            ring_sums[ring] += element_sum
    
    return ring_sums

def calculate_weighted_difference(ring_sums_1, ring_sums_2):
    """Calculate weighted differences between rings with specified multipliers"""
    # Multipliers for each ring
    multipliers = {
        'A': 4.0,
        'B': 3.398,
        'C': 1.51
    }
    
    total_weighted_difference = 0.0
    ring_differences = {}
    
    for ring in ['A', 'B', 'C']:
        if ring in ring_sums_1 and ring in ring_sums_2:
            difference = ring_sums_2[ring] - ring_sums_1[ring]
            weighted_difference = difference * multipliers[ring]
            ring_differences[ring] = {
                'sum_1': ring_sums_1[ring],
                'sum_2': ring_sums_2[ring],
                'difference': difference,
                'multiplier': multipliers[ring],
                'weighted_difference': weighted_difference
            }
            total_weighted_difference += weighted_difference
    
    return ring_differences, total_weighted_difference

def main():
    """Main function to process pickle files and calculate ring differences"""
    print("Ring Difference Calculator")
    print("=" * 40)
    
    # Get file paths from user
    file1_path = input("Enter path to first pickle file: ").strip()
    file2_path = input("Enter path to second pickle file: ").strip()
    
    # Remove quotes if user included them
    file1_path = file1_path.strip('"\'')
    file2_path = file2_path.strip('"\'')
    
    # Load pickle files
    print(f"\nLoading first file: {file1_path}")
    data1 = load_pickle_file(file1_path)
    if data1 is None:
        return
    
    print(f"Loading second file: {file2_path}")
    data2 = load_pickle_file(file2_path)
    if data2 is None:
        return
    
    # Extract ring values
    print("\nExtracting ring values...")
    ring_sums_1 = extract_ring_values(data1)
    ring_sums_2 = extract_ring_values(data2)
    
    # Display ring sums
    print("\nRing Sums:")
    print("-" * 20)
    for ring in ['A', 'B', 'C']:
        print(f"Ring {ring}:")
        print(f"  File 1: {ring_sums_1[ring]:.6f}")
        print(f"  File 2: {ring_sums_2[ring]:.6f}")
    
    # Calculate differences
    print("\nCalculating weighted differences...")
    ring_differences, total_weighted_difference = calculate_weighted_difference(ring_sums_1, ring_sums_2)
    
    # Display results
    print("\nRing Differences:")
    print("-" * 40)
    for ring, diff_info in ring_differences.items():
        print(f"Ring {ring}:")
        print(f"  Difference: {diff_info['difference']:.6f}")
        print(f"  Multiplier: {diff_info['multiplier']}")
        print(f"  Weighted Difference: {diff_info['weighted_difference']:.6f}")
    
    print(f"\nTotal Weighted Difference: {total_weighted_difference:.6f}")
    
    # Save results to file
    output_file = "ring_difference_results.txt"
    with open(output_file, 'w') as f:
        f.write("Ring Difference Calculator Results\n")
        f.write("=" * 40 + "\n\n")
        
        f.write("Ring Sums:\n")
        f.write("-" * 20 + "\n")
        for ring in ['A', 'B', 'C']:
            f.write(f"Ring {ring}:\n")
            f.write(f"  File 1: {ring_sums_1[ring]:.6f}\n")
            f.write(f"  File 2: {ring_sums_2[ring]:.6f}\n")
        
        f.write("\nRing Differences:\n")
        f.write("-" * 40 + "\n")
        for ring, diff_info in ring_differences.items():
            f.write(f"Ring {ring}:\n")
            f.write(f"  Difference: {diff_info['difference']:.6f}\n")
            f.write(f"  Multiplier: {diff_info['multiplier']}\n")
            f.write(f"  Weighted Difference: {diff_info['weighted_difference']:.6f}\n")
        
        f.write(f"\nTotal Weighted Difference: {total_weighted_difference:.6f}\n")
    
    print(f"\nResults saved to: {output_file}")

if __name__ == "__main__":
    main() 
