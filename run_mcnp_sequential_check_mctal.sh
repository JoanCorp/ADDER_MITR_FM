#!/bin/bash

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Loop through each subdirectory
for dir in */; do
    dir=${dir%/}  # Remove trailing slash
    
    echo "Checking directory: $dir"
    cd "$dir" || continue  # Enter directory or skip if failed
    
    # Check if mctal file already exists
    if [ -f "mctal" ]; then
        echo "mctal file found in $dir - skipping MCNP run."
        cd "$SCRIPT_DIR"  # Return to parent directory
        continue
    fi
    
    # Run MCNP5 if no mctal file exists
    echo "No mctal file found. Starting MCNP5 in $dir..."
    nohup mcnp5 tasks 44 i=MCNP_base > MCNP_base.log 2>&1 &
    MCNP_PID=$!
    
    # Wait for completion
    echo "Waiting for MCNP5 (PID: $MCNP_PID) to finish in $dir..."
    wait $MCNP_PID
    
    # Verify if mctal was created
    if [ -f "mctal" ]; then
        echo "MCNP5 completed successfully in $dir (mctal created)."
    else
        echo "WARNING: MCNP5 finished in $dir but no mctal file was created!"
    fi
    
    # Return to parent directory
    cd "$SCRIPT_DIR"
done

echo "All directories processed."
