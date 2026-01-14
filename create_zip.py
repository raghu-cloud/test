#!/usr/bin/env python3
"""
Script to zip all files in query_results_short_list directory
"""

import zipfile
import os
from pathlib import Path

def zip_directory(directory_path, output_zip_name):
    """
    Zip all files in a directory.
    
    Args:
        directory_path: Path to the directory to zip
        output_zip_name: Name of the output zip file
    """
    directory = Path(directory_path)
    
    if not directory.exists():
        print(f"Error: Directory {directory_path} does not exist")
        return
    
    # Get all files in the directory
    files = list(directory.glob('*.json'))
    
    if not files:
        print(f"No JSON files found in {directory_path}")
        return
    
    print(f"Found {len(files)} files to zip")
    print(f"Creating {output_zip_name}...")
    
    # Create zip file
    with zipfile.ZipFile(output_zip_name, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for i, file_path in enumerate(files, 1):
            # Add file to zip with just the filename (not full path)
            zipf.write(file_path, file_path.name)
            
            # Progress update every 1000 files
            if i % 1000 == 0:
                print(f"Zipped {i}/{len(files)} files...")
    
    # Get the size of the created zip file
    zip_size = os.path.getsize(output_zip_name)
    zip_size_mb = zip_size / (1024 * 1024)
    
    print(f"\nComplete!")
    print(f"Created: {output_zip_name}")
    print(f"Total files: {len(files)}")
    print(f"Zip size: {zip_size_mb:.2f} MB")

if __name__ == '__main__':
    # Zip all files from query_results_short_list into 1.zip
    zip_directory(
        directory_path='/Users/raghunandanvenugopal/Documents/test/query_results_short_list',
        output_zip_name='/Users/raghunandanvenugopal/Documents/test/1.zip'
    )



