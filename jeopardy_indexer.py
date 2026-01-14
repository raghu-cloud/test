from vecx.vectorx import VectorX
import json
import time
import glob
from sentence_transformers import SentenceTransformer
import torch
import hashlib
import os
from database_manager import DatabaseManager

# Initialize VectorX client
vx = VectorX(token="c24nnhui:0rvYe10p7JIGdayIKx55BJtdLfb4zydw:iw1")

# Initialize Database Manager
try:
    db_manager = DatabaseManager(
        host=os.getenv('POSTGRES_HOST', 'localhost'),
        port=int(os.getenv('POSTGRES_PORT', '5432')),
        database=os.getenv('POSTGRES_DB', 'jeopardy_index'),
        user=os.getenv('POSTGRES_USER', 'postgres'),
        password=os.getenv('POSTGRES_PASSWORD')
    )
    print("✅ Database connection established")
except Exception as e:
    print(f"⚠️  Database connection failed: {e}")
    print("📝 Continuing without database tracking...")
    db_manager = None

# # Create index for Jeopardy content
# try:
#     vx.delete_index("my_index2")
# except:
#     pass  # Index might not exist

# vx.create_index(
#     name="my",
#     dimension=1024,  # E5-large-v2 embedding dimension
#     space_type="cosine"
# )

# Initialize E5-large-v2 embedding model
MODEL_NAME = "intfloat/e5-large-v2"
print(f"Loading embedding model: {MODEL_NAME}")

device = "cuda" if torch.cuda.is_available() else "cpu"
print(f"Using device: {device}")

embedding_model = SentenceTransformer(MODEL_NAME, device=device)

def generate_embeddings(text):
    """Generate embeddings using E5-large-v2 transformer model"""
    try:
        # For Jeopardy content, use "passage:" prefix
        prefixed_text = f"passage: {text}"
        
        # Generate embedding
        embedding_vector = embedding_model.encode(prefixed_text, convert_to_tensor=False)
        
        # Convert to list if numpy array
        if hasattr(embedding_vector, 'tolist'):
            embedding_vector = embedding_vector.tolist()
        
        return embedding_vector
        
    except Exception as e:
        print(f"Error generating embedding: {e}")
        return None

def extract_urls_from_search_results(search_results):
    """Extract unique URLs from search results"""
    urls = []
    if search_results and isinstance(search_results, list):
        for result in search_results:
            if isinstance(result, dict) and 'url' in result:
                url = result['url']
                if url and isinstance(url, str):
                    urls.append(url)
    return urls

