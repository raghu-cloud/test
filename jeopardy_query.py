from vecx.vectorx import VectorX
import json
from sentence_transformers import SentenceTransformer
import torch

# Initialize VectorX client
vx = VectorX(token="c24nnhui:0rvYe10p7JIGdayIKx55BJtdLfb4zydw:iw1")

# Initialize the same embedding model
MODEL_NAME = "intfloat/e5-large-v2"
print(f"Loading embedding model: {MODEL_NAME}")

device = "cuda" if torch.cuda.is_available() else "cpu"
print(f"Using device: {device}")

embedding_model = SentenceTransformer(MODEL_NAME, device=device)

def generate_query_embedding(text):
    """Generate embeddings for query text"""
    try:
        prefixed_text = f"query: {text}"
        embedding_vector = embedding_model.encode(prefixed_text, convert_to_tensor=False)
        
        if hasattr(embedding_vector, 'tolist'):
            embedding_vector = embedding_vector.tolist()
        
        return embedding_vector
        
    except Exception as e:
        print(f"Error generating query embedding: {e}")
        return None

def search_jeopardy(query_text, top_k=10, category_filter=None, value_filter=None):
    """Search Jeopardy content with optional filters"""
    print(f"🔍 Searching Jeopardy: '{query_text}'")
    
    # Generate embedding for query
    query_vector = generate_query_embedding(query_text)
    if query_vector is None:
        print("❌ Failed to generate query embedding")
        return
    
    print(f"✅ Generated query embedding with {len(query_vector)} dimensions")
    
    try:
        index = vx.get_index(name="jeopardy_index")
        
        # Build filters
        filters = [{"source": {"$eq": "jeopardy"}}]
        
        if category_filter:
            filters.append({"category": {"$eq": category_filter}})
        
        if value_filter:
            filters.append({"value": {"$eq": value_filter}})
        
        # Perform query
        results = index.query(
            vector=query_vector,
            top_k=top_k,
            filter=filters if len(filters) > 1 else filters[0]
        )
        
        print(f"\n📊 Found {len(results)} results:")
        print("=" * 120)
        
        for i, result in enumerate(results, 1):
            meta = result['meta']
            print(f"\n{i}. 🎯 CATEGORY: {meta['category']}")
            print(f"   💡 QUESTION: {meta['question']}")
            print(f"   ✅ ANSWER: {meta['answer']}")
            print(f"   💰 VALUE: {meta['value']} | 📺 ROUND: {meta['round']} | 📅 DATE: {meta['air_date']}")
            print(f"   📝 TITLE: {meta['title']}")
            print(f"   📄 SNIPPET: {meta['snippet'][:200]}...")
            print(f"   🌐 URL: {meta['url'][:100]}..." if len(meta['url']) > 100 else f"   🌐 URL: {meta['url']}")
            print(f"   📊 SIMILARITY: {result['similarity']:.4f}")
            print("-" * 120)
            
    except Exception as e:
        print(f"❌ Search failed: {e}")

def search_by_category(category, top_k=10):
    """Search for all items in a specific Jeopardy category"""
    print(f"🔍 Browsing category: '{category}'")
    
    try:
        index = vx.get_index(name="jeopardy_index")
        
        # Use a neutral query vector for category browsing
        neutral_query = generate_query_embedding("general knowledge")
        
        results = index.query(
            vector=neutral_query,
            top_k=top_k,
            filter={"category": {"$eq": category}}
        )
        
        print(f"\n📊 Found {len(results)} items in category '{category}':")
        print("=" * 120)
        
        for i, result in enumerate(results, 1):
            meta = result['meta']
            print(f"\n{i}. 💡 Q: {meta['question']}")
            print(f"   ✅ A: {meta['answer']}")
            print(f"   💰 {meta['value']} | 📅 {meta['air_date']} | 📺 Show #{meta['show_number']}")
            print(f"   📄 {meta['snippet'][:150]}...")
            print("-" * 120)
            
    except Exception as e:
        print(f"❌ Category search failed: {e}")

def search_by_value(value, top_k=10):
    """Search for questions by dollar value"""
    print(f"🔍 Searching questions worth: {value}")
    
    try:
        index = vx.get_index(name="jeopardy_index")
        
        neutral_query = generate_query_embedding("trivia question")
        
        results = index.query(
            vector=neutral_query,
            top_k=top_k,
            filter={"value": {"$eq": value}}
        )
        
        print(f"\n📊 Found {len(results)} questions worth {value}:")
        print("=" * 120)
        
        for i, result in enumerate(results, 1):
            meta = result['meta']
            print(f"\n{i}. 🎯 {meta['category']}")
            print(f"   💡 Q: {meta['question']}")
            print(f"   ✅ A: {meta['answer']}")
            print(f"   📅 {meta['air_date']} | 📺 Show #{meta['show_number']}")
            print("-" * 120)
            
    except Exception as e:
        print(f"❌ Value search failed: {e}")

def get_unique_categories(limit=20):
    """Get a list of unique categories in the index"""
    print("📋 Getting unique categories...")
    
    try:
        index = vx.get_index(name="jeopardy_index")
        
        # Get a large sample of results
        neutral_query = generate_query_embedding("category")
        results = index.query(vector=neutral_query, top_k=200)
        
        # Extract unique categories
        categories = set()
        for result in results:
            category = result['meta'].get('category', '')
            if category:
                categories.add(category)
        
        categories = sorted(list(categories))[:limit]
        
        print(f"\n📊 Found {len(categories)} unique categories:")
        print("-" * 60)
        for i, category in enumerate(categories, 1):
            print(f"{i:2d}. {category}")
        print("-" * 60)
        
        return categories
        
    except Exception as e:
        print(f"❌ Category listing failed: {e}")
        return []

def advanced_search(query, category=None, value=None, date_range=None, top_k=10):
    """Advanced search with multiple filters"""
    print(f"🔍 Advanced search: '{query}'")
    if category:
        print(f"   📂 Category: {category}")
    if value:
        print(f"   💰 Value: {value}")
    if date_range:
        print(f"   📅 Date range: {date_range}")
    
    search_jeopardy(query, top_k, category_filter=category, value_filter=value)

if __name__ == "__main__":
    print("🎯 Jeopardy Search Interface")
    print("=" * 50)
    
    # Example searches
    print("\n🧪 Running example searches...")
    
    # Basic content search
    search_jeopardy("animals and wildlife", top_k=5)
    print("\n" + "="*120 + "\n")
    
    # Category-specific search
    search_jeopardy("famous people", top_k=3, category_filter="POTPOURRI")
    print("\n" + "="*120 + "\n")
    
    # Browse by category
    search_by_category("SCIENCE", top_k=5)
    print("\n" + "="*120 + "\n")
    
    # Search by value
    search_by_value("$400", top_k=5)
    print("\n" + "="*120 + "\n")
    
    # Get available categories
    categories = get_unique_categories(15)
    
    print("\n💡 Usage examples:")
    print("- search_jeopardy('your query here', top_k=10)")
    print("- search_by_category('SCIENCE', top_k=10)")
    print("- search_by_value('$200', top_k=10)")
    print("- advanced_search('query', category='HISTORY', value='$400')")

