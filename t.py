from vecx.vectorx import VectorX
import json
import time
import glob
import os
from database_manager import DatabaseManager
from sentence_transformers import SentenceTransformer
import torch

# Initialize client with your API token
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
    print("✅ Database connection established for context indexer")
except Exception as e:
    print(f"⚠️  Database connection failed: {e}")
    print("📝 Continuing without database tracking...")
    db_manager = None

# Create a new index (uncomment to recreate)
vx.delete_index("my_index2")
vx.create_index(
    name="my_index2",
    dimension=1024,  # E5-large-v2 embedding dimension
    space_type="cosine"  # Distance metric (cosine, l2, ip)
)

# Initialize Sentence Transformer model
MODEL_NAME = "intfloat/e5-large-v2"
print(f"Loading embedding model: {MODEL_NAME}")

device = "cuda" if torch.cuda.is_available() else "cpu"
print(f"Using device: {device}")

embedding_model = SentenceTransformer(MODEL_NAME, device=device)

def generate_embeddings(text):
    """Generate embeddings using E5-large-v2 Sentence Transformer model"""
    try:
        # For context content, use "passage:" prefix (as recommended by E5 model)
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

def upsert_from_json(json_file_path, index_name, batch_size=100, generate_embeddings_func=None):
    """
    Read through a JSON file and upsert data into a VectorX index.
    Handles the specific context format with titles and text chunks.
    
    Args:
        json_file_path (str): Path to the JSON file
        index_name (str): Name of the index to upsert into
        batch_size (int): Number of items to upsert in each batch
        generate_embeddings_func (callable): Function to generate embeddings from text.
                                           Should take text string and return vector list.
                                           If None, you'll need to provide vectors manually.
    
    Expected JSON format:
    {
        "context": [
            [
                "Title/Name",
                ["Text chunk 1", "Text chunk 2", ...]
            ],
            ...
        ]
    }
    """
    try:
        filename = os.path.basename(json_file_path)
        
        # Check if file is already indexed
        if db_manager and db_manager.is_file_indexed(filename, json_file_path):
            print(f"⏭️  Skipping {filename} (already indexed)")
            return 0
        
        # Log start of processing
        if db_manager:
            db_manager.log_indexing_action(
                filename=filename,
                action="processing",
                status="started",
                message="Starting context file processing"
            )
        
        # Get index reference
        index = vx.get_index(name=index_name)
        
        # Read JSON file
        with open(json_file_path, 'r') as file:
            data = json.load(file)
        
        # Validate data structure
        if not isinstance(data, dict) or 'context' not in data:
            raise ValueError("JSON file must contain a 'context' key with array data")
        
        context_data = data['context']
        if not isinstance(context_data, list):
            raise ValueError("'context' must be an array")
        
        # Prepare items for upsert
        items_to_upsert = []
        
        for idx, context_item in enumerate(context_data):
            if not isinstance(context_item, list) or len(context_item) != 2:
                print(f"Warning: Skipping malformed context item at index {idx}")
                continue
                
            title = context_item[0]
            text_chunks_array = context_item[1]
            
            if not isinstance(text_chunks_array, list) or len(text_chunks_array) == 0:
                print(f"Warning: Skipping item with no text chunks: {title}")
                continue
            
            # Get only the first text chunk from the array
            # first_text_chunk = text_chunks_array[0]
            combined_text = ""
            for text_chunk in text_chunks_array:
                combined_text += text_chunk.strip()+" "

            # print(text_chunks_array)
            # print(first_text_chunk)
            
            # if not first_text_chunk or not first_text_chunk.strip():
            #     print(f"Warning: First text chunk is empty for '{title}'")
            #     continue
            
            # Use only the first text chunk for embedding
          
            
            if not combined_text:
                print(f"Warning: No valid text content for '{title}'")
                continue
            
            # Create single item per context element using first text chunk
            item = {
                "id": f"doc_{idx}_{title.replace(' ', '_').replace('(', '').replace(')', '').replace('/', '_').replace('+', 'plus')}",
                "meta": {
                    "title": title,
                    "text": combined_text,
                    "document_index": idx,
                    "total_chunks_available": len(text_chunks_array),
                    "filename": filename,
                    "source_file": filename  # Keep for backwards compatibility
                },
                "filter": {"title": title, "document_index": idx, "filename": filename}
            }
            
            # Generate embeddings if function provided
            if generate_embeddings_func:
                print(f"Processing: {title}")
                vector = generate_embeddings_func(combined_text)
                if vector is not None:
                    item["vector"] = vector
                    items_to_upsert.append(item)
                    print(f"✓ Successfully processed: {title}")
                else:
                    print(f"✗ Failed to process: {title}")
            else:
                # Placeholder vector
                print(f"Warning: No embedding function provided. Using placeholder vector for '{title}'")
                item["vector"] = [0.0] * 1024
                items_to_upsert.append(item)
        
        # Process in batches
        total_items = len(items_to_upsert)
        processed = 0
        
        if total_items == 0:
            print("No valid items found to upsert")
            return 0
        
        for i in range(0, total_items, batch_size):
            batch = items_to_upsert[i:i + batch_size]
            
            # Upsert batch
            index.upsert(batch)
            processed += len(batch)
            print(f"Processed {processed}/{total_items} items")
        
        print(f"Successfully upserted {processed} items from {json_file_path}")
        
        # Mark file as indexed in database
        if db_manager:
            # Extract metadata from the first context item for database storage
            sample_metadata = {}
            if len(items_to_upsert) > 0:
                first_item = items_to_upsert[0]
                sample_metadata = {
                    'sample_title': first_item['meta'].get('title', ''),
                    'total_context_items': total_items,
                    'embedding_model': 'intfloat/e5-large-v2',
                    'dimension': 1024,
                    'index_name': index_name
                }
            
            db_manager.mark_file_as_indexed(
                filename=filename,
                file_path=json_file_path,
                total_chunks=processed,
                file_type='json',
                metadata=sample_metadata
            )
        
        return processed
        
    except FileNotFoundError:
        print(f"Error: File {json_file_path} not found")
        if db_manager:
            db_manager.log_indexing_action(
                filename=filename,
                action="processing",
                status="failed",
                message=f"File not found: {json_file_path}"
            )
        return 0
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON format - {e}")
        if db_manager:
            db_manager.log_indexing_action(
                filename=filename,
                action="processing",
                status="failed",
                message=f"Invalid JSON format: {str(e)}"
            )
        return 0
    except Exception as e:
        print(f"Error: {e}")
        if db_manager:
            db_manager.log_indexing_action(
                filename=filename,
                action="processing",
                status="failed",
                message=f"Processing error: {str(e)}"
            )
        return 0

