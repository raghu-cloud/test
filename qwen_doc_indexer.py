#!/usr/bin/env python3
"""
Qwen3 Doc File Indexer

This script indexes doc_*.txt files using:
- Single-chunk mode (entire file as one chunk)
- Qwen/Qwen3-Embedding-0.6B model for embeddings
- Filename stored as metadata in multiple fields
"""

import os
import glob
from pathlib import Path
from vecx.vectorx import VectorX
from sentence_transformers import SentenceTransformer
import torch
from database_manager import DatabaseManager
from langchain.text_splitter import RecursiveCharacterTextSplitter
import hashlib
import time
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Qwen3DocIndexer:
    def __init__(self, 
                 doc_directory="/Users/raghunandanvenugopal/Downloads/PS-4 Shortlisting Dataset/Shortlisting Dataset/",
                 index_name="qwen_short_list",
                 chunk_size=1800,
                 chunk_overlap=200):
        """
        Initialize the Qwen3 doc file indexer
        
        Args:
            doc_directory: Directory containing doc_*.txt files
            index_name: Name of the VectorX index
            chunk_size: Not used (single-chunk mode)
            chunk_overlap: Not used (single-chunk mode)
        """
        self.doc_directory = doc_directory
        self.index_name = index_name
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        
        # Initialize VectorX client
        self.vx = VectorX(token=os.getenv('VECTORX_TOKEN', 'c24nnhui:0rvYe10p7JIGdayIKx55BJtdLfb4zydw:iw1'))
        
        # Initialize Database Manager
        try:
            self.db_manager = DatabaseManager(
                host=os.getenv('POSTGRES_HOST', 'localhost'),
                port=int(os.getenv('POSTGRES_PORT', '5432')),
                database=os.getenv('POSTGRES_DB', 'rag'),
                user=os.getenv('POSTGRES_USER', 'postgres'),
                password=os.getenv('POSTGRES_PASSWORD')
            )
            print("✅ Database connection established for Qwen3 doc indexer")
        except Exception as e:
            print(f"⚠️  Database connection failed: {e}")
            print("📝 Continuing without database tracking...")
            self.db_manager = None
        
        # Use Qwen3-Embedding-0.6B embedding model
        MODEL_NAME = "Qwen/Qwen3-Embedding-0.6B"
        print(f"Loading Qwen3-Embedding-0.6B embedding model: {MODEL_NAME}")
        
        if torch.backends.mps.is_available():
            device = "cpu"   # For Apple Silicon GPU (Metal)
        elif torch.cuda.is_available():
            device = "cuda"  # For NVIDIA GPU
        else:
            device = "cpu" 
        print(f"Using device: {device}")
        
        self.embedding_model = SentenceTransformer(MODEL_NAME, device=device)
        print("✅ Qwen3-Embedding-0.6B embedding model loaded successfully")
        
        self.model_name = MODEL_NAME
        
        # Note: Not using text splitter - each file will be treated as one chunk
        print(f"📝 Single-chunk mode: Each doc file will be embedded as one complete chunk")
    
    def generate_embeddings(self, text):
        """Generate embeddings using Qwen3-Embedding-0.6B model"""
        try:
            # Qwen3 model doesn't need prefix, use text directly
            embedding_vector = self.embedding_model.encode(text, convert_to_tensor=False)
            
            # Convert to list if numpy array
            if hasattr(embedding_vector, 'tolist'):
                embedding_vector = embedding_vector.tolist()
            
            return embedding_vector
            
        except Exception as e:
            print(f"Error generating embedding: {e}")
            return None
    
    def find_doc_files(self):
        """Find all doc_*.txt files in the directory"""
        pattern = os.path.join(self.doc_directory, "doc_*.txt")
        doc_files = glob.glob(pattern)
        
        # Sort numerically by doc number
        def extract_doc_number(filepath):
            filename = os.path.basename(filepath)
            try:
                # Extract number from doc_123.txt format
                num_str = filename.replace('doc_', '').replace('.txt', '')
                return int(num_str)
            except:
                return 0
        
        doc_files.sort(key=extract_doc_number)
        
        print(f"🔍 Found {len(doc_files)} doc files in: {self.doc_directory}")
        if doc_files:
            print("📋 Sample files:")
            for file in doc_files[:5]:
                print(f"   - {os.path.basename(file)}")
            if len(doc_files) > 5:
                print(f"   ... and {len(doc_files) - 5} more")
        
        return doc_files
    
    def read_doc_file(self, file_path):
        """Read doc file with encoding detection"""
        encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
        
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    content = f.read()
                return content
            except UnicodeDecodeError:
                continue
        
        # If all encodings fail, try with errors='ignore'
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            print(f"⚠️  Used fallback encoding for {os.path.basename(file_path)}")
            return content
        except Exception as e:
            print(f"❌ Failed to read {file_path}: {e}")
            return None
    
    def process_doc_file(self, file_path):
        """Process a single doc file and create chunks"""
        filename = os.path.basename(file_path)
        
        # Check if file is already indexed with this model
        if self.db_manager and self.db_manager.is_file_indexed(filename, self.model_name):
            print(f"⏭️  Skipping {filename} (already indexed with {self.model_name})")
            return 0
        
        # Log start of processing
        if self.db_manager:
            self.db_manager.log_indexing_action(
                filename=filename,
                action="processing",
                status="started",
                message="Starting complete doc file embedding with Qwen3-Embedding-0.6B (single chunk per file)",
                model_name=self.model_name
            )
        
        print(f"🔄 Processing: {filename}")
        
        try:
            # Read file content
            content = self.read_doc_file(file_path)
            if not content:
                return 0
            
            # Skip if content is too short
            # if len(content.strip()) < 50:
            #     print(f"⚠️  Skipping {filename}: content too short")
            #     return 0
            
            # Use entire file content as single chunk
            text_chunks = [content.strip()]  # Single chunk containing entire file
            
            if not text_chunks[0]:
                print(f"⚠️  Empty content for {filename}")
                return 0
            
            print(f"   📝 Using entire file as single chunk ({len(content)} characters)")
            
            # Get file metadata
            file_stats = os.stat(file_path)
            file_size = file_stats.st_size
            
            # Prepare items for indexing
            items_to_upsert = []
            
            for chunk_idx, chunk_text in enumerate(text_chunks):
                # Skip empty chunks
                if not chunk_text.strip():
                    continue
                
                # Create unique ID for the single chunk
                file_hash = hashlib.md5(chunk_text.encode()).hexdigest()[:8]
                item_id = f"qwen_{filename}_full_{file_hash}"
                
                # Generate embedding using Qwen3-Embedding-0.6B
                vector = self.generate_embeddings(chunk_text.strip())
                
                if vector is not None:
                    item = {
                        "id": item_id,
                        "vector": vector,
                        "meta": {
                            # FILENAME FIELDS (Multiple ways to access exact filename)
                            "filename": filename,  # PRIMARY: Exact filename (e.g., "doc_46.txt")
                         # BACKUP: Alternative field name
               # LEGACY: For backwards compatibility
                       # TITLE: Use exact filename as title
                            "doc_name": filename,  # ALIAS: Another way to access filename
                            
                            # Extract doc number for easier filtering
                            "doc_number": filename.replace('doc_', '').replace('.txt', '') if filename.startswith('doc_') else filename,
                            
                            # CONTENT FIELDS
                            "text": chunk_text.strip(),  # Complete file content
                            "document_index": 0,  # Always 0 since it's a single chunk
                         # Always 1 chunk per file
                            
                            # FILE METADATA
                            "file_path": file_path,
                            "file_size": file_size,
                            "chunk_size": len(chunk_text),
           # No splitting used
                            
                            # MODEL METADATA
                            "embedding_model": self.model_name,
                            "model_dimension": len(vector)
                        },
                        "filter": {
                            # FILENAME FILTERS (Multiple ways to filter by filename)
                            "filename": filename,  # PRIMARY: Exact filename filter
                            # ALIAS: Another filename filter
                            "doc_number": filename.replace('doc_', '').replace('.txt', '') if filename.startswith('doc_') else filename,
                            
                            # CONTENT FILTERS
                            "document_index": 0,  # Always 0 for single chunk
                            "content_type": "doc_file_complete",
                            "source": "doc_files_complete",
                            "embedding_model": self.model_name.split('/')[-1]  # Model name without path
                        }
                    }
                    
                    items_to_upsert.append(item)
            
            if not items_to_upsert:
                print(f"⚠️  No valid chunks to index for {filename}")
                return 0
            
            # Upsert to vector index
            index = self.vx.get_index(name=self.index_name)
            
            # Upsert the single item (no batching needed for one item per file)
            index.upsert(items_to_upsert)
            total_processed = len(items_to_upsert)  # Should always be 1
            print(f"   ✅ File processed: 1 complete chunk indexed")
            
            # Mark file as indexed in database
            if self.db_manager:
                file_metadata = {
                    'original_size': len(content),
                    'file_size_bytes': file_size,
                    'total_chunks': 1,  # Always 1 chunk
                    'processed_chunks': total_processed,
                    'chunk_size_config': 'full_file',  # No chunking
                    'chunk_overlap_config': 0,  # No overlap
                    'splitting_method': 'no_splitting',
                    'embedding_model': self.model_name,
                    'model_dimension': len(vector) if vector else 0,
                    'content_type': 'doc_file_complete'
                }
                
                self.db_manager.mark_file_as_indexed(
                    filename=filename,
                    file_path=file_path,
                    total_chunks=total_processed,
                    file_type='txt',
                    model_name=self.model_name,
                    metadata=file_metadata
                )
            
            print(f"✅ Completed {filename}: 1 complete file indexed as single chunk")
            return total_processed
            
        except Exception as e:
            print(f"❌ Error processing {filename}: {e}")
            
            # Log error if database is available
            if self.db_manager:
                self.db_manager.log_indexing_action(
                    filename=filename,
                    action="processing",
                    status="failed",
                    message=f"Error processing doc file: {str(e)}",
                    model_name=self.model_name
                )
            
            return 0
    
    def process_all_doc_files(self):
        """Process all doc files in the directory"""
        # Find all doc files
        doc_files = self.find_doc_files()
        
        if not doc_files:
            print("❌ No doc files found!")
            return 0
        
        # Filter out already indexed files if database is available
        files_to_process = []
        skipped_files = 0
        
        for file_path in doc_files:
            filename = os.path.basename(file_path)
            
            if self.db_manager and self.db_manager.is_file_indexed(filename, self.model_name):
                print(f"⏭️  Skipping {filename} (already indexed with {self.model_name})")
                skipped_files += 1
            else:
                files_to_process.append(file_path)
        
        if skipped_files > 0:
            print(f"📊 Skipped {skipped_files} already indexed files")
        
        if not files_to_process:
            print("✅ All doc files are already indexed!")
            return 0
        
        print(f"📝 Processing {len(files_to_process)} new/updated doc files with model: {self.model_name}")
        print("=" * 70)
        
        total_chunks_processed = 0
        start_time = time.time()
        
        for i, file_path in enumerate(files_to_process, 1):
            print(f"\n[{i}/{len(files_to_process)}]", end=" ")
            chunks_processed = self.process_doc_file(file_path)
            total_chunks_processed += chunks_processed
            
            # Progress update
            if i % 10 == 0:
                elapsed = time.time() - start_time
                avg_time = elapsed / i
                remaining = (len(files_to_process) - i) * avg_time
                print(f"\n📊 Progress: {i}/{len(files_to_process)} files processed")
                print(f"⏱️  Estimated time remaining: {remaining/60:.1f} minutes")
        
        elapsed_total = time.time() - start_time
        
        print(f"\n🎉 Doc file indexing completed!")
        print(f"📊 Total files indexed: {total_chunks_processed} (1 chunk per file)")
        print(f"📁 Files processed: {len(files_to_process)}")
        print(f"⏱️  Total time: {elapsed_total/60:.1f} minutes")
        print(f"🚀 Using model: {self.model_name}")
        print(f"💡 Each file was embedded as a complete single chunk")
        
        # Show database statistics if available
        if self.db_manager:
            print("\n📊 Database Statistics:")
            stats = self.db_manager.get_indexing_stats()
            print(f"   Total files in database: {stats.get('total_files', 0)}")
            print(f"   Total chunks in database: {stats.get('total_chunks', 0)}")
            
            files_by_type = stats.get('files_by_type', [])
            if files_by_type:
                print("   Files by type:")
                for file_type in files_by_type:
                    print(f"     {file_type.get('file_type', 'unknown')}: {file_type.get('count', 0)}")
            
            # Show model-specific statistics
            files_by_model = stats.get('files_by_model', [])
            if files_by_model:
                print("   Files by model:")
                for model in files_by_model:
                    print(f"     {model.get('model_name', 'unknown')}: {model.get('count', 0)}")
            
            # Show progress for current model
            model_progress = self.db_manager.get_progress_by_model(self.model_name)
            if model_progress:
                print(f"   Current model ({self.model_name}) progress:")
                print(f"     Files: {model_progress.get('total_files', 0)}")
                print(f"     Chunks: {model_progress.get('total_chunks', 0)}")
            
            # Show recent activity
            recent_activity = stats.get('recent_activity', [])
            if recent_activity:
                print("   Recent activity (last 7 days):")
                for activity in recent_activity[:3]:  # Show last 3 days
                    print(f"     {activity.get('date')}: {activity.get('files_indexed', 0)} files")
            
            # Show recent log entries for current model
            print(f"\n📝 Recent activity for {self.model_name}:")
            recent_logs = self.db_manager.get_indexing_log_by_model(self.model_name, limit=5)
            if recent_logs:
                for log in recent_logs:
                    print(f"   {log.get('created_at')}: {log.get('action')} - {log.get('status')} - {log.get('message', '')[:50]}...")
            else:
                print("   No recent activity found")
            
            # Validate model consistency
            print(f"\n🔍 Model consistency validation:")
            consistency = self.db_manager.validate_model_consistency()
            if consistency:
                indexed_files = consistency['indexed_files']
                indexing_log = consistency['indexing_log']
                print(f"   Indexed files: {indexed_files['with_model']}/{indexed_files['total']} with model name")
                print(f"   Log entries: {indexing_log['with_model']}/{indexing_log['total']} with model name")
                
                if indexed_files['without_model'] > 0 or indexing_log['without_model'] > 0:
                    print("   ⚠️  Some entries missing model name - consider running update script")
                else:
                    print("   ✅ All entries have model name")
        
        return total_chunks_processed

