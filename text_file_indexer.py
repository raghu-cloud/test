#!/usr/bin/env python3
"""
Text File Indexer with LangChain RecursiveCharacterTextSplitter

This script indexes all text files in the final_train directory using
LangChain's RecursiveCharacterTextSplitter for intelligent chunking.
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

class TextFileIndexer:
    def __init__(self, 
                 text_directory="/Users/raghunandanvenugopal/Downloads/final_train/",
                 index_name="my_index2",
                 chunk_size=2200,
                 chunk_overlap=250):
        """
        Initialize the text file indexer
        
        Args:
            text_directory: Directory containing text files
            index_name: Name of the VectorX index
            chunk_size: Size of text chunks (default: 1000 characters)
            chunk_overlap: Overlap between chunks (default: 200 characters)
        """
        self.text_directory = text_directory
        self.index_name = index_name
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        
        # Initialize VectorX client
        self.vx = VectorX(token="c24nnhui:0rvYe10p7JIGdayIKx55BJtdLfb4zydw:iw1")
        
        # Initialize Database Manager
        try:
            self.db_manager = DatabaseManager(
                host=os.getenv('POSTGRES_HOST', 'localhost'),
                port=int(os.getenv('POSTGRES_PORT', '5432')),
                database=os.getenv('POSTGRES_DB', 'jeopardy_index'),
                user=os.getenv('POSTGRES_USER', 'postgres'),
                password=os.getenv('POSTGRES_PASSWORD')
            )
            print("✅ Database connection established for text indexer")
        except Exception as e:
            print(f"⚠️  Database connection failed: {e}")
            print("📝 Continuing without database tracking...")
            self.db_manager = None
        
        # Initialize Sentence Transformer model
        MODEL_NAME = "intfloat/e5-large-v2"
        print(f"Loading embedding model: {MODEL_NAME}")
        
        device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"Using device: {device}")
        
        self.embedding_model = SentenceTransformer(MODEL_NAME, device=device)
        
        # Initialize LangChain text splitter with optimized separators for the content types
        # Optimized for doc_*.txt files (search results) and other content types
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=[
                "}, {",              # Search result boundaries (doc files) - MOST IMPORTANT
                '"url":',            # URL entry boundaries
                '"snippet":',        # Snippet content boundaries
                '"title":',          # Title boundaries
                "\n\n",              # Paragraphs
                "\n–\n",             # EU document sections  
                ", whereas ",        # Legal document clauses
                ", having regard to ", # Legal document references
                "] ], [",            # JSON context boundaries
                "\n",                # Line breaks
                "–",                 # Dashes/bullets
                ". ",                # Sentence endings
                " ",                 # Word boundaries
                ""                   # Character boundaries (last resort)
            ]
        )
        
        print(f"📝 Text splitter initialized: chunk_size={chunk_size}, overlap={chunk_overlap}")
    
    def generate_embeddings(self, text):
        """Generate embeddings using E5-large-v2 transformer model"""
        try:
            # For text content, use "passage:" prefix
            prefixed_text = f"passage: {text}"
            
            # Generate embedding
            embedding_vector = self.embedding_model.encode(prefixed_text, convert_to_tensor=False)
            
            # Convert to list if numpy array
            if hasattr(embedding_vector, 'tolist'):
                embedding_vector = embedding_vector.tolist()
            
            return embedding_vector
            
        except Exception as e:
            print(f"Error generating embedding: {e}")
            return None
    
    def find_text_files(self):
        """Find all text files in the directory"""
        text_extensions = ['*.txt', '*.text', '*.md', '*.rst', '*.log']
        text_files = []
        
        print(f"🔍 Searching for text files in: {self.text_directory}")
        
        for extension in text_extensions:
            pattern = os.path.join(self.text_directory, "**", extension)
            files = glob.glob(pattern, recursive=True)
            text_files.extend(files)
        
        # Remove duplicates and sort
        text_files = sorted(list(set(text_files)))
        
        print(f"📊 Found {len(text_files)} text files")
        if text_files:
            print("📋 Sample files:")
            for file in text_files[:5]:
                print(f"   - {os.path.basename(file)}")
            if len(text_files) > 5:
                print(f"   ... and {len(text_files) - 5} more")
        
        return text_files
    
    def read_text_file(self, file_path):
        """Read text file with encoding detection"""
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
    
    def process_text_file(self, file_path):
        """Process a single text file and create chunks"""
        filename = os.path.basename(file_path)
        
        # Check if file is already indexed
        if self.db_manager and self.db_manager.is_file_indexed(filename, file_path):
            print(f"⏭️  Skipping {filename} (already indexed)")
            return 0
        
        # Log start of processing
        if self.db_manager:
            self.db_manager.log_indexing_action(
                filename=filename,
                action="processing",
                status="started",
                message="Starting text file processing with RecursiveCharacterTextSplitter"
            )
        
        print(f"🔄 Processing: {filename}")
        
        try:
            # Read file content
            content = self.read_text_file(file_path)
            if not content:
                return 0
            
            # Skip if content is too short
            if len(content.strip()) < 50:
                print(f"⚠️  Skipping {filename}: content too short")
                return 0
            
            # Split text into chunks using LangChain
            text_chunks = self.text_splitter.split_text(content)
            
            if not text_chunks:
                print(f"⚠️  No chunks created for {filename}")
                return 0
            
            print(f"   📝 Created {len(text_chunks)} chunks")
            
            # Get file metadata
            file_stats = os.stat(file_path)
            file_size = file_stats.st_size
            
            # Prepare items for indexing
            items_to_upsert = []
            
            for chunk_idx, chunk_text in enumerate(text_chunks):
                # Skip empty chunks
                if not chunk_text.strip():
                    continue
                
                # Create unique ID
                chunk_hash = hashlib.md5(chunk_text.encode()).hexdigest()[:8]
                item_id = f"text_{filename}_{chunk_idx}_{chunk_hash}"
                
                # Generate embedding
                vector = self.generate_embeddings(chunk_text.strip())
                
                if vector is not None:
                    item = {
                        "id": item_id,
                        "vector": vector,
                        "meta": {
                            # Core fields
                            "title": f"{filename} - Chunk {chunk_idx + 1}",
                            "text": chunk_text.strip(),
                            "document_index": chunk_idx,
                            "total_chunks_available": len(text_chunks),
                            "filename": filename,
                            "source_file": filename,
                            
                            # Text-specific fields
                            "file_path": file_path,
                            "file_size": file_size,
                            "chunk_size": len(chunk_text),
                            "chunk_start": sum(len(c) for c in text_chunks[:chunk_idx]),
                            "chunk_end": sum(len(c) for c in text_chunks[:chunk_idx + 1]),
                            "content_type": "text_file",
                            "splitting_method": "RecursiveCharacterTextSplitter"
                        },
                        "filter": {
                            "filename": filename,
                            "document_index": chunk_idx,
                            "content_type": "text_file",
                            "source": "text_files"
                        }
                    }
                    
                    items_to_upsert.append(item)
            
            if not items_to_upsert:
                print(f"⚠️  No valid chunks to index for {filename}")
                return 0
            
            # Upsert to vector index
            index = self.vx.get_index(name=self.index_name)
            
            # Process in batches
            batch_size = 50
            total_processed = 0
            
            for i in range(0, len(items_to_upsert), batch_size):
                batch = items_to_upsert[i:i + batch_size]
                index.upsert(batch)
                total_processed += len(batch)
                print(f"   ✅ Batch processed: {total_processed}/{len(items_to_upsert)} chunks")
            
            # Mark file as indexed in database
            if self.db_manager:
                file_metadata = {
                    'original_size': len(content),
                    'file_size_bytes': file_size,
                    'total_chunks': len(text_chunks),
                    'processed_chunks': total_processed,
                    'chunk_size_config': self.chunk_size,
                    'chunk_overlap_config': self.chunk_overlap,
                    'splitting_method': 'RecursiveCharacterTextSplitter',
                    'embedding_model': 'intfloat/e5-large-v2',
                    'content_type': 'text_file'
                }
                
                self.db_manager.mark_file_as_indexed(
                    filename=filename,
                    file_path=file_path,
                    total_chunks=total_processed,
                    file_type='txt',
                    metadata=file_metadata
                )
            
            print(f"✅ Completed {filename}: {total_processed} chunks indexed")
            return total_processed
            
        except Exception as e:
            print(f"❌ Error processing {filename}: {e}")
            
            # Log error if database is available
            if self.db_manager:
                self.db_manager.log_indexing_action(
                    filename=filename,
                    action="processing",
                    status="failed",
                    message=f"Error processing text file: {str(e)}"
                )
            
            return 0
    
    def process_all_text_files(self):
        """Process all text files in the directory"""
        # Find all text files
        text_files = self.find_text_files()
        
        if not text_files:
            print("❌ No text files found!")
            return 0
        
        # Filter out already indexed files if database is available
        files_to_process = []
        skipped_files = 0
        
        for file_path in text_files:
            filename = os.path.basename(file_path)
            
            if self.db_manager and self.db_manager.is_file_indexed(filename, file_path):
                print(f"⏭️  Skipping {filename} (already indexed)")
                skipped_files += 1
            else:
                files_to_process.append(file_path)
        
        if skipped_files > 0:
            print(f"📊 Skipped {skipped_files} already indexed files")
        
        if not files_to_process:
            print("✅ All text files are already indexed!")
            return 0
        
        print(f"📝 Processing {len(files_to_process)} new/updated text files")
        print("=" * 70)
        
        total_chunks_processed = 0
        
        for i, file_path in enumerate(files_to_process, 1):
            print(f"\n[{i}/{len(files_to_process)}]", end=" ")
            chunks_processed = self.process_text_file(file_path)
            total_chunks_processed += chunks_processed
            
            # Progress update
            if i % 10 == 0:
                print(f"\n📊 Progress: {i}/{len(files_to_process)} files processed")
        
        print(f"\n🎉 Text file indexing completed!")
        print(f"📊 Total chunks indexed: {total_chunks_processed}")
        print(f"📁 Files processed: {len(files_to_process)}")
        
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
        
        return total_chunks_processed

def main():
    """Main function"""
    print("🚀 Text File Indexer with RecursiveCharacterTextSplitter")
    print("=" * 70)
    
    # Configuration
    text_directory = input("Enter text directory path (default: /Users/raghunandanvenugopal/Downloads/final_train/): ").strip()
    if not text_directory:
        text_directory = "/Users/raghunandanvenugopal/Downloads/final_train/"
    
    chunk_size = input("Enter chunk size (default: 2200): ").strip()
    chunk_size = int(chunk_size) if chunk_size.isdigit() else 2200
    
    chunk_overlap = input("Enter chunk overlap (default: 250): ").strip()
    chunk_overlap = int(chunk_overlap) if chunk_overlap.isdigit() else 250
    
    print(f"\n📁 Directory: {text_directory}")
    print(f"📏 Chunk size: {chunk_size}")
    print(f"🔄 Chunk overlap: {chunk_overlap}")
    
    # Initialize indexer
    try:
        indexer = TextFileIndexer(
            text_directory=text_directory,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )
        
        # Process all files
        total_chunks = indexer.process_all_text_files()
        
        if total_chunks > 0:
            print(f"\n✅ Successfully indexed {total_chunks} text chunks!")
        else:
            print("\n❌ No chunks were indexed.")
        
        # Close database connection
        if indexer.db_manager:
            indexer.db_manager.close()
            
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
