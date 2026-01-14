#!/usr/bin/env python3
"""
Test script for Qwen embedding model

This script tests if the Qwen/Qwen3-Embedding-0.6B model works correctly.
"""

import torch
from sentence_transformers import SentenceTransformer
import time

def test_qwen_model():
    """Test the Qwen embedding model"""
    print("🧪 Testing Qwen/Qwen3-Embedding-0.6B Model")
    print("=" * 50)
    
    try:
        # Check device
        device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"🖥️  Device: {device}")
        
        # Try to load Qwen model
        MODEL_NAME = "Qwen/Qwen3-Embedding-0.6B"
        print(f"📥 Loading model: {MODEL_NAME}")
        print("   (This may take a few minutes on first run...)")
        
        start_time = time.time()
        model = SentenceTransformer(MODEL_NAME, device=device)
        load_time = time.time() - start_time
        
        print(f"✅ Model loaded successfully in {load_time:.1f} seconds")
        
        # Test with various text types from doc files
        test_texts = [
            # Regular text
            "George Washington was the first president of the United States.",
            
            # Search result snippet
            "During the Revolutionary War, General George Washington was an avid user of intelligence gathering techniques.",
            
            # JSON-like structure from doc files
            '{"url": "/url?q=https://example.com", "snippet": "This is a sample snippet from search results", "title": "Sample Title"}',
            
            # Jeopardy format
            '{"category": "HISTORIC AMERICANS", "question": "This future Treasury Secretary served as Washington\'s private secretary", "answer": "Alexander Hamilton"}',
            
            # Long text chunk
            "The first U.S. secretary of the Treasury, Alexander Hamilton (1755-1804) was instrumental in establishing the financial foundation of the new nation. In March 1776 he became captain of a company of artillery and, a year later, Hamilton's ability was apparent, and he became one of Washington's most trusted advisors during the American Revolution."
        ]
        
        print(f"\n🔍 Testing embeddings with {len(test_texts)} sample texts:")
        
        for i, text in enumerate(test_texts, 1):
            print(f"\n   Test {i}: {text[:60]}...")
            
            start_time = time.time()
            embedding = model.encode(text, convert_to_tensor=False)
            embed_time = time.time() - start_time
            
            if hasattr(embedding, 'tolist'):
                embedding = embedding.tolist()
            
            print(f"      ✅ Embedding generated in {embed_time:.3f}s")
            print(f"      📏 Dimension: {len(embedding)}")
            print(f"      🔢 Sample values: [{embedding[0]:.4f}, {embedding[1]:.4f}, ..., {embedding[-1]:.4f}]")
            
            # Check for valid embedding
            if len(embedding) == 0:
                print(f"      ❌ Empty embedding!")
                return False
            
            if all(v == 0 for v in embedding):
                print(f"      ❌ All-zero embedding!")
                return False
        
        print(f"\n🎉 All tests passed!")
        print(f"✅ Qwen model is working correctly")
        print(f"📊 Model info:")
        print(f"   - Model: {MODEL_NAME}")
        print(f"   - Dimension: {len(embedding)}")
        print(f"   - Device: {device}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing Qwen model: {e}")
        print(f"\n💡 Possible solutions:")
        print(f"   1. Check internet connection (model needs to download)")
        print(f"   2. Install/update sentence-transformers: pip install -U sentence-transformers")
        print(f"   3. Try with different model if Qwen is not available")
        return False

def compare_with_e5_model():
    """Compare Qwen with E5 model for reference"""
    print(f"\n🔄 Comparing with E5-large-v2 model:")
    
    try:
        # Load E5 model for comparison
        e5_model = SentenceTransformer("intfloat/e5-large-v2")
        qwen_model = SentenceTransformer("Qwen/Qwen3-Embedding-0.6B")
        
        test_text = "Alexander Hamilton served as George Washington's secretary during the Revolutionary War."
        
        # E5 embedding (with passage prefix)
        e5_embedding = e5_model.encode(f"passage: {test_text}", convert_to_tensor=False)
        if hasattr(e5_embedding, 'tolist'):
            e5_embedding = e5_embedding.tolist()
        
        # Qwen embedding (direct text)
        qwen_embedding = qwen_model.encode(test_text, convert_to_tensor=False)
        if hasattr(qwen_embedding, 'tolist'):
            qwen_embedding = qwen_embedding.tolist()
        
        print(f"   📊 E5-large-v2 dimension: {len(e5_embedding)}")
        print(f"   📊 Qwen dimension: {len(qwen_embedding)}")
        print(f"   ✅ Both models working correctly")
        
        return True
        
    except Exception as e:
        print(f"   ⚠️  Comparison failed: {e}")
        return False

if __name__ == "__main__":
    success = test_qwen_model()
    
    if success:
        compare_with_e5_model()
        print(f"\n🚀 Ready to run qwen_doc_indexer.py!")
    else:
        print(f"\n❌ Please fix the issues before running the indexer.")
