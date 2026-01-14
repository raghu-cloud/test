#!/usr/bin/env python3
"""
Test script for query processing

This script tests the query processing with a few sample queries first.
"""

import json
import os
from vecx.vectorx import VectorX
from sentence_transformers import SentenceTransformer
import torch

def test_query_processing():
    """Test query processing with sample queries"""
    print("🧪 Testing Query Processing System")
    print("=" * 50)
    
    # Initialize components
    print("1. Initializing components...")
    
    # VectorX
    vx = VectorX(token="c24nnhui:0rvYe10p7JIGdayIKx55BJtdLfb4zydw:iw1")
    
    # Embedding model
    MODEL_NAME = "intfloat/e5-large-v2"
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"   Loading {MODEL_NAME} on {device}")
    embedding_model = SentenceTransformer(MODEL_NAME, device=device)
    
    # Get index
    try:
        index = vx.get_index(name="my_index2")
        print("✅ Connected to vector index")
    except Exception as e:
        print(f"❌ Error connecting to index: {e}")
        return False
    
    # Test queries (first few from the file)
    test_queries = [
        {
            "query_num": "1",
            "query": "In what year did the Green Giant make his national ad debut?"
        },
        {
            "query_num": "10", 
            "query": "In what year was 111 Huntington Avenue completed?"
        },
        {
            "query_num": "100",
            "query": "What responsibilities did Alexander Hamilton hold during George Washington's presidency?"
        }
    ]
    
    print(f"\n2. Testing {len(test_queries)} sample queries...")
    
    for query_data in test_queries:
        query_num = query_data['query_num']
        query_text = query_data['query']
        
        print(f"\n🔍 Query {query_num}: {query_text}")
        
        try:
            # Generate query embedding
            prefixed_query = f"query: {query_text}"
            query_vector = embedding_model.encode(prefixed_query, convert_to_tensor=False)
            
            if hasattr(query_vector, 'tolist'):
                query_vector = query_vector.tolist()
            
            # Search
            results = index.query(
                vector=query_vector,
                top_k=5
            )
            
            print(f"   📊 Found {len(results)} results:")
            
            # Extract and display results
            doc_names = []
            for i, result in enumerate(results, 1):
                meta = result.get('meta', {})
                similarity = result.get('similarity', 0)
                
                # Get document identifier
                filename = meta.get('filename', 'unknown')
                title = meta.get('title', 'No title')
                text_preview = meta.get('text', '')[:100] + "..." if meta.get('text') else ''
                
                doc_name = os.path.splitext(filename)[0] if filename != 'unknown' else f'doc_{i}'
                doc_names.append(doc_name)
                
                print(f"      {i}. {doc_name}")
                print(f"         Title: {title}")
                print(f"         Similarity: {similarity:.4f}")
                print(f"         Preview: {text_preview}")
                print()
            
            # Show what would be in the submission file
            result_format = {
                "query": query_text,
                "response": doc_names
            }
            
            print(f"   📝 Submission format:")
            print(f"      {json.dumps(result_format, indent=6)}")
            
        except Exception as e:
            print(f"   ❌ Error processing query: {e}")
    
    print("\n✅ Test completed!")
    return True

def check_index_stats():
    """Check index statistics"""
    print("\n📊 Checking Index Statistics")
    print("=" * 40)
    
    try:
        vx = VectorX(token="c24nnhui:0rvYe10p7JIGdayIKx55BJtdLfb4zydw:iw1")
        index = vx.get_index(name="my_index2")
        
        # Try to get some sample data
        dummy_vector = [0.0] * 1024
        results = index.query(vector=dummy_vector, top_k=10)
        
        print(f"✅ Index contains data")
        print(f"   Sample results: {len(results)}")
        
        if results:
            sample = results[0]
            meta = sample.get('meta', {})
            print(f"   Sample metadata keys: {list(meta.keys())}")
            print(f"   Sample filename: {meta.get('filename', 'N/A')}")
            print(f"   Sample title: {meta.get('title', 'N/A')}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error checking index: {e}")
        return False

if __name__ == "__main__":
    print("🎯 Query Processing Test")
    print("=" * 30)
    
    # Check index first
    if check_index_stats():
        # Run query tests
        test_query_processing()
    else:
        print("💡 Make sure you've run t.py to index the context files first")
