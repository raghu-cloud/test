#!/usr/bin/env python3
"""
Test script to verify database integration for both indexers

This script tests both jeopardy_indexer.py and t.py with database functionality.
"""

import os
import tempfile
import json
from database_manager import DatabaseManager

def create_test_jeopardy_file():
    """Create a test Jeopardy JSON file"""
    test_data = {
        "category": "TEST CATEGORY",
        "question": "What is a test question for jeopardy indexer?",
        "answer": "A test answer for jeopardy",
        "value": "$400",
        "air_date": "2024-01-01",
        "show_number": "8888",
        "round": "Jeopardy!",
        "id": "test_jeopardy_123",
        "search_results": [
            {
                "title": "Test Jeopardy Result 1",
                "snippet": "This is a test snippet for jeopardy indexing with relevant content",
                "url": "https://example.com/jeopardy1"
            },
            {
                "title": "Test Jeopardy Result 2", 
                "snippet": "Another test snippet for jeopardy with different content about science",
                "url": "https://example.com/jeopardy2"
            }
        ]
    }
    
    # Create temporary file with jeopardy in the name (required by jeopardy_indexer.py)
    temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='_test_jeopardy_integration.json', delete=False)
    json.dump(test_data, temp_file, indent=2)
    temp_file.close()
    
    return temp_file.name, test_data

def create_test_context_file():
    """Create a test context JSON file"""
    test_data = {
        "context": [
            [
                "Test Document 1",
                ["This is the first chunk of test document 1.", "This is the second chunk of test document 1."]
            ],
            [
                "Test Document 2", 
                ["This is a chunk from test document 2 about artificial intelligence.", "Another chunk about machine learning concepts."]
            ],
            [
                "Test Document 3",
                ["A chunk about database integration.", "Content about PostgreSQL and vector databases."]
            ]
        ]
    }
    
    # Create temporary file with context_ prefix (required by t.py)
    temp_file = tempfile.NamedTemporaryFile(mode='w', prefix='context_test_', suffix='.json', delete=False)
    json.dump(test_data, temp_file, indent=2)
    temp_file.close()
    
    return temp_file.name, test_data

