#!/usr/bin/env python3
"""
Test script to verify the new file checking logic
"""

from database_manager import DatabaseManager
import os

def test_new_logic():
    """Test the new file checking logic"""
    print("🧪 Testing New File Checking Logic")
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
        
        # Test file checking with different scenarios
        test_cases = [
            ("doc_1.txt", "Qwen/Qwen3-Embedding-0.6B"),
            ("doc_1.txt", "intfloat/e5-large-v2"),
            ("doc_99999.txt", "Qwen/Qwen3-Embedding-0.6B"),  # Non-existent file
        ]
        
        print("\n🔍 Testing file checking logic:")
        for filename, model_name in test_cases:
            print(f"\n   Testing: {filename} with {model_name}")
            is_indexed = db.is_file_indexed(filename, model_name)
            print(f"   Result: {'SKIP' if is_indexed else 'PROCESS'}")
        
        # Show current database status
        print("\n📊 Current Database Status:")
        stats = db.get_indexing_stats()
        print(f"   Total files: {stats.get('total_files', 0)}")
        
        files_by_model = stats.get('files_by_model', [])
        if files_by_model:
            print("   Files by model:")
            for model in files_by_model:
                print(f"     {model.get('model_name', 'unknown')}: {model.get('count', 0)} files")
        
        # Test progress tracking
        print("\n🤖 Progress by Model:")
        all_models = db.get_progress_by_model()
        for model in all_models:
            print(f"   {model['model_name']}: {model['total_files']} files")
        
        # Test indexing log
        print("\n📝 Recent Indexing Log:")
        recent_logs = db.get_indexing_log_by_model("Qwen/Qwen3-Embedding-0.6B", limit=3)
        for log in recent_logs:
            print(f"   {log['filename']} - {log['action']} - {log['status']} - {log['created_at']}")
        
        db.close()
        print("\n✅ New logic test completed")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        print("💡 Make sure PostgreSQL is running and credentials are correct")

if __name__ == "__main__":
    test_new_logic()

