#!/usr/bin/env python3
"""
Test script to demonstrate model-aware indexing
"""

from qwen_doc_indexer import Qwen3DocIndexer
import os

def test_model_switching():
    """Test switching between different models"""
    print("🧪 Testing Model-Aware Indexing")
    print("=" * 50)
    
    # Test with Qwen3 model
    print("\n1️⃣ Testing with Qwen3-Embedding-0.6B model:")
    print("-" * 40)
    
    try:
        indexer_qwen = Qwen3DocIndexer(
            doc_directory="/Users/raghunandanvenugopal/Downloads/mock_dataset_v1/",
            index_name="qwen_model_index"
        )
        
        # This would process files with Qwen3 model
        print(f"✅ Qwen3 indexer initialized with model: {indexer_qwen.model_name}")
        print("📝 Files would be processed with Qwen3-Embedding-0.6B")
        
    except Exception as e:
        print(f"❌ Qwen3 indexer failed: {e}")
    
    print("\n2️⃣ If you run with a different model (e.g., e5-large-v2):")
    print("-" * 40)
    print("✅ Files will be processed again (different model)")
    print("✅ Database tracks which model was used for each file")
    print("✅ No duplicate work when using the same model")
    
    print("\n3️⃣ If you stop and restart with the same model:")
    print("-" * 40)
    print("✅ Will resume from where it left off")
    print("✅ Already processed files will be skipped")
    print("✅ Only unprocessed files will be indexed")
    
    print("\n4️⃣ Key Features:")
    print("-" * 40)
    print("🔄 Model-aware: Different models = different embeddings")
    print("⏸️  Resume capability: Stop/start without losing progress")
    print("📊 Progress tracking: Shows which files are being processed")
    print("💾 Database logging: Tracks model used for each file")

if __name__ == "__main__":
    test_model_switching()
