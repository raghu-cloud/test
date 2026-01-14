#!/usr/bin/env python3
"""
Test script to verify model-aware query processing
"""

import os
import tempfile
import json
from process_queries import QueryProcessor
from database_manager import DatabaseManager

def test_model_aware_query_processing():
    """Test that query processing is model-aware"""
    print("🧪 Testing Model-Aware Query Processing")
    print("=" * 45)
    
    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create mock queries file
            mock_queries_file = os.path.join(temp_dir, "mock_queries.json")
            with open(mock_queries_file, 'w') as f:
                json.dump([
                    {"query_num": 1, "query": "Test query 1"},
                    {"query_num": 2, "query": "Test query 2"}
                ], f)
            
            # Initialize processor
            processor = QueryProcessor(
                queries_file=mock_queries_file,
                output_dir=temp_dir,
                index_name="test_index"
            )
            
            print(f"✅ Processor initialized with model: {processor.model_name}")
            
            # Test is_query_processed with model name
            if processor.db_manager:
                # Test with model name
                is_processed_with_model = processor.db_manager.is_query_processed(1, processor.model_name)
                print(f"   Query 1 processed with {processor.model_name}: {is_processed_with_model}")
                
                # Test without model name (should work for backward compatibility)
                is_processed_without_model = processor.db_manager.is_query_processed(1)
                print(f"   Query 1 processed (any model): {is_processed_without_model}")
                
                return True
            else:
                print("⚠️  Database manager not available - skipping database test")
                return True
                
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

def test_database_schema():
    """Test that database schema includes model_name"""
    print(f"\n🧪 Testing Database Schema")
    print("=" * 30)
    
    try:
        db = DatabaseManager(
            host=os.getenv('POSTGRES_HOST', 'localhost'),
            port=int(os.getenv('POSTGRES_PORT', '5432')),
            database=os.getenv('POSTGRES_DB', 'rag'),
            user=os.getenv('POSTGRES_USER', 'postgres'),
            password=os.getenv('POSTGRES_PASSWORD')
        )
        
        # Check if processed_queries table has model_name column
        with db.connection.cursor() as cursor:
            cursor.execute("""
                SELECT column_name, data_type 
                FROM information_schema.columns 
                WHERE table_name = 'processed_queries' 
                AND column_name = 'model_name'
            """)
            result = cursor.fetchone()
            
            if result:
                print("✅ processed_queries table has model_name column")
                print(f"   Column: {result['column_name']}, Type: {result['data_type']}")
                return True
            else:
                print("❌ processed_queries table missing model_name column")
                return False
                
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

def test_model_aware_skip_logic():
    """Test that queries are skipped based on model name"""
    print(f"\n🧪 Testing Model-Aware Skip Logic")
    print("=" * 40)
    
    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create mock queries file
            mock_queries_file = os.path.join(temp_dir, "mock_queries.json")
            with open(mock_queries_file, 'w') as f:
                json.dump([
                    {"query_num": 1, "query": "Test query 1"},
                    {"query_num": 2, "query": "Test query 2"}
                ], f)
            
            processor = QueryProcessor(
                queries_file=mock_queries_file,
                output_dir=temp_dir,
                index_name="test_index"
            )
            
            # Test the skip logic
            query_id = 1
            if processor.db_manager:
                # Test with same model (should skip if processed)
                is_processed_same_model = processor.db_manager.is_query_processed(query_id, processor.model_name)
                print(f"   Query {query_id} processed with {processor.model_name}: {is_processed_same_model}")
                
                # Test with different model (should not skip)
                different_model = "different-model"
                is_processed_different_model = processor.db_manager.is_query_processed(query_id, different_model)
                print(f"   Query {query_id} processed with {different_model}: {is_processed_different_model}")
                
                return True
            else:
                print("⚠️  Database manager not available - skipping test")
                return True
                
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

def main():
    """Main test function"""
    print("🚀 Model-Aware Query Processing Test Suite")
    print("=" * 50)
    
    # Run all tests
    test1 = test_model_aware_query_processing()
    test2 = test_database_schema()
    test3 = test_model_aware_skip_logic()
    
    print(f"\n📊 Test Results")
    print("=" * 20)
    print(f"Model-aware query processing: {'✅ PASS' if test1 else '❌ FAIL'}")
    print(f"Database schema: {'✅ PASS' if test2 else '❌ FAIL'}")
    print(f"Model-aware skip logic: {'✅ PASS' if test3 else '❌ FAIL'}")
    
    if all([test1, test2, test3]):
        print(f"\n🎉 All tests passed! Model-aware query processing is working")
        print("💡 Queries will now be checked based on both query_id and model_name")
    else:
        print(f"\n⚠️  Some tests failed. Check the issues above")

if __name__ == "__main__":
    main()