def process_jeopardy_json_files(json_directory):
    """Process all Jeopardy JSON files and index them"""
    
    # Find all Jeopardy JSON files (containing 'jeopardy' in filename)
    json_files = glob.glob(f"{json_directory}/*jeopardy*.json")
    
    if not json_files:
        print(f"No Jeopardy JSON files found in {json_directory}")
        return 0
    
    print(f"Found {len(json_files)} Jeopardy JSON files to process")
    
    # Filter out already indexed files if database is available
    files_to_process = []
    skipped_files = 0
    
    for json_file in json_files:
        filename = os.path.basename(json_file)
        
        if db_manager and db_manager.is_file_indexed(filename, json_file):
            print(f"⏭️  Skipping {filename} (already indexed)")
            skipped_files += 1
        else:
            files_to_process.append(json_file)
    
    if skipped_files > 0:
        print(f"📊 Skipped {skipped_files} already indexed files")
    
    if not files_to_process:
        print("✅ All files are already indexed!")
        return 0
    
    print(f"📝 Processing {len(files_to_process)} new/updated files")
    
    index = vx.get_index(name="my_index2")
    items_to_upsert = []
    total_processed = 0
    batch_size = 50
    
    for json_file in files_to_process:
        filename = os.path.basename(json_file)
        print(f"🔄 Processing {filename}")
        
        # Log start of processing if database is available
        if db_manager:
            db_manager.log_indexing_action(
                filename=filename,
                action="processing",
                status="started",
                message="Starting file processing"
            )
        
        try:
            with open(json_file, 'r') as f:
                data = json.load(f)
            
            # Extract fields from Jeopardy JSON structure
            if not isinstance(data, dict):
                print(f"⚠️  Invalid JSON structure in {json_file}")
                continue
            
            # Extract main fields
            category = data.get('category', '')
            question = data.get('question', '')
            answer = data.get('answer', '')
            value = data.get('value', '')
            air_date = data.get('air_date', '')
            show_number = data.get('show_number', '')
            round_type = data.get('round', '')
            jeopardy_id = data.get('id', '')
            
            # Extract URLs from search results
            search_results = data.get('search_results', [])
            urls = extract_urls_from_search_results(search_results)
            
            # Process each search result as a separate document
            if search_results and isinstance(search_results, list):
                for idx, result in enumerate(search_results):
                    if not isinstance(result, dict):
                        continue
                    
                    # Extract fields from search result
                    result_url = result.get('url', '')
                    snippet = result.get('snippet', '')
                    result_title = result.get('title', '')
                    related_links = result.get('related_links', None)
                    
                    # Skip if no meaningful content
                    if not snippet or not snippet.strip():
                        continue
                    
                    # Create unique ID
                    file_id = os.path.basename(json_file).replace('.json', '')
                    item_id = f"jeopardy_{file_id}_result_{idx}"
                    
                    # Generate embedding for the snippet
                    vector = generate_embeddings(snippet.strip())
                    print("category",category)
                    print("result_title",result_title  )
                    print("snippet",snippet)
                    print("result_url",result_url)
                    print("question",question)
                    print("answer",answer)
                    print("value",value)
                    print("air_date",air_date)
                    print(show_number)
                    print("round_type",round_type)
                    print("jeopardy_id",jeopardy_id)
                    print("related_links",related_links)
                    print(os.path.basename(json_file))
                    print(idx)
                    print(len(search_results))
                    
                    if vector is not None:
                        item = {
                            "id": item_id,
                            "vector": vector,
                            "meta": {
                                # Core fields (matching t.py structure)
                                "title": result_title,  # Title from search result
                                "text": snippet.strip(),  # Text content for embedding
                                "document_index": total_processed,  # Global document index
                                "total_chunks_available": len(search_results),  # Total search results in this file
                                "file_name": os.path.basename(json_file),  # Source file name
                                
                                # Jeopardy-specific fields
                                "url": result_url,  # URL as separate field
                                "category": category,
                                "question": question,
                                "answer": answer,
                                "value": value,
                                "air_date": air_date,
                                "show_number": show_number,
                                "round": round_type,
                                "jeopardy_id": jeopardy_id,
                                "chunk_index": idx,  # Index within this JSON file
                                "related_links": related_links,
                                "source_file": os.path.basename(json_file)  # Kept for backwards compatibility
                            },
                            "filter": {
                                "title": result_title,
                                "document_index": total_processed,
                                "category": category,
                                "source": "jeopardy"
                            }
                        }
                        
                        items_to_upsert.append(item)
                        
                        # Batch upsert when we reach batch_size
                        if len(items_to_upsert) >= batch_size:
                            index.upsert(items_to_upsert)
                            total_processed += len(items_to_upsert)
                            print(f"✅ Batch upserted: {len(items_to_upsert)} items (Total: {total_processed})")
                            items_to_upsert = []
            
            print(f"✅ Completed {filename}: {len(search_results)} search results")
            
            # Mark file as indexed in database
            if db_manager:
                file_metadata = {
                    'category': category,
                    'question': question,
                    'answer': answer,
                    'value': value,
                    'air_date': air_date,
                    'show_number': show_number,
                    'round': round_type,
                    'jeopardy_id': jeopardy_id,
                    'search_results_count': len(search_results)
                }
                
                db_manager.mark_file_as_indexed(
                    filename=filename,
                    file_path=json_file,
                    total_chunks=len(search_results),
                    file_type='json',
                    metadata=file_metadata
                )
            
        except Exception as e:
            print(f"❌ Error processing {json_file}: {e}")
            
            # Log error if database is available
            if db_manager:
                db_manager.log_indexing_action(
                    filename=filename,
                    action="processing",
                    status="failed",
                    message=f"Error processing file: {str(e)}"
                )
            continue
    
    # Upsert remaining items
    if items_to_upsert:
        index.upsert(items_to_upsert)
        total_processed += len(items_to_upsert)
        print(f"✅ Final batch upserted: {len(items_to_upsert)} items")
    
    print(f"\n🎉 Jeopardy indexing completed!")
    print(f"📊 Total indexed items: {total_processed}")
    print(f"📁 Files processed: {len(files_to_process)}")
    
    # Show database statistics if available
    if db_manager:
        print("\n📊 Database Statistics:")
        stats = db_manager.get_indexing_stats()
        print(f"   Total files in database: {stats.get('total_files', 0)}")
        print(f"   Total chunks in database: {stats.get('total_chunks', 0)}")
        
        files_by_type = stats.get('files_by_type', [])
        if files_by_type:
            print("   Files by type:")
            for file_type in files_by_type:
                print(f"     {file_type.get('file_type', 'unknown')}: {file_type.get('count', 0)}")
    
    return total_processed

