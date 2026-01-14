#!/usr/bin/env python3
"""
Script to populate database with existing processed queries
"""

import os
import json
import re
from process_queries import QueryProcessor
from dotenv import load_dotenv

load_dotenv()

def populate_existing_queries():
    """Populate database with existing query files"""
    
    print("🔄 Populating Database with Existing Queries")
    print("=" * 50)
    
    # Initialize processor
    processor = QueryProcessor()
    
    if not processor.db_manager:
        print("❌ No database connection - cannot populate")
        return
    
    # Find existing query files
    query_files = [f for f in os.listdir(processor.output_dir) 
                   if f.startswith('query_') and f.endswith('.json')]
    
    print(f"📁 Found {len(query_files)} existing query files")
    
    if not query_files:
        print("✅ No existing files to populate")
        return
    
    # Extract query IDs and populate database
    populated_count = 0
    
    for filename in query_files:
        # Extract query ID from filename (e.g., "query_1000.json" -> 1000)
        match = re.search(r'query_(\d+)\.json', filename)
        if not match:
            continue
            
        query_id = int(match.group(1))
        file_path = os.path.join(processor.output_dir, filename)
        
        try:
            # Check if already in database
            if processor.db_manager.is_query_processed(query_id):
                continue
            
            # Read the query result file to get some metadata
            with open(file_path, 'r') as f:
                result_data = json.load(f)
            
            # Mark as processed in database
            processor.db_manager.mark_query_as_processed(
                query_id=query_id,
                query_text=f"Existing query {query_id}",  # We don't have original query text
                result_file_path=file_path,
                processing_time=0.0,  # Unknown processing time
                metadata={
                    'populated_from_existing': True,
                    'top_k': len(result_data.get('results', [])),
                    'index_name': processor.index_name
                }
            )
            
            populated_count += 1
            
            if populated_count % 10 == 0:
                print(f"📊 Populated {populated_count}/{len(query_files)} queries...")
                
        except Exception as e:
            print(f"⚠️  Error processing {filename}: {e}")
            continue
    
    print(f"\n✅ Successfully populated {populated_count} queries in database")
    
    # Show updated status
    stats = processor.db_manager.get_processed_query_stats()
    print(f"📊 Database now contains: {stats['total_processed']} processed queries")
    print(f"🔢 Query ID range: {stats.get('min_query_id', 'N/A')} to {stats.get('max_query_id', 'N/A')}")
    
    processor.db_manager.close()
    
    print(f"\n🎉 Database populated! Now when you run process_queries.py:")
    print(f"   ✅ It will skip these {populated_count} already processed queries")
    print(f"   ✅ And continue from the next unprocessed query")

if __name__ == "__main__":
    populate_existing_queries()

