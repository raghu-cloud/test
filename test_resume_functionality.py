#!/usr/bin/env python3
"""
Test script to demonstrate the resume functionality
"""

import os
from process_queries import QueryProcessor

def test_resume():
    """Test the resume functionality"""
    
    print("🧪 Testing Resume Functionality")
    print("=" * 40)
    
    # Initialize processor
    processor = QueryProcessor()
    
    # Show current status
    print("\n1. Current Status:")
    processor.show_progress_status()
    
    # Load a few queries to see what would happen
    queries = processor.load_queries()
    if queries:
        print(f"\n2. Query Analysis:")
        print(f"   Total queries in file: {len(queries)}")
        
        # Check first few queries
        processed_count = 0
        unprocessed_count = 0
        
        for i, query_data in enumerate(queries[:100]):  # Check first 100
            query_id = query_data.get('query_num')
            
            # Check database
            db_processed = processor.db_manager.is_query_processed(query_id) if processor.db_manager else False
            
            # Check file exists
            file_processed = processor.is_query_processed(query_id)
            
            if db_processed or file_processed:
                processed_count += 1
            else:
                unprocessed_count += 1
                if unprocessed_count <= 5:  # Show first 5 unprocessed
                    print(f"   Next to process: Query {query_id}")
        
        print(f"\n3. Sample Analysis (first 100 queries):")
        print(f"   Already processed: {processed_count}")
        print(f"   Need to process: {unprocessed_count}")
        
        if processed_count > 0:
            print(f"\n✅ Resume will work! It will skip {processed_count} already processed queries.")
        else:
            print(f"\n🆕 Fresh start - will process all queries from the beginning.")
    
    return processor

if __name__ == "__main__":
    test_resume()