def test_qwen_embeddings():
    """Test Qwen3-Embedding-0.6B embedding functionality"""
    print("🧪 Testing Qwen3-Embedding-0.6B Embedding Model")
    print("=" * 40)
    
    try:
        MODEL_NAME = "Qwen/Qwen3-Embedding-0.6B"
        if torch.backends.mps.is_available():
            device = "cpu"   # For Apple Silicon GPU (Metal)
        elif torch.cuda.is_available():
            device = "cuda"  # For NVIDIA GPU
        else:
            device = "cpu" 
        
        print(f"Loading {MODEL_NAME} on {device}...")
        model = SentenceTransformer(MODEL_NAME, device=device)
        
        # Test with sample text
        test_texts = [
            "This is a test document about artificial intelligence.",
            "George Washington was the first president of the United States.",
            '{"url": "https://example.com", "snippet": "Sample search result", "title": "Test Title"}'
        ]
        
        print("✅ Model loaded successfully")
        print("\n🔍 Testing embeddings (no prefix needed for Qwen3):")
        
        for i, text in enumerate(test_texts, 1):
            embedding = model.encode(text, convert_to_tensor=False)
            if hasattr(embedding, 'tolist'):
                embedding = embedding.tolist()
            
            print(f"   {i}. Text: {text[:50]}...")
            print(f"      Embedding dimension: {len(embedding)}")
            print(f"      Sample values: [{embedding[0]:.4f}, {embedding[1]:.4f}, ..., {embedding[-1]:.4f}]")
        
        print("\n✅ Qwen3-Embedding-0.6B embedding test successful!")
        return True
        
    except Exception as e:
        print(f"❌ Qwen3-Embedding-0.6B embedding test failed: {e}")
        print("💡 Make sure the model is available or check your internet connection")
        return False

