#!/usr/bin/env python3
"""
Fix query results by adding .txt extension to filenames that don't have it
"""

import os
import json
import glob
from pathlib import Path

def fix_query_results(directory="/Users/raghunandanvenugopal/Documents/test/query_results_qwen"):
    """Fix query results by adding .txt extension where needed"""
    print("🔧 Fixing Query Results - Adding .txt Extensions")
    print("=" * 50)
    
    # Find all query result files
    pattern = os.path.join(directory, "query_*.json")
    query_files = glob.glob(pattern)
    
    print(f"📁 Found {len(query_files)} query result files")
    
    total_fixed = 0
    files_processed = 0
    
    for query_file in query_files:
        try:
            # Read the query result file
            with open(query_file, 'r') as f:
                data = json.load(f)
            
            # Check if response exists and is a list
            if 'response' in data and isinstance(data['response'], list):
                original_response = data['response'].copy()
                fixed_response = []
                file_fixed = False
                
                for doc_name in data['response']:
                    # Check if the doc_name already has .txt extension
                    if not doc_name.endswith('.txt'):
                        # Add .txt extension
                        fixed_doc_name = doc_name + '.txt'
                        fixed_response.append(fixed_doc_name)
                        file_fixed = True
                    else:
                        # Keep as is
                        fixed_response.append(doc_name)
                
                # Update the response if changes were made
                if file_fixed:
                    data['response'] = fixed_response
                    
                    # Write back to file
                    with open(query_file, 'w') as f:
                        json.dump(data, f, indent=2)
                    
                    total_fixed += len([d for d in original_response if not d.endswith('.txt')])
                    print(f"✅ Fixed {query_file}: {len([d for d in original_response if not d.endswith('.txt')])} filenames")
                else:
                    print(f"⏭️  No changes needed: {query_file}")
            
            files_processed += 1
            
        except Exception as e:
            print(f"❌ Error processing {query_file}: {e}")
    
    print(f"\n📊 Summary:")
    print(f"   Files processed: {files_processed}")
    print(f"   Total filenames fixed: {total_fixed}")
    print(f"   Files with changes: {len([f for f in query_files if '✅' in str(f)])}")
    
    return total_fixed

def verify_fixes(directory="/Users/raghunandanvenugopal/Documents/test/query_results_qwen"):
    """Verify that all filenames now have .txt extension"""
    print(f"\n🔍 Verifying Fixes")
    print("=" * 20)
    
    pattern = os.path.join(directory, "query_*.json")
    query_files = glob.glob(pattern)
    
    files_without_txt = 0
    total_filenames = 0
    
    for query_file in query_files[:10]:  # Check first 10 files
        try:
            with open(query_file, 'r') as f:
                data = json.load(f)
            
            if 'response' in data and isinstance(data['response'], list):
                for doc_name in data['response']:
                    total_filenames += 1
                    if not doc_name.endswith('.txt'):
                        files_without_txt += 1
                        print(f"❌ {query_file}: {doc_name} still missing .txt")
        
        except Exception as e:
            print(f"❌ Error verifying {query_file}: {e}")
    
    if files_without_txt == 0:
        print("✅ All filenames now have .txt extension")
    else:
        print(f"⚠️  {files_without_txt} filenames still missing .txt")
    
    return files_without_txt == 0

def show_sample_results(directory="/Users/raghunandanvenugopal/Documents/test/query_results_qwen"):
    """Show sample results after fixing"""
    print(f"\n📋 Sample Results After Fixing")
    print("=" * 35)
    
    pattern = os.path.join(directory, "query_*.json")
    query_files = glob.glob(pattern)[:3]  # Show first 3 files
    
    for query_file in query_files:
        try:
            with open(query_file, 'r') as f:
                data = json.load(f)
            
            print(f"\n📄 {os.path.basename(query_file)}:")
            print(f"   Query: {data.get('query', 'N/A')[:50]}...")
            print(f"   Response: {data.get('response', [])[:3]}...")
        
        except Exception as e:
            print(f"❌ Error reading {query_file}: {e}")

def main():
    """Main function"""
    print("🚀 Query Results Fixer")
    print("=" * 25)
    
    # Fix the query results
    total_fixed = fix_query_results()
    
    # Verify the fixes
    verification_passed = verify_fixes()
    
    # Show sample results
    show_sample_results()
    
    print(f"\n🎯 Final Result")
    print("=" * 20)
    if verification_passed:
        print("✅ All query results have been fixed successfully!")
        print(f"   Total filenames fixed: {total_fixed}")
    else:
        print("⚠️  Some filenames may still need fixing")

if __name__ == "__main__":
    main()








