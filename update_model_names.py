#!/usr/bin/env python3
"""
Script to update existing files with the current model name
"""

import psycopg2
from psycopg2.extras import RealDictCursor
import os

def update_model_names():
    """Update existing files with current model name"""
    print("🔄 Updating Model Names")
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
            # Get current model name from environment or use default
            current_model = os.getenv('CURRENT_MODEL', 'Qwen/Qwen3-Embedding-0.6B')
            print(f"🤖 Updating files to use model: {current_model}")
            
            # Update files with unknown_model to current model
            cursor.execute("""
                UPDATE indexed_files 
                SET model_name = %s 
                WHERE model_name = 'unknown_model'
            """, (current_model,))
            
            updated_files = cursor.rowcount
            print(f"✅ Updated {updated_files} files to use {current_model}")
            
            # Update indexing_log as well
            cursor.execute("""
                UPDATE indexing_log 
                SET model_name = %s 
                WHERE model_name = 'unknown_model'
            """, (current_model,))
            
            updated_logs = cursor.rowcount
            print(f"✅ Updated {updated_logs} log entries to use {current_model}")
            
            # Show final status
            cursor.execute("""
                SELECT model_name, COUNT(*) as count 
                FROM indexed_files 
                GROUP BY model_name 
                ORDER BY count DESC
            """)
            model_stats = cursor.fetchall()
            print("\n📊 Final status by model:")
            for stat in model_stats:
                print(f"   {stat['model_name']}: {stat['count']} files")
        
        connection.close()
        print("\n✅ Model names updated successfully!")
        print("💡 Now when you restart the indexer, it should skip already processed files")
        
    except Exception as e:
        print(f"❌ Update failed: {e}")
        print("💡 Make sure PostgreSQL is running and credentials are correct")

if __name__ == "__main__":
    update_model_names()

