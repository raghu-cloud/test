from vecx.vectorx import VectorX
import json
import time
from sentence_transformers import SentenceTransformer
import torch

# Initialize VectorX client
vx = VectorX(token="c24nnhui:0rvYe10p7JIGdayIKx55BJtdLfb4zydw:iw1")

# Initialize the same Hugging Face embedding model
MODEL_NAME = "intfloat/e5-large-v2"
print(f"Loading embedding model: {MODEL_NAME}")

device = "cuda" if torch.cuda.is_available() else "cpu"
print(f"Using device: {device}")

embedding_model = SentenceTransformer(MODEL_NAME, device=device)

def generate_query_embedding(text):
    """Generate embeddings for query text using E5-large-v2 model"""
    try:
        # For queries, we use "query:" prefix
        prefixed_text = f"query: {text}"
        
        # Generate embedding
        embedding_vector = embedding_model.encode(prefixed_text, convert_to_tensor=False)
        
        # Convert to list if numpy array
        if hasattr(embedding_vector, 'tolist'):
            embedding_vector = embedding_vector.tolist()
        
        return embedding_vector
        
    except Exception as e:
        print(f"Error generating query embedding: {e}")
        return None

def search_web_content(query_text, top_k=5):
    """Search web content in the vector index"""
    print(f"🔍 Searching web content for: '{query_text}'")
    
    # Generate embedding for query
    query_vector = generate_query_embedding(query_text)
    if query_vector is None:
        print("❌ Failed to generate query embedding")
        return
    
    print(f"✅ Generated query embedding with {len(query_vector)} dimensions")
    
    # Get index reference
    try:
        index = vx.get_index(name="web_index")
        
        # Perform query
        results = index.query(
            vector=query_vector,
            top_k=top_k,
            filter=[{"source": {"$eq": "web_scrape"}}]  # Filter for web content only
        )
        
        print(f"\n📊 Found {len(results)} results:")
        print("=" * 100)
        
        for i, result in enumerate(results, 1):
            print(f"\n{i}. 🌐 URL: {result['meta']['url']}")
            print(f"   📊 Similarity: {result['similarity']:.4f}")
            print(f"   📝 Text Preview: {result['meta']['text'][:200]}...")
            if len(result['meta']['text']) > 200:
                print("   " + "..." )
            print(f"   📄 Chunk: {result['meta']['chunk_index'] + 1}/{result['meta']['total_chunks']}")
            print(f"   📁 Source JSON: {result['meta']['source_json'].split('/')[-1]}")
            print("-" * 100)
            
    except Exception as e:
        print(f"❌ Search failed: {e}")

def search_by_url_domain(domain, top_k=10):
    """Search for content from a specific domain"""
    print(f"🔍 Searching content from domain: {domain}")
    
    try:
        index = vx.get_index(name="web_index")
        
        # This is a simple approach - in practice, you'd want to store domain separately
        # For now, we'll get all results and filter by URL
        results = index.query(
            vector=[0.0] * 1024,  # Dummy vector
            top_k=100,  # Get more results to filter
        )
        
        # Filter results by domain
        domain_results = [r for r in results if domain.lower() in r['meta']['url'].lower()][:top_k]
        
        print(f"\n📊 Found {len(domain_results)} results from {domain}:")
        print("=" * 100)
        
        for i, result in enumerate(domain_results, 1):
            print(f"\n{i}. 🌐 URL: {result['meta']['url']}")
            print(f"   📝 Text Preview: {result['meta']['text'][:150]}...")
            print(f"   📄 Chunk: {result['meta']['chunk_index'] + 1}/{result['meta']['total_chunks']}")
            print("-" * 100)
            
    except Exception as e:
        print(f"❌ Domain search failed: {e}")

def get_index_stats():
    """Get statistics about the web index"""
    try:
        index = vx.get_index(name="web_index")
        # Note: VectorX might not have a direct stats method, this is conceptual
        print("📊 Web Index Statistics:")
        print("-" * 50)
        print("Index: web_index")
        print("Dimension: 1024")
        print("Model: E5-large-v2")
        print("Content: Scraped web pages")
        
    except Exception as e:
        print(f"❌ Stats failed: {e}")

if __name__ == "__main__":
    print("🚀 Web Content Search Interface")
    print("=" * 50)
    
    # Example searches
    test_queries = [
        "artificial intelligence and machine learning",
        "web development best practices",
        "data science and analytics",
        "cloud computing services",
        "cybersecurity threats"
    ]
    
    print("\n🧪 Running test searches...")
    
    for query in test_queries:
        search_web_content(query, top_k=3)
        print("\n" + "="*100 + "\n")
    
    # Get index stats
    get_index_stats()
    
    print("\n💡 Usage examples:")
    print("- search_web_content('your query here', top_k=5)")
    print("- search_by_url_domain('example.com', top_k=10)")