def show_filename_metadata_example():
    """Show example of how filename metadata is stored"""
    print("\n📋 Filename Metadata Structure:")
    print("=" * 40)
    
    example_filename = "doc_46.txt"
    example_metadata = {
        "filename": example_filename,      # PRIMARY: "doc_46.txt"
        "file_name": example_filename,     # BACKUP: "doc_46.txt"
        "source_file": example_filename,   # LEGACY: "doc_46.txt"
        "title": example_filename,         # TITLE: "doc_46.txt"
        "doc_name": example_filename,      # ALIAS: "doc_46.txt"
        "doc_number": "46",               # NUMBER: "46"
    }
    
    print("📄 For file 'doc_46.txt', metadata contains:")
    for key, value in example_metadata.items():
        print(f"   {key}: '{value}'")
    
    print("\n🔍 Query Examples:")
    print("   # Query by exact filename:")
    print("   filter=[{'filename': {'$eq': 'doc_46.txt'}}]")
    print("   filter=[{'file_name': {'$eq': 'doc_46.txt'}}]")
    print("   filter=[{'doc_name': {'$eq': 'doc_46.txt'}}]")
    print("   ")
    print("   # Query by doc number:")
    print("   filter=[{'doc_number': {'$eq': '46'}}]")
    print("   ")
    print("   # Query by filename pattern:")
    print("   filter=[{'filename': {'$regex': 'doc_.*\\.txt'}}]")
    print("   ")
    print("   # Access filename in results:")
    print("   filename = result['meta']['filename']  # Returns: 'doc_46.txt'")
    
    return True

