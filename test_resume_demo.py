#!/usr/bin/env python3
"""
Demo script to test the resume functionality
"""

from process_queries import QueryProcessor
from dotenv import load_dotenv
import os

load_dotenv()

def test_resume_functionality():
    """Test the resume functionality"""
    
    print("🎯 Testing Resume Functionality")
    print("=" * 50)
    
    # Initialize processor
    processor = QueryProcessor()
    
    print("\n1. Current Status:")
    processor.show_progress_status()
    
    print(f"\n2. How Resume Works:")
    print(f"   ✅ Database tracks each processed query by query_num")
    print(f"   ✅ When you run process_queries.py, it checks database first")
    print(f"   ✅ Skips queries already in database")
    print(f"   ✅ Continues from where you left off")
    print(f"   ✅ No manual intervention needed!")
    
    print(f"\n3. Usage:")
    print(f"   # Just run this command anytime:")
    print(f"   python process_queries.py")
    print(f"   ")
    print(f"   # It will automatically:")
    print(f"   # - Check database for completed queries")
    print(f"   # - Skip already processed ones")
    print(f"   # - Continue from next unprocessed query")
    print(f"   # - Save each new query to database")
    
    if processor.db_manager:
        try:
            stats = processor.db_manager.get_processed_query_stats()
            if stats['total_processed'] > 0:
                print(f"\n4. Current Database Status:")
                print(f"   📊 Processed queries: {stats['total_processed']}")
                print(f"   🔢 Query range: {stats.get('min_query_id', 'N/A')} to {stats.get('max_query_id', 'N/A')}")
                print(f"   ⏰ Last processed: {stats.get('last_processed', 'Never')}")
                
                print(f"\n   💡 Next time you run process_queries.py:")
                print(f"   It will skip these {stats['total_processed']} queries")
                print(f"   And continue from the next unprocessed query!")
            else:
                print(f"\n4. Fresh Start:")
                print(f"   📊 No queries processed yet")
                print(f"   💡 Will start from query 0 when you run process_queries.py")
        except Exception as e:
            print(f"\n❌ Database error: {e}")
    else:
        print(f"\n❌ No database connection - resume won't work without database")
    
    return processor

if __name__ == "__main__":
    test_resume_functionality()

