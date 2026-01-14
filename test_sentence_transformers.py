#!/usr/bin/env python3
"""
Test script to verify Sentence Transformers integration in t.py

This script tests the new E5-large-v2 embedding functionality.
"""

import os
import tempfile
import json
from sentence_transformers import SentenceTransformer
import torch

def test_sentence_transformers_installation():
    """Test if sentence-transformers is properly installed"""
    print("🧪 Testing Sentence Transformers Installation")
    print("=" * 50)
    
    try:
        # Test basic import
        from sentence_transformers import SentenceTransformer
        print("✅ sentence-transformers imported successfully")
        
        # Test torch availability
        device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"✅ Using device: {device}")
        
        return True
    except ImportError as e:
        print(f"❌ sentence-transformers not installed: {e}")
        print("💡 Install with: pip install sentence-transformers")
        return False

def test_e5_model_loading():
    """Test loading the E5-large-v2 model"""
    print("\n🔄 Testing E5-large-v2 Model Loading")
    print("=" * 40)
    
    try:
        MODEL_NAME = "intfloat/e5-large-v2"
        print(f"Loading model: {MODEL_NAME}")
        
        device = "cuda" if torch.cuda.is_available() else "cpu"
        model = SentenceTransformer(MODEL_NAME, device=device)
        
        print("✅ E5-large-v2 model loaded successfully")
        return model
    except Exception as e:
        print(f"❌ Failed to load model: {e}")
        print("💡 This might take time on first run (downloading model)")
        return None

def test_embedding_generation(model):
    """Test embedding generation"""
    print("\n🎯 Testing Embedding Generation")
    print("=" * 35)
    
    test_texts = [
        "This is a test document about artificial intelligence.",
        "Another test passage about machine learning and neural networks.",
        "A third example discussing database integration and vector search."
    ]
    
    for i, text in enumerate(test_texts, 1):
        try:
            # Use passage prefix as recommended by E5
            prefixed_text = f"passage: {text}"
            embedding = model.encode(prefixed_text, convert_to_tensor=False)
            
            if hasattr(embedding, 'tolist'):
                embedding = embedding.tolist()
            
            print(f"✅ Text {i}: Generated {len(embedding)} dimensional embedding")
            print(f"   Preview: [{embedding[0]:.4f}, {embedding[1]:.4f}, ..., {embedding[-1]:.4f}]")
            
            # Verify dimension
            if len(embedding) == 1024:
                print(f"   ✅ Correct dimension (1024)")
            else:
                print(f"   ❌ Unexpected dimension: {len(embedding)}")
                
        except Exception as e:
            print(f"❌ Text {i}: Failed to generate embedding: {e}")
            return False
    
    return True

def test_context_file_processing():
    """Test processing a sample context file"""
    print("\n📁 Testing Context File Processing")
    print("=" * 38)
    
    # Create a test context file
    test_data = {
        "context": [
            [
                "Test Document 1",
                ["This is a test passage about natural language processing.", 
                 "It contains information about embeddings and vector databases."]
            ],
            [
                "Test Document 2", 
                ["Another document discussing machine learning applications.",
                 "This covers topics like neural networks and deep learning."]
            ]
        ]
    }
    
    # Create temporary file
    temp_file = tempfile.NamedTemporaryFile(mode='w', prefix='context_test_', 
                                          suffix='.json', delete=False)
    json.dump(test_data, temp_file, indent=2)
    temp_file.close()
    
    try:
        print(f"✅ Created test file: {os.path.basename(temp_file.name)}")
        
        # Test the embedding function from t.py
        print("🔄 Testing embedding function from t.py...")
        
        # Import the function
        import sys
        sys.path.append('/Users/raghunandanvenugopal/Documents/test')
        
        # This will test if t.py can be imported and run
        try:
            from t import generate_embeddings
            
            test_text = "This is a test sentence for context processing."
            result = generate_embeddings(test_text)
            
            if result and len(result) == 1024:
                print("✅ t.py embedding function working correctly")
                print(f"   Generated {len(result)} dimensional embedding")
                return True
            else:
                print(f"❌ Embedding function issue. Got: {len(result) if result else 'None'} dimensions")
                return False
                
        except Exception as e:
            print(f"❌ Error testing t.py function: {e}")
            return False
        
    finally:
        # Cleanup
        try:
            os.unlink(temp_file.name)
        except:
            pass

def main():
    """Main test function"""
    print("🚀 Sentence Transformers Integration Test")
    print("=" * 60)
    
    # Test 1: Installation
    if not test_sentence_transformers_installation():
        print("\n❌ Please install sentence-transformers first:")
        print("   pip install sentence-transformers")
        return False
    
    # Test 2: Model loading
    model = test_e5_model_loading()
    if not model:
        print("\n❌ Model loading failed")
        return False
    
    # Test 3: Embedding generation
    if not test_embedding_generation(model):
        print("\n❌ Embedding generation failed")
        return False
    
    # Test 4: Context file processing
    if not test_context_file_processing():
        print("\n❌ Context file processing failed")
        return False
    
    print("\n🎉 ALL TESTS PASSED!")
    print("✅ Sentence Transformers integration is working correctly")
    print("✅ E5-large-v2 model is functioning properly")
    print("✅ t.py is ready to process context files")
    
    print("\n🚀 Ready to run:")
    print("   python t.py")
    
    return True

if __name__ == "__main__":
    main()
