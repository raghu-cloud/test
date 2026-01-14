#!/usr/bin/env python3
"""
Query Processing System for Competition Submission

This script processes queries from Queries.json and generates predictions
in the required submission format using Qwen3-Embedding-0.6B model.
"""

import json
import os
import zipfile
from datetime import datetime
from vecx.vectorx import VectorX
from sentence_transformers import SentenceTransformer
import torch
from database_manager import DatabaseManager
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class QueryProcessor:
    def __init__(self, 
                 queries_file="/Users/raghunandanvenugopal/Downloads/PS-4 Shortlisting Dataset/Queries.json",
                 output_dir="/Users/raghunandanvenugopal/Documents/test/query_results_short_list",
                 index_name="qwen_short_list",
                 top_k=5,
                 progress_file="query_progress.json"):
        """
        Initialize the query procezssor
        
        Args:
            queries_file: Path to Queries.json file
            output_dir: Directory to save query result files
            index_name: Name of the VectorX index to query
            top_k: Number of results to return per query (default: 5)
        """
        self.queries_file = queries_file
        self.output_dir = output_dir
        self.index_name = index_name
        self.top_k = top_k
        self.progress_file = os.path.join(output_dir, progress_file)
        
        # Initialize VectorX
        self.vx = VectorX(token=os.getenv('VECTORX_TOKEN', 'c24nnhui:0rvYe10p7JIGdayIKx55BJtdLfb4zydw:iw1'))
        
        # Initialize embedding model (same as used in indexing)
        self.model_name = "Qwen/Qwen3-Embedding-0.6B"
        device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"Loading embedding model: {self.model_name} on {device}")
        self.embedding_model = SentenceTransformer(self.model_name, device=device)
        
        # Initialize database manager (optional)
        try:
            self.db_manager = DatabaseManager(
                host=os.getenv('POSTGRES_HOST', 'localhost'),
                port=int(os.getenv('POSTGRES_PORT', '5432')),
                database=os.getenv('POSTGRES_DB', 'rag'),
                user=os.getenv('POSTGRES_USER', 'postgres'),
                password=os.getenv('POSTGRES_PASSWORD')
            )
            print("✅ Database connection established")
        except Exception as e:
            print(f"⚠️  Database connection failed: {e}")
            self.db_manager = None
        
        # Create output directory
        os.makedirs(self.output_dir, exist_ok=True)
        print(f"📁 Output directory: {self.output_dir}")
    
    def load_progress(self):
        """Load progress from previous run"""
        if os.path.exists(self.progress_file):
            try:
                with open(self.progress_file, 'r') as f:
                    progress = json.load(f)
                print(f"📊 Found previous progress: {progress['completed_queries']} queries completed")
                return progress
            except Exception as e:
                print(f"⚠️  Error loading progress: {e}")
        return {'completed_queries': 0, 'processed_files': [], 'last_query_id': None}
    
    def save_progress(self, completed_queries, processed_files, last_query_id=None):
        """Save current progress"""
        try:
            progress = {
                'completed_queries': completed_queries,
                'processed_files': processed_files,
                'last_query_id': last_query_id,
                'timestamp': datetime.now().isoformat(),
                'total_files': len(processed_files)
            }
            with open(self.progress_file, 'w') as f:
                json.dump(progress, f, indent=2)
        except Exception as e:
            print(f"⚠️  Error saving progress: {e}")
    
    def is_query_processed(self, query_id):
        """Check if a query has already been processed"""
        output_file = os.path.join(self.output_dir, f"query_{query_id}.json")
        return os.path.exists(output_file)
    
    def show_progress_status(self):
        """Show current progress status from database and files"""
        # Count existing query files
        existing_files = [f for f in os.listdir(self.output_dir) 
                         if f.startswith('query_') and f.endswith('.json')]
        
        print(f"\n📊 Progress Status:")
        print(f"   Output directory: {self.output_dir}")
        print(f"   Existing query files: {len(existing_files)}")
        
        # Database statistics
        if self.db_manager:
            try:
                stats = self.db_manager.get_processed_query_stats()
                print(f"\n💾 Database Status:")
                print(f"   Queries in database: {stats['total_processed']}")
                print(f"   Min query ID: {stats.get('min_query_id', 'None')}")
                print(f"   Max query ID: {stats.get('max_query_id', 'None')}")
                print(f"   Last processed: {stats.get('last_processed', 'Never')}")
                if stats.get('avg_processing_time', 0) > 0:
                    print(f"   Avg processing time: {stats['avg_processing_time']:.2f}s")
                
                # Check for discrepancies
                if len(existing_files) != stats['total_processed']:
                    print(f"\n⚠️  Discrepancy: {len(existing_files)} files vs {stats['total_processed']} database records")
                    
            except Exception as e:
                print(f"\n❌ Database error: {e}")
        else:
            print(f"\n⚠️  No database connection")
        
        if existing_files:
            print(f"\n📁 Sample files: {existing_files[:5]}")
            if len(existing_files) > 5:
                print(f"   ... and {len(existing_files) - 5} more")
        
        return {'existing_files': len(existing_files)}
    
    def generate_query_embedding(self, query_text):
        """Generate embedding for a query using the same model as indexing"""
        try:
            # For Qwen3, no prefix is needed (unlike E5 model)
            # Use query text directly
            embedding_vector = self.embedding_model.encode(query_text, convert_to_tensor=False)
            
            # Convert to list if numpy array
            if hasattr(embedding_vector, 'tolist'):
                embedding_vector = embedding_vector.tolist()
            
            return embedding_vector
            
        except Exception as e:
            print(f"❌ Error generating query embedding: {e}")
            return None
    
    def search_documents(self, query_text, query_num):
        """Search for documents relevant to the query"""
        try:
            # Generate query embedding
            query_vector = self.generate_query_embedding(query_text)
            if query_vector is None:
                return []
            
            # Get index
            index = self.vx.get_index(name=self.index_name)
            
            # Perform search
            results = index.query(
                vector=query_vector,
                top_k=self.top_k,
                # You can add filters here if needed
                # filter=[{"source": {"$eq": "context"}}]
            )
            
            # Extract document names from results
            doc_names = []
            for result in results:
                meta = result.get('meta', {})
                
                # Try to get filename from metadata
                filename = meta.get('filename')
                if filename:
                    # Remove extension and use as doc name
                    doc_name = filename
                    doc_names.append(doc_name)
                else:
                    # Fallback: use title or ID
                    doc_name = meta.get('title', result.get('id', f'doc_{len(doc_names)}'))
                    doc_names.append(doc_name)
            
            # Ensure we have exactly top_k results (pad with empty if needed)
            while len(doc_names) < self.top_k:
                doc_names.append(f"placeholder_doc_{len(doc_names)}")
            
            return doc_names[:self.top_k]
            
        except Exception as e:
            print(f"❌ Error searching for query {query_num}: {e}")
            # Return placeholder results if search fails
            return [f"error_doc_{i}" for i in range(self.top_k)]
    
    def process_single_query(self, query_data):
        """Process a single query and generate result file"""
        query_num = query_data['query_num']
        query_text = query_data['query']
        
        print(f"🔍 Processing Query {query_num}: {query_text[:80]}...")
        
        # Search for relevant documents
        doc_names = self.search_documents(query_text, query_num)
        
        # Create result in required format
        result = {
            "query": query_text,
            "response": doc_names
        }
        
        # Save to individual JSON file
        output_file = os.path.join(self.output_dir, f"query_{query_num}.json")
        with open(output_file, 'w') as f:
            json.dump(result, f, indent=2)
        
        print(f"✅ Saved: query_{query_num}.json")
        return output_file
    
    def load_queries(self):
        """Load queries from the JSON file"""
        try:
            with open(self.queries_file, 'r') as f:
                queries = json.load(f)
            
            print(f"📊 Loaded {len(queries)} queries from {os.path.basename(self.queries_file)}")
            return queries
            
        except Exception as e:
            print(f"❌ Error loading queries: {e}")
            return []
    
    def process_all_queries(self):
        """Process all queries and generate result files with database resume capability"""
        # Load queries
        queries = self.load_queries()
        if not queries:
            return []
        
        # Get database statistics
        if self.db_manager:
            stats = self.db_manager.get_processed_query_stats()
            print(f"\n📊 Database Query Status:")
            print(f"   Total queries in file: {len(queries)}")
            print(f"   Already processed: {stats['total_processed']}")
            print(f"   Remaining to process: {len(queries) - stats['total_processed']}")
            if stats['last_processed']:
                print(f"   Last processed: {stats['last_processed']}")
        else:
            print(f"\n⚠️  No database connection - will process all queries")
        
        print(f"\n🚀 Processing {len(queries)} queries with {self.model_name}...")
        print("=" * 60)
        
        processed_files = []
        skipped_count = 0
        
        for i, query_data in enumerate(queries, 1):
            query_id = query_data.get('query_num')
            
            try:
                # Check if already processed in database with same model
                if self.db_manager and self.db_manager.is_query_processed(query_id, self.model_name):
                    skipped_count += 1
                    if skipped_count % 1000 == 0:  # Show skip message less frequently
                        print(f"⏭️  Skipped {skipped_count} queries (already in database with {self.model_name})")
                    continue
                
                # Also check if file exists (backup check)
                if self.is_query_processed(query_id):
                    skipped_count += 1
                    if skipped_count % 1000 == 0:
                        print(f"⏭️  Skipped {skipped_count} queries (files exist)")
                    continue
                
                import time
                start_time = time.time()
                
                output_file = self.process_single_query(query_data)
                processed_files.append(output_file)
                
                processing_time = time.time() - start_time
                
                # Mark as processed in database
                if self.db_manager:
                    self.db_manager.mark_query_as_processed(
                        query_id=query_id,
                        query_text=query_data.get('query', '')[:500],  # Truncate long queries
                        result_file_path=output_file,
                        processing_time=processing_time,
                        model_name=self.model_name,
                        metadata={'top_k': self.top_k, 'index_name': self.index_name, 'embedding_model': self.model_name}
                    )
                
                # Progress update
                if i % 100 == 0:
                    print(f"📊 Progress: {i}/{len(queries)} queries processed, {len(processed_files)} new, {skipped_count} skipped")
                    if self.db_manager:
                        current_stats = self.db_manager.get_processed_query_stats()
                        print(f"💾 Database: {current_stats['total_processed']} total queries completed")
                    
            except Exception as e:
                print(f"❌ Error processing query {query_id}: {e}")
                continue
        
        print(f"\n✅ Processing session completed!")
        print(f"   Model used: {self.model_name}")
        print(f"   New queries processed: {len(processed_files)}")
        print(f"   Queries skipped (already done): {skipped_count}")
        
        if self.db_manager:
            final_stats = self.db_manager.get_processed_query_stats()
            print(f"   Total queries in database: {final_stats['total_processed']}")
            print(f"💾 Progress automatically saved in database with model tracking")
        
        # Show helpful message when all queries are already processed
        if len(processed_files) == 0 and skipped_count > 0:
            print(f"\n💡 All queries were already processed! You can:")
            print(f"   1. Create submission zip with existing results")
            print(f"   2. Check progress with: python process_queries.py --progress")
            print(f"   3. The pipeline will still create a submission zip")
        
        return processed_files
    
    def create_submission_zip(self, team_name="PS04_TEAM"):
        """Create the final submission zip file"""
        zip_filename = f"{team_name}.zip"
        zip_path = os.path.join(os.path.dirname(self.output_dir), zip_filename)
        
        print(f"\n📦 Creating submission zip: {zip_filename}")
        
        try:
            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                # Add all query result files
                for filename in os.listdir(self.output_dir):
                    if filename.startswith('query_') and filename.endswith('.json'):
                        file_path = os.path.join(self.output_dir, filename)
                        zipf.write(file_path, filename)
                        
            print(f"✅ Submission zip created: {zip_path}")
            
            # Show zip contents
            with zipfile.ZipFile(zip_path, 'r') as zipf:
                files_in_zip = zipf.namelist()
                print(f"📊 Zip contains {len(files_in_zip)} files")
                if len(files_in_zip) <= 10:
                    print("   Files:", files_in_zip)
                else:
                    print("   Sample files:", files_in_zip[:5], "...")
            
            return zip_path
            
        except Exception as e:
            print(f"❌ Error creating zip file: {e}")
            return None
    
    def run_full_pipeline(self, team_name="PS04_TEAM"):
        """Run the complete query processing pipeline"""
        print("🚀 Starting Query Processing Pipeline")
        print("=" * 70)
        
        # Show current progress status
        self.show_progress_status()
        
        start_time = datetime.now()
        
        # Process all queries
        processed_files = self.process_all_queries()
        
        # Check if there are any query result files (new or existing)
        existing_files = [f for f in os.listdir(self.output_dir) 
                         if f.startswith('query_') and f.endswith('.json')]
        
        if processed_files or existing_files:
            # Create submission zip (even if no new queries were processed)
            zip_path = self.create_submission_zip(team_name)
            
            end_time = datetime.now()
            duration = end_time - start_time
            
            print(f"\n🎉 Pipeline completed successfully!")
            print(f"⏱️  Total time: {duration}")
            print(f"📊 New queries processed: {len(processed_files)}")
            print(f"📊 Total query files available: {len(existing_files)}")
            print(f"📦 Submission: {zip_path}")
            
            return zip_path
        else:
            print("❌ No query result files found")
            return None

def check_progress_only():
    """Check progress without running queries"""
    print("📊 Progress Check Only")
    print("=" * 30)
    
    processor = QueryProcessor()
    processor.show_progress_status()
    return processor

def main():
    """Main function"""
    import sys
    
    # Check if user wants to see progress only
    if len(sys.argv) > 1 and sys.argv[1] == "--progress":
        check_progress_only()
        return
    
    print("🎯 Competition Query Processing System")
    print("=" * 50)
    
    # Initialize processor
    processor = QueryProcessor()
    print(f"🤖 Using embedding model: {processor.model_name}")
    
    # Run the complete pipeline
    team_name = input("Enter team name (default: PS04_TEAM): ").strip() or "PS04_TEAM"
    
    result = processor.run_full_pipeline(team_name)
    
    if result:
        print(f"\n🏆 Ready for submission: {result}")
    else:
        print("\n❌ Pipeline failed")

if __name__ == "__main__":
    main()
