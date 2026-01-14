#!/usr/bin/env python3
"""
Test script to verify model_name consistency in database_manager
"""

from database_manager import DatabaseManager
import os
import tempfile

def test_model_consistency():
    """Test that model_name is consistently added to both tables"""
    print("🧪 Testing Model Name Consistency")
    print("=" * 50)
    
    try:
        # Initialize database manager
        db = DatabaseManager(
            host=os.getenv('POSTGRES_HOST', 'localhost'),
            port=int(os.getenv('POSTGRES_PORT', '5432')),
            database=os.getenv('POSTGRES_DB', 'rag'),
            user=os.getenv('POSTGRES_USER', 'postgres'),
            password=os.getenv('POSTGRES_PASSWORD')
        )
        
        print("✅ Database connection established")
        
        # Create a temporary test file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as temp_file:
            temp_file.write("This is a test file for model consistency testing.")
            temp_file_path = temp_file.name
        
        test_filename = "test_model_consistency.txt"
        test_model = "Test-Model-v1.0"
        
        print(f"\n📝 Testing with file: {test_filename}")
        print(f"🤖 Testing with model: {test_model}")
        
        # Test 1: Check if file is indexed (should be False)
        print("\n1️⃣ Testing is_file_indexed:")
        is_indexed = db.is_file_indexed(test_filename, test_model)
        print(f"   Result: {'SKIP' if is_indexed else 'PROCESS'}")
        
        # Test 2: Mark file as indexed with model_name
        print("\n2️⃣ Testing mark_file_as_indexed:")
        success = db.mark_file_as_indexed(
            filename=test_filename,
            file_path=temp_file_path,
            total_chunks=1,
            file_type='txt',
            model_name=test_model,
            metadata={'test': True}
        )
        print(f"   Result: {'SUCCESS' if success else 'FAILED'}")
        
        # Test 3: Check if file is indexed again (should be True)
        print("\n3️⃣ Testing is_file_indexed after indexing:")
        is_indexed_after = db.is_file_indexed(test_filename, test_model)
        print(f"   Result: {'SKIP' if is_indexed_after else 'PROCESS'}")
        
        # Test 4: Check indexed_files table
        print("\n4️⃣ Checking indexed_files table:")
        with db.connection.cursor() as cursor:
            cursor.execute("""
                SELECT filename, model_name, status, total_chunks 
                FROM indexed_files 
                WHERE filename = %s AND model_name = %s
            """, (test_filename, test_model))
            result = cursor.fetchone()
            if result:
                print(f"   ✅ Found in indexed_files: {result['filename']} - {result['model_name']} - {result['status']}")
            else:
                print("   ❌ Not found in indexed_files")
        
        # Test 5: Check indexing_log table
        print("\n5️⃣ Checking indexing_log table:")
        with db.connection.cursor() as cursor:
            cursor.execute("""
                SELECT filename, action, status, model_name, message 
                FROM indexing_log 
                WHERE filename = %s AND model_name = %s
                ORDER BY created_at DESC
                LIMIT 3
            """, (test_filename, test_model))
            results = cursor.fetchall()
            if results:
                print(f"   ✅ Found {len(results)} entries in indexing_log:")
                for log in results:
                    print(f"     {log['action']} - {log['status']} - {log['message']}")
            else:
                print("   ❌ Not found in indexing_log")
        
        # Test 6: Test with different model (should process again)
        print("\n6️⃣ Testing with different model:")
        different_model = "Different-Model-v2.0"
        is_indexed_different = db.is_file_indexed(test_filename, different_model)
        print(f"   Result: {'SKIP' if is_indexed_different else 'PROCESS'}")
        
        # Test 7: Get progress by model
        print("\n7️⃣ Testing get_progress_by_model:")
        progress = db.get_progress_by_model(test_model)
        if progress:
            print(f"   Model: {progress['model_name']}")
            print(f"   Files: {progress['total_files']}")
            print(f"   Chunks: {progress['total_chunks']}")
        
        # Clean up
        print("\n8️⃣ Cleaning up test data:")
        removed = db.remove_indexed_file(test_filename, test_model)
        print(f"   Cleanup: {'SUCCESS' if removed else 'FAILED'}")
        
        # Remove temp file
        os.unlink(temp_file_path)
        
        db.close()
        print("\n✅ Model consistency test completed")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        print("💡 Make sure PostgreSQL is running and credentials are correct")

if __name__ == "__main__":
    test_model_consistency()
