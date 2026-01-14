#!/usr/bin/env python3
"""
Script to manually add model_name column to existing database tables
"""

import psycopg2
from psycopg2.extras import RealDictCursor
import os

def fix_database_schema():
    """Add model_name column to existing tables"""
    print("🔧 Fixing Database Schema")
    print("=" * 40)
    
    try:
        # Connect to database
        connection = psycopg2.connect(
            host=os.getenv('POSTGRES_HOST', 'localhost'),
            port=int(os.getenv('POSTGRES_PORT', '5432')),
            database=os.getenv('POSTGRES_DB', 'rag'),
            user=os.getenv('POSTGRES_USER', 'postgres'),
            password=os.getenv('POSTGRES_PASSWORD')
        )
        connection.autocommit = True
        
        with connection.cursor() as cursor:
            print("📊 Checking current table structure...")
            
            # Check if model_name column exists in indexed_files
            cursor.execute("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'indexed_files' AND column_name = 'model_name'
            """)
            indexed_files_has_model = cursor.fetchone() is not None
            
            # Check if model_name column exists in indexing_log
            cursor.execute("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'indexing_log' AND column_name = 'model_name'
            """)
            indexing_log_has_model = cursor.fetchone() is not None
            
            print(f"   indexed_files has model_name: {indexed_files_has_model}")
            print(f"   indexing_log has model_name: {indexing_log_has_model}")
            
            # Add model_name column to indexed_files if missing
            if not indexed_files_has_model:
                print("➕ Adding model_name column to indexed_files...")
                cursor.execute("""
                    ALTER TABLE indexed_files 
                    ADD COLUMN model_name VARCHAR(255);
                """)
                print("✅ Added model_name to indexed_files")
            else:
                print("✅ indexed_files already has model_name column")
            
            # Add model_name column to indexing_log if missing
            if not indexing_log_has_model:
                print("➕ Adding model_name column to indexing_log...")
                cursor.execute("""
                    ALTER TABLE indexing_log 
                    ADD COLUMN model_name VARCHAR(255);
                """)
                print("✅ Added model_name to indexing_log")
            else:
                print("✅ indexing_log already has model_name column")
            
            # Verify the changes
            print("\n📋 Final table structure:")
            cursor.execute("""
                SELECT column_name, data_type 
                FROM information_schema.columns 
                WHERE table_name = 'indexed_files' 
                ORDER BY ordinal_position
            """)
            indexed_files_columns = cursor.fetchall()
            print("   indexed_files columns:")
            for col in indexed_files_columns:
                print(f"     {col[0]}: {col[1]}")
            
            cursor.execute("""
                SELECT column_name, data_type 
                FROM information_schema.columns 
                WHERE table_name = 'indexing_log' 
                ORDER BY ordinal_position
            """)
            indexing_log_columns = cursor.fetchall()
            print("   indexing_log columns:")
            for col in indexing_log_columns:
                print(f"     {col[0]}: {col[1]}")
        
        connection.close()
        print("\n✅ Database schema fixed successfully!")
        
    except Exception as e:
        print(f"❌ Failed to fix database schema: {e}")
        print("💡 Make sure PostgreSQL is running and credentials are correct")

if __name__ == "__main__":
    fix_database_schema()