# Get index reference
# index = vx.get_index(name="my_index2")
# With embedding function for individual chunks
# def generate_embeddings(text):
#     from sentence_transformers import SentenceTransformer
#     model = SentenceTransformer('all-MiniLM-L6-v2')
#     return model.encode(text).tolist()

# Test with just a few items first to avoid quota issues
def test_embedding_function():
    """Test the embedding function with a small sample"""
    test_text = "This is a test sentence for embedding."
    print("Testing embedding generation...")
    result = generate_embeddings(test_text)
    if result and len(result) == 1024:
        print(f"Success! Generated embedding with {len(result)} dimensions using E5-large-v2")
        return True
    else:
        print(f"Failed to generate embedding or incorrect dimensions. Got: {len(result) if result else 'None'}")
        return False

# Get all context JSON files
json_directory = "/Users/raghunandanvenugopal/Downloads/final_train/"
context_files = glob.glob("context_*.json")
context_files.sort()  # Sort for consistent processing order

print(f"Found {len(context_files)} context files: {context_files}")

# Filter out already indexed files if database is available
files_to_process = []
skipped_files = 0

for file_name in context_files:
    if db_manager and db_manager.is_file_indexed(file_name, file_name):
        print(f"⏭️  Skipping {file_name} (already indexed)")
        skipped_files += 1
    else:
        files_to_process.append(file_name)

if skipped_files > 0:
    print(f"📊 Skipped {skipped_files} already indexed files")

if not files_to_process:
    print("✅ All context files are already indexed!")
    if db_manager:
        print("\n📊 Database Statistics:")
        stats = db_manager.get_indexing_stats()
        print(f"   Total files in database: {stats.get('total_files', 0)}")
        print(f"   Total chunks in database: {stats.get('total_chunks', 0)}")
        db_manager.close()
    exit()

print(f"📝 Processing {len(files_to_process)} new/updated context files")

# Run test first
if test_embedding_function():
    print("Embedding test passed. Processing context JSON files...")
    
    total_processed = 0
    for file_name in files_to_process:
        print(f"\n🔄 Processing {file_name}...")
        try:
            processed_count = upsert_from_json(file_name, "my_index2", generate_embeddings_func=generate_embeddings)
            total_processed += processed_count
            print(f"✅ Completed {file_name}: {processed_count} items processed")
        except Exception as e:
            print(f"❌ Failed to process {file_name}: {e}")
            continue
    
    print(f"\n🎉 Context indexing completed!")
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
        
        db_manager.close()
    
else:
    print("Embedding test failed. Check your API credentials and quota.")
    if db_manager:
        db_manager.close()

# Insert vectors
# index.upsert([
#     {
#         "id": "doc1",
#         "vector": [0.1, 0.2],  # Your vector data with specified dimension
#         "meta": {"text": "Example document"},
#         "filter":{"category": "reference"} # Optional filter
#     }
# ])

# Query similar vectors
# results = index.query(
#     vector=[0.2, 0.3],  # Query vector with specified dimenension
#     top_k=10,
#     filter=[{"category": {"$eq":"reference"}}]  # Optional filter
# )

# # Process results
# for item in results:
#     print(f"ID: {item['id']}, Similarity: {item['similarity']}")
#     print(f"Metadata: {item['meta']}")

# Example usage of upsert_from_json function:
# For the context_41098.json file structure:
# upsert_from_json("context_41098.json", "my_index2", batch_size=50)

# If you have an embedding function (e.g., using sentence-transformers):
# def generate_embeddings(text):
#     from sentence_transformers import SentenceTransformer
#     model = SentenceTransformer('all-MiniLM-L6-v2')
#     return model.encode(text).tolist()
# 
# upsert_from_json("context_41098.json", "my_index2", generate_embeddings_func=generate_embeddings)