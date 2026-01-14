#!/usr/bin/env python3
"""
Script to check database status and fix missing model_name values
"""

import psycopg2
from psycopg2.extras import RealDictCursor
import os

def check_database_status():
    """Check database status and fix missing model_name values"""
    print("🔍 Checking Database Status")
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
        
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            # Check total files
            cursor.execute("SELECT COUNT(*) as total FROM indexed_files")
            total_files = cursor.fetchone()['total']
            print(f"📊 Total files in database: {total_files}")
            
            # Check files with model_name
            cursor.execute("SELECT COUNT(*) as total FROM indexed_files WHERE model_name IS NOT NULL")
            files_with_model = cursor.fetchone()['total']
            print(f"📊 Files with model_name: {files_with_model}")
            
            # Check files without model_name
            cursor.execute("SELECT COUNT(*) as total FROM indexed_files WHERE model_name IS NULL")
            files_without_model = cursor.fetchone()['total']
            print(f"📊 Files without model_name: {files_without_model}")
            
            # Show sample files
            print("\n📋 Sample files:")
            cursor.execute("""
                SELECT filename, model_name, indexed_at 
                FROM indexed_files 
                ORDER BY indexed_at DESC 
                LIMIT 5
            """)
            sample_files = cursor.fetchall()
            for file in sample_files:
                model = file['model_name'] or 'NULL'
                print(f"   {file['filename']} - {model} - {file['indexed_at']}")
            
            # If there are files without model_name, update them
            if files_without_model > 0:
                print(f"\n🔧 Updating {files_without_model} files with default model name...")
                
                # Update files without model_name to use a default model
                cursor.execute("""
                    UPDATE indexed_files 
                    SET model_name = 'unknown_model' 
                    WHERE model_name IS NULL
                """)
                print("✅ Updated files with default model name")
                
                # Also update indexing_log
                cursor.execute("""
                    UPDATE indexing_log 
                    SET model_name = 'unknown_model' 
                    WHERE model_name IS NULL
                """)
                print("✅ Updated indexing_log with default model name")
            
            # Show final status
            print("\n📊 Final Status:")
            cursor.execute("SELECT COUNT(*) as total FROM indexed_files WHERE model_name IS NOT NULL")
            final_count = cursor.fetchone()['total']
            print(f"   Files with model_name: {final_count}")
            
            # Show files by model
            cursor.execute("""
                SELECT model_name, COUNT(*) as count 
                FROM indexed_files 
                GROUP BY model_name 
                ORDER BY count DESC
            """)
            model_stats = cursor.fetchall()
            print("\n🤖 Files by model:")
            for stat in model_stats:
                print(f"   {stat['model_name']}: {stat['count']} files")
        
        connection.close()
        print("\n✅ Database status check completed!")
        
    except Exception as e:
        print(f"❌ Database check failed: {e}")
        print("💡 Make sure PostgreSQL is running and credentials are correct")

if __name__ == "__main__":
    check_database_status()
