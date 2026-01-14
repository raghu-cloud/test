#!/usr/bin/env python3
"""
Test script for database integration

This script tests the database functionality without running the full indexer.
"""

import os
import tempfile
import json
from database_manager import DatabaseManager

def create_test_file():
    """Create a temporary test JSON file"""
    test_data = {
        "category": "TEST CATEGORY",
        "question": "What is a test question?",
        "answer": "A test answer",
        "value": "$200",
        "air_date": "2024-01-01",
        "show_number": "9999",
        "round": "Jeopardy!",
        "id": "test_123",
        "search_results": [
            {
                "title": "Test Result 1",
                "snippet": "This is a test snippet for indexing",
                "url": "https://example.com/test1"
            },
            {
                "title": "Test Result 2", 
                "snippet": "Another test snippet with different content",
                "url": "https://example.com/test2"
            }
        ]
    }
    
    # Create temporary file
    temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='_test_jeopardy.json', delete=False)
    json.dump(test_data, temp_file, indent=2)
    temp_file.close()
    
    return temp_file.name, test_data

def test_database_operations():
    """Test basic database operations"""
    print("🧪 Testing Database Operations")
    print("=" * 50)
    
    try:
        # Initialize database
        print("1. Initializing database connection...")
        db = DatabaseManager()
        print("✅ Database connected successfully")
        
        # Create test file
        print("\n2. Creating test file...")
        test_file_path, test_data = create_test_file()
        test_filename = os.path.basename(test_file_path)
        print(f"✅ Test file created: {test_filename}")
        
        # Test: Check if file is indexed (should be False initially)
        print("\n3. Testing file indexing check...")
        is_indexed = db.is_file_indexed(test_filename, test_file_path)
        print(f"   File indexed status: {is_indexed}")
        assert not is_indexed, "File should not be indexed initially"
        print("✅ Initial indexing check passed")
        
        # Test: Mark file as indexed
        print("\n4. Marking file as indexed...")
        metadata = {
            'category': test_data['category'],
            'question': test_data['question'],
            'answer': test_data['answer'],
            'value': test_data['value']
        }
        
        success = db.mark_file_as_indexed(
            filename=test_filename,
            file_path=test_file_path,
            total_chunks=len(test_data['search_results']),
            file_type='json',
            metadata=metadata
        )
        assert success, "Failed to mark file as indexed"
        print("✅ File marked as indexed successfully")
        
        # Test: Check if file is now indexed (should be True)
        print("\n5. Verifying file is now indexed...")
        is_indexed = db.is_file_indexed(test_filename, test_file_path)
        print(f"   File indexed status: {is_indexed}")
        assert is_indexed, "File should be indexed now"
        print("✅ File indexing verification passed")
        
        # Test: Get statistics
        print("\n6. Testing statistics retrieval...")
        stats = db.get_indexing_stats()
        print(f"   Total files: {stats.get('total_files', 0)}")
        print(f"   Total chunks: {stats.get('total_chunks', 0)}")
        assert stats.get('total_files', 0) >= 1, "Should have at least 1 file"
        print("✅ Statistics retrieval passed")
        
        # Test: Get indexed files
        print("\n7. Testing file listing...")
        files = db.get_indexed_files(limit=5)
        print(f"   Retrieved {len(files)} files")
        
        # Find our test file
        test_file_found = False
        for file in files:
            if file['filename'] == test_filename:
                test_file_found = True
                print(f"   Found test file: {file['filename']} ({file['total_chunks']} chunks)")
                break
        
        assert test_file_found, "Test file should be in the list"
        print("✅ File listing passed")
        
        # Test: Content change detection
        print("\n8. Testing content change detection...")
        
        # Modify the test file
        test_data['question'] = "What is a MODIFIED test question?"
        with open(test_file_path, 'w') as f:
            json.dump(test_data, f, indent=2)
        
        # Check if it detects the change
        is_indexed_after_change = db.is_file_indexed(test_filename, test_file_path)
        print(f"   File indexed after content change: {is_indexed_after_change}")
        assert not is_indexed_after_change, "Should detect content change"
        print("✅ Content change detection passed")
        
        # Test: Cleanup
        print("\n9. Cleaning up test data...")
        db.remove_indexed_file(test_filename)
        
        # Verify removal
        is_indexed_after_removal = db.is_file_indexed(test_filename)
        assert not is_indexed_after_removal, "File should be removed from database"
        print("✅ Cleanup passed")
        
        # Close database
        db.close()
        
        # Remove test file
        os.unlink(test_file_path)
        
        print("\n🎉 ALL TESTS PASSED!")
        print("✅ Database integration is working correctly")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        return False
    
    finally:
        # Cleanup
        try:
            if 'test_file_path' in locals():
                os.unlink(test_file_path)
        except:
            pass

def test_environment_setup():
    """Test if environment is properly configured"""
    print("🔧 Testing Environment Setup")
    print("=" * 40)
    
    required_vars = [
        'POSTGRES_HOST',
        'POSTGRES_PORT', 
        'POSTGRES_DB',
        'POSTGRES_USER',
        'POSTGRES_PASSWORD'
    ]
    
    missing_vars = []
    for var in required_vars:
        value = os.getenv(var)
        if value:
            # Don't print password
            display_value = "***" if "PASSWORD" in var else value
            print(f"✅ {var}: {display_value}")
        else:
            print(f"❌ {var}: Not set")
            missing_vars.append(var)
    
    if missing_vars:
        print(f"\n⚠️  Missing environment variables: {', '.join(missing_vars)}")
        print("💡 Run 'python setup_database.py' to configure the database")
        return False
    else:
        print("\n✅ All environment variables are set")
        return True

if __name__ == "__main__":
    print("🚀 Database Integration Test Suite")
    print("=" * 60)
    
    # Test environment setup
    env_ok = test_environment_setup()
    
    if env_ok:
        print("\n" + "=" * 60)
        # Test database operations
        db_ok = test_database_operations()
        
        if db_ok:
            print("\n🎊 Integration test completed successfully!")
            print("🚀 You can now run jeopardy_indexer.py with database support")
        else:
            print("\n❌ Database integration test failed")
    else:
        print("\n❌ Environment setup incomplete")
        print("💡 Please configure the database first")