def main():
    """Main function"""
    print("🚀 Qwen3 Doc File Indexer")
    print("=" * 50)
    
    # Test Qwen3-Embedding-0.6B embeddings first
    print("1. Testing Qwen3-Embedding-0.6B embedding model...")
    if not test_qwen_embeddings():
        print("❌ Cannot proceed without embedding model")
        return
    
    # Show filename metadata structure
    show_filename_metadata_example()
    
    # Configuration
    print("\n2. Configuration:")
    doc_directory = "/Users/raghunandanvenugopal/Downloads/PS-4 Shortlisting Dataset/Shortlisting Dataset/"
    # if not doc_directory:
    #     doc_directory = "/Users/raghunandanvenugopal/Documents/test/"
    
    print(f"\n📁 Directory: {doc_directory}")
    print(f"💡 Mode: Each file will be embedded as one complete chunk")
    
    # Initialize indexer
    try:
        print("\n3. Initializing Qwen3 indexer...")
        indexer = Qwen3DocIndexer(
            doc_directory=doc_directory
        )
        
        # Process all files
        print("\n4. Processing doc files...")
        total_chunks = indexer.process_all_doc_files()
        
        if total_chunks > 0:
            print(f"\n✅ Successfully indexed {total_chunks} complete files with Qwen3-Embedding-0.6B embeddings!")
        else:
            print("\n❌ No files were indexed.")
        
        # Close database connection
        if indexer.db_manager:
            indexer.db_manager.close()
            
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
