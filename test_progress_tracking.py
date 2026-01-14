#!/usr/bin/env python3
"""
Test script to demonstrate model-aware progress tracking
"""

from database_manager import DatabaseManager
import os

def test_progress_tracking():
    """Test model-aware progress tracking"""
    print("🧪 Testing Model-Aware Progress Tracking")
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
        
        # Get overall statistics
        print("\n📊 Overall Statistics:")
        stats = db.get_indexing_stats()
        print(f"   Total files: {stats.get('total_files', 0)}")
        print(f"   Total chunks: {stats.get('total_chunks', 0)}")
        
        # Show files by model
        files_by_model = stats.get('files_by_model', [])
        if files_by_model:
            print("\n🤖 Files by Model:")
            for model in files_by_model:
                print(f"   {model.get('model_name', 'unknown')}: {model.get('count', 0)} files")
        
        # Test progress tracking for specific models
        print("\n🔍 Progress by Model:")
        
        # Test with Qwen3 model
        qwen_progress = db.get_progress_by_model("Qwen/Qwen3-Embedding-0.6B")
        if qwen_progress:
            print(f"\n   Qwen3-Embedding-0.6B:")
            print(f"     Files: {qwen_progress.get('total_files', 0)}")
            print(f"     Chunks: {qwen_progress.get('total_chunks', 0)}")
            if qwen_progress.get('last_indexed'):
                print(f"     Last indexed: {qwen_progress['last_indexed']}")
        
        # Test with e5 model
        e5_progress = db.get_progress_by_model("intfloat/e5-large-v2")
        if e5_progress:
            print(f"\n   e5-large-v2:")
            print(f"     Files: {e5_progress.get('total_files', 0)}")
            print(f"     Chunks: {e5_progress.get('total_chunks', 0)}")
            if e5_progress.get('last_indexed'):
                print(f"     Last indexed: {e5_progress['last_indexed']}")
        
        # Get recent files with model information
        print("\n📁 Recent Files (with model info):")
        recent_files = db.get_indexed_files(limit=5)
        for file in recent_files:
            model_name = file.get('model_name', 'unknown')
            print(f"   {file['filename']} - {model_name} - {file['indexed_at']}")
        
        db.close()
        print("\n✅ Progress tracking test completed")
        
    except Exception as e:
        print(f"❌ Progress tracking test failed: {e}")
        print("💡 Make sure PostgreSQL is running and environment variables are set")

if __name__ == "__main__":
    test_progress_tracking()