def test_jeopardy_search(query, top_k=5):
    """Test search in the Jeopardy index"""
    print(f"🔍 Testing Jeopardy search: '{query}'")
    
    # Generate embedding for query
    try:
        query_vector = embedding_model.encode(f"query: {query}", convert_to_tensor=False)
        if hasattr(query_vector, 'tolist'):
            query_vector = query_vector.tolist()
    except Exception as e:
        print(f"❌ Error generating query embedding: {e}")
        return
    
    try:
        index = vx.get_index(name="my_index2")
        
        # Perform search
        results = index.query(
            vector=query_vector,
            top_k=top_k,
            filter=[{"source": {"$eq": "jeopardy"}}]
        )
        
        print(f"\n📊 Found {len(results)} results:")
        print("=" * 100)
        
        for i, result in enumerate(results, 1):
            meta = result['meta']
            print(f"\n{i}. 🎯 Category: {meta['category']}")
            print(f"   📝 Title: {meta['title']}")
            print(f"   💡 Question: {meta['question']}")
            print(f"   ✅ Answer: {meta['answer']}")
            print(f"   💰 Value: {meta['value']}")
            print(f"   📅 Air Date: {meta['air_date']}")
            print(f"   🌐 URL: {meta['url'][:80]}..." if len(meta['url']) > 80 else f"   🌐 URL: {meta['url']}")
            print(f"   📄 Snippet: {meta['snippet'][:150]}...")
            print(f"   📊 Similarity: {result['similarity']:.4f}")
            print("-" * 100)
            
    except Exception as e:
        print(f"❌ Search failed: {e}")

if __name__ == "__main__":
    # Set the directory containing Jeopardy JSON files
    json_directory = "/Users/raghunandanvenugopal/Downloads/final_train/"
    
    print("🚀 Starting Jeopardy JSON indexer...")
    print(f"📁 Directory: {json_directory}")
    
    # Process all Jeopardy JSON files
    total_items = process_jeopardy_json_files(json_directory)
    
    if total_items > 0:
        print(f"\n✅ Indexing completed! {total_items} Jeopardy items indexed.")
        
        # Test some searches
        print("\n🧪 Running test searches...")
        test_queries = [
            "snakes and reptiles",
            "American history",
            "science and technology",
            "music and entertainment",
            "geography and places"
        ]
        
        for query in test_queries:
            test_jeopardy_search(query, top_k=3)
            print("\n" + "="*100 + "\n")
    else:
        print("❌ No items were indexed.")
    
    # Close database connection
    if db_manager:
        db_manager.close()
