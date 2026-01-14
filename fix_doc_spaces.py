#!/usr/bin/env python3
"""
Script to fix spaces before .txt in document names in query result JSON files.
Replaces patterns like "doc_27363 .txt" with "doc_27363.txt"
"""

import json
import os
import re
from pathlib import Path

def fix_doc_spaces_in_file(filepath):
    """Fix spaces before .txt in a single JSON file."""
    try:
        # Read the JSON file
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Check if there's a response field with list
        if 'response' not in data or not isinstance(data['response'], list):
            return False
        
        # Track if we made any changes
        modified = False
        
        # Fix each entry in the response list
        for i, entry in enumerate(data['response']):
            if isinstance(entry, str) and ' .txt' in entry:
                # Replace space before .txt
                fixed_entry = entry.replace(' .txt', '.txt')
                data['response'][i] = fixed_entry
                modified = True
        
        # Write back only if we made changes
        if modified:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)
            return True
        
        return False
        
    except Exception as e:
        print(f"Error processing {filepath}: {e}")
        return False

def main():
    """Process all JSON files in query_results_short_list directory."""
    query_dir = Path('/Users/raghunandanvenugopal/Documents/test/query_results_short_list')
    
    if not query_dir.exists():
        print(f"Directory not found: {query_dir}")
        return
    
    print(f"Processing JSON files in {query_dir}...")
    
    # Get all JSON files
    json_files = list(query_dir.glob('query_*.json'))
    total_files = len(json_files)
    fixed_count = 0
    
    print(f"Found {total_files} JSON files to check")
    
    # Process each file
    for i, filepath in enumerate(json_files, 1):
        if fix_doc_spaces_in_file(filepath):
            fixed_count += 1
        
        # Progress update every 1000 files
        if i % 1000 == 0:
            print(f"Processed {i}/{total_files} files... ({fixed_count} fixed so far)")
    
    print(f"\nComplete!")
    print(f"Total files processed: {total_files}")
    print(f"Files fixed: {fixed_count}")

if __name__ == '__main__':
    main()

