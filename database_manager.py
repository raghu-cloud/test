import psycopg2
from psycopg2.extras import RealDictCursor
import os
from datetime import datetime
import hashlib
import json
from typing import List, Dict, Optional

class DatabaseManager:
    """Manages PostgreSQL database operations for tracking indexed files"""
    
    def __init__(self, 
                 host: str = "localhost",
                 port: int = 5432,
                 database: str = "jeopardy_index",
                 user: str = "postgres",
                 password: str = None):
        """
        Initialize database connection
        
        Args:
            host: PostgreSQL host
            port: PostgreSQL port
            database: Database name
            user: Username
            password: Password (can also be set via environment variable POSTGRES_PASSWORD)
        """
        self.host = host
        self.port = port
        self.database = database
        self.user = user
        self.password = password or os.getenv('POSTGRES_PASSWORD')
        
        if not self.password:
            raise ValueError("PostgreSQL password must be provided either as parameter or POSTGRES_PASSWORD environment variable")
        
        self.connection = None
        self._connect()
        self._create_tables()
    
    def _connect(self):
        """Establish database connection"""
        try:
            self.connection = psycopg2.connect(
                host=self.host,
                port=self.port,
                database=self.database,
                user=self.user,
                password=self.password,
                cursor_factory=RealDictCursor
            )
            self.connection.autocommit = True
            print(f"✅ Connected to PostgreSQL database: {self.database}")
        except psycopg2.OperationalError as e:
            print(f"❌ Failed to connect to PostgreSQL: {e}")
            print("💡 Make sure PostgreSQL is running and database exists")
            raise
    
    def _create_tables(self):
        """Create necessary tables if they don't exist"""
        try:
            with self.connection.cursor() as cursor:
                # Create indexed_files table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS indexed_files (
                        id SERIAL PRIMARY KEY,
                        filename VARCHAR(255) NOT NULL UNIQUE,
                        file_path TEXT NOT NULL,
                        file_hash VARCHAR(64) NOT NULL,
                        file_size BIGINT,
                        indexed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        total_chunks INTEGER DEFAULT 0,
                        file_type VARCHAR(50),
                        metadata JSONB,
                        status VARCHAR(20) DEFAULT 'completed'
                    );
                """)
                
                # Create index on filename for faster lookups
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_indexed_files_filename 
                    ON indexed_files(filename);
                """)
                
                # Create index on file_hash for duplicate detection
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_indexed_files_hash 
                    ON indexed_files(file_hash);
                """)
                
                # Create indexing_log table for detailed logging
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS indexing_log (
                        id SERIAL PRIMARY KEY,
                        filename VARCHAR(255) NOT NULL,
                        action VARCHAR(50) NOT NULL,
                        status VARCHAR(20) NOT NULL,
                        message TEXT,
                        chunks_processed INTEGER DEFAULT 0,
                        model_name VARCHAR(255),
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        metadata JSONB
                    );
                    
                    -- Table for tracking processed queries
                    CREATE TABLE IF NOT EXISTS processed_queries (
                        id SERIAL PRIMARY KEY,
                        query_id INTEGER NOT NULL UNIQUE,
                        query_text TEXT NOT NULL,
                        processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        result_file_path TEXT,
                        top_k_results INTEGER DEFAULT 5,
                        processing_time_seconds FLOAT,
                        status VARCHAR(20) DEFAULT 'completed',
                        model_name VARCHAR(255),
                        metadata JSONB
                    );
                """)
                
                # Add model_name column to processed_queries if it doesn't exist
                cursor.execute("""
                    ALTER TABLE processed_queries 
                    ADD COLUMN IF NOT EXISTS model_name VARCHAR(255)
                """)
                
                print("✅ Database tables created/verified")
                
        except Exception as e:
            print(f"❌ Error creating tables: {e}")
            raise
    
    def calculate_file_hash(self, file_path: str) -> str:
        """Calculate SHA-256 hash of a file"""
        hash_sha256 = hashlib.sha256()
        try:
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_sha256.update(chunk)
            return hash_sha256.hexdigest()
        except Exception as e:
            print(f"❌ Error calculating hash for {file_path}: {e}")
            return ""
    
    def is_file_indexed(self, filename: str, model_name: str) -> bool:
        """
        Check if a file has already been indexed with a specific model
        
        Args:
            filename: Name of the file
            model_name: Name of the embedding model used
            
        Returns:
            True if file is already indexed with the same model, False otherwise
        """
        try:
            with self.connection.cursor() as cursor:
                # Check if file exists with same filename and model_name
                cursor.execute("""
                    SELECT id, filename, model_name, status 
                    FROM indexed_files 
                    WHERE filename = %s AND model_name = %s AND status = 'completed'
                """, (filename, model_name))
                
                result = cursor.fetchone()
                if result:
                    print(f"✅ File {filename} already indexed with {model_name}")
                    return True
                else:
                    # Check if file exists with different model
                    cursor.execute("""
                        SELECT model_name FROM indexed_files 
                        WHERE filename = %s AND status = 'completed'
                    """, (filename,))
                    
                    different_model = cursor.fetchone()
                    if different_model:
                        print(f"🔄 File {filename} indexed with different model ({different_model['model_name']} vs {model_name}) - will re-index")
                    else:
                        print(f"📝 File {filename} not indexed yet - will index")
                    return False
                    
        except Exception as e:
            print(f"❌ Error checking if file is indexed: {e}")
            return False
    
    def mark_file_as_indexed(self, 
                           filename: str, 
                           file_path: str, 
                           total_chunks: int = 0,
                           file_type: str = None,
                           model_name: str = None,
                           metadata: Dict = None) -> bool:
        """
        Mark a file as indexed in the database
        
        Args:
            filename: Name of the file
            file_path: Full path to the file
            total_chunks: Number of chunks/items indexed from this file
            file_type: Type of file (json, txt, etc.)
            model_name: Name of the embedding model used
            metadata: Additional metadata about the file
            
        Returns:
            True if successful, False otherwise
        """
        try:
            file_hash = self.calculate_file_hash(file_path)
            file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
            
            with self.connection.cursor() as cursor:
                # Insert new file record (no conflict handling - allow multiple entries)
                cursor.execute("""
                    INSERT INTO indexed_files 
                    (filename, file_path, file_hash, file_size, total_chunks, file_type, model_name, metadata, status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'completed')
                """, (filename, file_path, file_hash, file_size, total_chunks, file_type, model_name, json.dumps(metadata) if metadata else None))
                
                # Log the indexing action
                self.log_indexing_action(
                    filename=filename,
                    action="indexed",
                    status="completed",
                    message=f"Successfully indexed {total_chunks} chunks with {model_name}",
                    chunks_processed=total_chunks,
                    model_name=model_name,
                    metadata=metadata
                )
                
                print(f"✅ Marked {filename} as indexed ({total_chunks} chunks)")
                return True
                
        except Exception as e:
            print(f"❌ Error marking file as indexed: {e}")
            return False
    
    def log_indexing_action(self, 
                          filename: str, 
                          action: str, 
                          status: str, 
                          message: str = None,
                          chunks_processed: int = 0,
                          model_name: str = None,
                          metadata: Dict = None):
        """Log an indexing action with model_name"""
        try:
            # Ensure model_name is provided for critical operations
            if not model_name and action in ['indexed', 'processing', 'failed']:
                print(f"⚠️  Warning: {action} action for {filename} without model_name")
                model_name = 'unknown_model'
            
            with self.connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO indexing_log 
                    (filename, action, status, message, chunks_processed, model_name, metadata)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (filename, action, status, message, chunks_processed, model_name, json.dumps(metadata) if metadata else None))
                
                print(f"📝 Logged {action} for {filename} with {model_name}")
                
        except Exception as e:
            print(f"❌ Error logging action: {e}")
    
    def get_indexed_files(self, limit: int = 100) -> List[Dict]:
        """Get list of indexed files"""
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("""
                    SELECT filename, file_path, indexed_at, total_chunks, file_type, model_name, status
                    FROM indexed_files 
                    ORDER BY indexed_at DESC 
                    LIMIT %s
                """, (limit,))
                
                return cursor.fetchall()
                
        except Exception as e:
            print(f"❌ Error getting indexed files: {e}")
            return []
    
    def get_indexing_stats(self) -> Dict:
        """Get indexing statistics"""
        try:
            with self.connection.cursor() as cursor:
                # Total files indexed
                cursor.execute("SELECT COUNT(*) as total_files FROM indexed_files")
                total_files = cursor.fetchone()['total_files']
                
                # Total chunks indexed
                cursor.execute("SELECT SUM(total_chunks) as total_chunks FROM indexed_files")
                total_chunks = cursor.fetchone()['total_chunks'] or 0
                
                # Files by type
                cursor.execute("""
                    SELECT file_type, COUNT(*) as count 
                    FROM indexed_files 
                    GROUP BY file_type
                """)
                files_by_type = cursor.fetchall()
                
                # Files by model
                cursor.execute("""
                    SELECT model_name, COUNT(*) as count 
                    FROM indexed_files 
                    WHERE model_name IS NOT NULL
                    GROUP BY model_name
                """)
                files_by_model = cursor.fetchall()
                
                # Recent activity
                cursor.execute("""
                    SELECT DATE(indexed_at) as date, COUNT(*) as files_indexed
                    FROM indexed_files 
                    WHERE indexed_at >= CURRENT_DATE - INTERVAL '7 days'
                    GROUP BY DATE(indexed_at)
                    ORDER BY date DESC
                """)
                recent_activity = cursor.fetchall()
                
                return {
                    'total_files': total_files,
                    'total_chunks': total_chunks,
                    'files_by_type': files_by_type,
                    'files_by_model': files_by_model,
                    'recent_activity': recent_activity
                }
                
        except Exception as e:
            print(f"❌ Error getting stats: {e}")
            return {}
    
    def remove_indexed_file(self, filename: str, model_name: str = None) -> bool:
        """Remove a file from the indexed files list"""
        try:
            with self.connection.cursor() as cursor:
                if model_name:
                    cursor.execute("DELETE FROM indexed_files WHERE filename = %s AND model_name = %s", (filename, model_name))
                else:
                    cursor.execute("DELETE FROM indexed_files WHERE filename = %s", (filename,))
                
                self.log_indexing_action(
                    filename=filename,
                    action="removed",
                    status="completed",
                    message=f"File removed from indexed list (model: {model_name})",
                    model_name=model_name
                )
                
                print(f"✅ Removed {filename} from indexed files (model: {model_name})")
                return True
                
        except Exception as e:
            print(f"❌ Error removing file: {e}")
            return False
    
    def is_query_processed(self, query_id: int, model_name: str = None) -> bool:
        """Check if a query has already been processed with the same model"""
        try:
            cursor = self.connection.cursor()
            if model_name:
                cursor.execute(
                    "SELECT id FROM processed_queries WHERE query_id = %s AND status = 'completed' AND model_name = %s",
                    (query_id, model_name)
                )
            else:
                cursor.execute(
                    "SELECT id FROM processed_queries WHERE query_id = %s AND status = 'completed'",
                    (query_id,)
                )
            result = cursor.fetchone()
            cursor.close()
            return result is not None
        except Exception as e:
            print(f"Error checking query status: {e}")
            return False
    
    def mark_query_as_processed(self, query_id: int, query_text: str, result_file_path: str, 
                               processing_time: float = None, model_name: str = None, metadata: dict = None):
        """Mark a query as processed in the database with model name"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                """
                INSERT INTO processed_queries 
                (query_id, query_text, result_file_path, processing_time_seconds, model_name, metadata)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (query_id) DO UPDATE SET
                    processed_at = CURRENT_TIMESTAMP,
                    result_file_path = EXCLUDED.result_file_path,
                    processing_time_seconds = EXCLUDED.processing_time_seconds,
                    model_name = EXCLUDED.model_name,
                    metadata = EXCLUDED.metadata
                """,
                (query_id, query_text, result_file_path, processing_time, model_name,
                 json.dumps(metadata) if metadata else None)
            )
            self.connection.commit()
            cursor.close()
        except Exception as e:
            print(f"Error marking query as processed: {e}")
            if self.connection:
                self.connection.rollback()
    
    def get_processed_query_stats(self) -> dict:
        """Get statistics about processed queries"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                """
                SELECT 
                    COUNT(*) as total_processed,
                    MAX(query_id) as max_query_id,
                    MIN(query_id) as min_query_id,
                    AVG(processing_time_seconds) as avg_processing_time,
                    MAX(processed_at) as last_processed
                FROM processed_queries 
                WHERE status = 'completed'
                """
            )
            result = cursor.fetchone()
            cursor.close()
            
            if result:
                return {
                    'total_processed': result['total_processed'] or 0,
                    'max_query_id': result['max_query_id'],
                    'min_query_id': result['min_query_id'],
                    'avg_processing_time': float(result['avg_processing_time']) if result['avg_processing_time'] else 0,
                    'last_processed': result['last_processed']
                }
            return {'total_processed': 0}
        except Exception as e:
            print(f"Error getting query stats: {e}")
            return {'total_processed': 0}
    
    def get_unprocessed_query_range(self, total_queries: int) -> tuple:
        """Get the range of unprocessed queries"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                """
                SELECT query_id FROM processed_queries 
                WHERE status = 'completed' 
                ORDER BY query_id
                """
            )
            processed_ids = [row['query_id'] for row in cursor.fetchall()]
            cursor.close()
            
            if not processed_ids:
                return (0, total_queries)  # Start from beginning
            
            # Find the first gap or continue from max
            processed_set = set(processed_ids)
            for i in range(total_queries):
                if i not in processed_set:
                    return (i, total_queries)
            
            # All queries processed
            return (total_queries, total_queries)
            
        except Exception as e:
            print(f"Error getting unprocessed range: {e}")
            return (0, total_queries)
    
    def get_progress_by_model(self, model_name: str = None) -> Dict:
        """Get progress tracking information by model"""
        try:
            with self.connection.cursor() as cursor:
                if model_name:
                    # Get progress for specific model
                    cursor.execute("""
                        SELECT 
                            COUNT(*) as total_files,
                            SUM(total_chunks) as total_chunks,
                            MAX(indexed_at) as last_indexed,
                            MIN(indexed_at) as first_indexed
                        FROM indexed_files 
                        WHERE model_name = %s AND status = 'completed'
                    """, (model_name,))
                    
                    model_stats = cursor.fetchone()
                    
                    # Get recent activity for this model
                    cursor.execute("""
                        SELECT DATE(indexed_at) as date, COUNT(*) as files_indexed
                        FROM indexed_files 
                        WHERE model_name = %s AND status = 'completed'
                        AND indexed_at >= CURRENT_DATE - INTERVAL '7 days'
                        GROUP BY DATE(indexed_at)
                        ORDER BY date DESC
                    """, (model_name,))
                    recent_activity = cursor.fetchall()
                    
                    return {
                        'model_name': model_name,
                        'total_files': model_stats['total_files'] or 0,
                        'total_chunks': model_stats['total_chunks'] or 0,
                        'last_indexed': model_stats['last_indexed'],
                        'first_indexed': model_stats['first_indexed'],
                        'recent_activity': recent_activity
                    }
                else:
                    # Get progress for all models
                    cursor.execute("""
                        SELECT 
                            model_name,
                            COUNT(*) as total_files,
                            SUM(total_chunks) as total_chunks,
                            MAX(indexed_at) as last_indexed
                        FROM indexed_files 
                        WHERE model_name IS NOT NULL AND status = 'completed'
                        GROUP BY model_name
                        ORDER BY last_indexed DESC
                    """)
                    
                    return cursor.fetchall()
                    
        except Exception as e:
            print(f"❌ Error getting progress by model: {e}")
            return {}
    
    def get_indexing_log_by_model(self, model_name: str, limit: int = 100) -> List[Dict]:
        """Get indexing log entries for a specific model"""
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("""
                    SELECT filename, action, status, message, chunks_processed, created_at
                    FROM indexing_log 
                    WHERE model_name = %s
                    ORDER BY created_at DESC 
                    LIMIT %s
                """, (model_name, limit))
                
                return cursor.fetchall()
                
        except Exception as e:
            print(f"❌ Error getting indexing log by model: {e}")
            return []
    
    def validate_model_consistency(self) -> Dict:
        """Validate that model_name is consistently stored in both tables"""
        try:
            with self.connection.cursor() as cursor:
                # Check indexed_files table
                cursor.execute("""
                    SELECT 
                        COUNT(*) as total_files,
                        COUNT(CASE WHEN model_name IS NOT NULL THEN 1 END) as files_with_model,
                        COUNT(CASE WHEN model_name IS NULL THEN 1 END) as files_without_model
                    FROM indexed_files
                """)
                indexed_files_stats = cursor.fetchone()
                
                # Check indexing_log table
                cursor.execute("""
                    SELECT 
                        COUNT(*) as total_logs,
                        COUNT(CASE WHEN model_name IS NOT NULL THEN 1 END) as logs_with_model,
                        COUNT(CASE WHEN model_name IS NULL THEN 1 END) as logs_without_model
                    FROM indexing_log
                """)
                indexing_log_stats = cursor.fetchone()
                
                return {
                    'indexed_files': {
                        'total': indexed_files_stats['total_files'],
                        'with_model': indexed_files_stats['files_with_model'],
                        'without_model': indexed_files_stats['files_without_model']
                    },
                    'indexing_log': {
                        'total': indexing_log_stats['total_logs'],
                        'with_model': indexing_log_stats['logs_with_model'],
                        'without_model': indexing_log_stats['logs_without_model']
                    }
                }
                
        except Exception as e:
            print(f"❌ Error validating model consistency: {e}")
            return {}
    
    def close(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            print("✅ Database connection closed")

# Example usage and testing
if __name__ == "__main__":
    # Test the database manager
    try:
        # Initialize with environment variables or defaults
        db = DatabaseManager(
            host=os.getenv('POSTGRES_HOST', 'localhost'),
            port=int(os.getenv('POSTGRES_PORT', '5432')),
            database=os.getenv('POSTGRES_DB', 'jeopardy_index'),
            user=os.getenv('POSTGRES_USER', 'postgres'),
            password=os.getenv('POSTGRES_PASSWORD')
        )
        
        # Test basic functionality
        print("\n📊 Database Statistics:")
        stats = db.get_indexing_stats()
        print(f"Total Files: {stats.get('total_files', 0)}")
        print(f"Total Chunks: {stats.get('total_chunks', 0)}")
        
        print("\n📁 Recent Files:")
        files = db.get_indexed_files(limit=5)
        for file in files:
            print(f"- {file['filename']} ({file['total_chunks']} chunks) - {file['indexed_at']}")
        
        db.close()
        
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        print("💡 Make sure PostgreSQL is running and environment variables are set")