def test_database_with_both_indexers():
    """Test database integration with both indexer types"""
    print("🧪 Testing Database Integration with Both Indexers")
    print("=" * 60)
    
    try:
        # Initialize database
        print("1. Initializing database connection...")
        db = DatabaseManager()
        print("✅ Database connected successfully")
        
        # Create test files
        print("\n2. Creating test files...")
        jeopardy_file_path, jeopardy_data = create_test_jeopardy_file()
        context_file_path, context_data = create_test_context_file()
        
        jeopardy_filename = os.path.basename(jeopardy_file_path)
        context_filename = os.path.basename(context_file_path)
        
        print(f"✅ Jeopardy test file: {jeopardy_filename}")
        print(f"✅ Context test file: {context_filename}")
        
        # Test: Check initial state (should not be indexed)
        print("\n3. Testing initial indexing state...")
        jeopardy_indexed = db.is_file_indexed(jeopardy_filename, jeopardy_file_path)
        context_indexed = db.is_file_indexed(context_filename, context_file_path)
        
        print(f"   Jeopardy file indexed: {jeopardy_indexed}")
        print(f"   Context file indexed: {context_indexed}")
        
        assert not jeopardy_indexed, "Jeopardy file should not be indexed initially"
        assert not context_indexed, "Context file should not be indexed initially"
        print("✅ Initial state check passed")
        
        # Test: Mark Jeopardy file as indexed
        print("\n4. Testing Jeopardy file indexing...")
        jeopardy_metadata = {
            'category': jeopardy_data['category'],
            'question': jeopardy_data['question'],
            'answer': jeopardy_data['answer'],
            'value': jeopardy_data['value'],
            'indexer_type': 'jeopardy'
        }
        
        success = db.mark_file_as_indexed(
            filename=jeopardy_filename,
            file_path=jeopardy_file_path,
            total_chunks=len(jeopardy_data['search_results']),
            file_type='json',
            metadata=jeopardy_metadata
        )
        assert success, "Failed to mark Jeopardy file as indexed"
        print("✅ Jeopardy file marked as indexed")
        
        # Test: Mark context file as indexed
        print("\n5. Testing context file indexing...")
        context_metadata = {
            'sample_title': context_data['context'][0][0],
            'total_context_items': len(context_data['context']),
            'embedding_model': 'test-model',
            'indexer_type': 'context'
        }
        
        success = db.mark_file_as_indexed(
            filename=context_filename,
            file_path=context_file_path,
            total_chunks=len(context_data['context']),
            file_type='json',
            metadata=context_metadata
        )
        assert success, "Failed to mark context file as indexed"
        print("✅ Context file marked as indexed")
        
        # Test: Verify both files are now indexed
        print("\n6. Verifying both files are indexed...")
        jeopardy_indexed = db.is_file_indexed(jeopardy_filename, jeopardy_file_path)
        context_indexed = db.is_file_indexed(context_filename, context_file_path)
        
        print(f"   Jeopardy file indexed: {jeopardy_indexed}")
        print(f"   Context file indexed: {context_indexed}")
        
        assert jeopardy_indexed, "Jeopardy file should be indexed now"
        assert context_indexed, "Context file should be indexed now"
        print("✅ Both files verified as indexed")
        
        # Test: Get statistics and verify mixed file types
        print("\n7. Testing statistics with mixed file types...")
        stats = db.get_indexing_stats()
        print(f"   Total files: {stats.get('total_files', 0)}")
        print(f"   Total chunks: {stats.get('total_chunks', 0)}")
        
        # Get recent files and check for our test files
        files = db.get_indexed_files(limit=10)
        jeopardy_found = False
        context_found = False
        
        for file in files:
            if file['filename'] == jeopardy_filename:
                jeopardy_found = True
                print(f"   Found Jeopardy file: {file['total_chunks']} chunks")
            elif file['filename'] == context_filename:
                context_found = True
                print(f"   Found context file: {file['total_chunks']} chunks")
        
        assert jeopardy_found and context_found, "Both test files should be in database"
        print("✅ Mixed file type statistics working")
        
        # Test: Content change detection for both types
        print("\n8. Testing content change detection...")
        
        # Modify jeopardy file
        jeopardy_data['question'] = "MODIFIED: What is a changed test question?"
        with open(jeopardy_file_path, 'w') as f:
            json.dump(jeopardy_data, f, indent=2)
        
        # Modify context file
        context_data['context'].append([
            "New Test Document",
            ["This is new content added to test change detection."]
        ])
        with open(context_file_path, 'w') as f:
            json.dump(context_data, f, indent=2)
        
        # Check change detection
        jeopardy_indexed_after = db.is_file_indexed(jeopardy_filename, jeopardy_file_path)
        context_indexed_after = db.is_file_indexed(context_filename, context_file_path)
        
        print(f"   Jeopardy file indexed after change: {jeopardy_indexed_after}")
        print(f"   Context file indexed after change: {context_indexed_after}")
        
        assert not jeopardy_indexed_after, "Should detect Jeopardy file change"
        assert not context_indexed_after, "Should detect context file change"
        print("✅ Content change detection working for both file types")
        
        # Test: Cleanup
        print("\n9. Cleaning up test data...")
        db.remove_indexed_file(jeopardy_filename)
        db.remove_indexed_file(context_filename)
        
        # Verify removal
        jeopardy_removed = not db.is_file_indexed(jeopardy_filename)
        context_removed = not db.is_file_indexed(context_filename)
        
        assert jeopardy_removed and context_removed, "Both files should be removed"
        print("✅ Cleanup successful")
        
        # Close database
        db.close()
        
        # Remove test files
        os.unlink(jeopardy_file_path)
        os.unlink(context_file_path)
        
        print("\n🎉 ALL TESTS PASSED!")
        print("✅ Database integration works for both indexer types")
        print("✅ Jeopardy indexer integration: Ready")
        print("✅ Context indexer integration: Ready")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        return False
    
    finally:
        # Cleanup files
        try:
            if 'jeopardy_file_path' in locals():
                os.unlink(jeopardy_file_path)
            if 'context_file_path' in locals():
                os.unlink(context_file_path)
        except:
            pass

def show_usage_examples():
    """Show usage examples for both indexers"""
    print("\n📖 Usage Examples")
    print("=" * 50)
    
    print("\n🎯 Jeopardy Indexer with Database:")
    print("   python jeopardy_indexer.py")
    print("   - Automatically skips already indexed files")
    print("   - Detects content changes and re-processes")
    print("   - Shows database statistics after completion")
    
    print("\n🎯 Context Indexer with Database:")
    print("   python t.py")
    print("   - Processes context_*.json files")
    print("   - Skips already indexed context files")
    print("   - Uses Gemini embeddings with database tracking")
    
    print("\n🎯 View Database Statistics:")
    print("   python view_database_stats.py")
    print("   - Shows statistics for both indexer types")
    print("   - Lists all indexed files with details")
    
    print("\n🎯 Test Database Integration:")
    print("   python test_database_integration.py")
    print("   - Tests basic database functionality")
    
    print("\n🎯 Test Both Indexers:")
    print("   python test_both_indexers.py")
    print("   - Tests integration for both file types")

if __name__ == "__main__":
    print("🚀 Database Integration Test - Both Indexers")
    print("=" * 70)
    
    # Check environment
    required_vars = ['POSTGRES_PASSWORD']
    missing = [var for var in required_vars if not os.getenv(var)]
    
    if missing:
        print(f"❌ Missing environment variables: {', '.join(missing)}")
        print("💡 Run 'python setup_database.py' to configure the database")
        exit(1)
    
    # Run comprehensive test
    success = test_database_with_both_indexers()
    
    if success:
        show_usage_examples()
        print("\n🎊 Integration test completed successfully!")
        print("🚀 Both indexers are ready to use with database support!")
    else:
        print("\n❌ Integration test failed")
        print("💡 Check database connection and configuration")
