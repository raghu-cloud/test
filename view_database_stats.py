#!/usr/bin/env python3
"""
View database statistics for the Jeopardy indexer

This script displays information about indexed files and indexing activity.
"""

import os
from database_manager import DatabaseManager
from datetime import datetime

def display_stats():
    """Display comprehensive database statistics"""
    try:
        # Initialize database manager
        db = DatabaseManager(
            host=os.getenv('POSTGRES_HOST', 'localhost'),
            port=int(os.getenv('POSTGRES_PORT', '5432')),
            database=os.getenv('POSTGRES_DB', 'jeopardy_index'),
            user=os.getenv('POSTGRES_USER', 'postgres'),
            password=os.getenv('POSTGRES_PASSWORD')
        )
        
        print("🎯 Jeopardy Indexer Database Statistics")
        print("=" * 60)
        
        # Get overall statistics
        stats = db.get_indexing_stats()
        
        print(f"\n📊 OVERALL STATISTICS")
        print(f"   Total Files Indexed: {stats.get('total_files', 0)}")
        print(f"   Total Chunks/Items: {stats.get('total_chunks', 0)}")
        
        # Files by type
        files_by_type = stats.get('files_by_type', [])
        if files_by_type:
            print(f"\n📁 FILES BY TYPE")
            for file_type in files_by_type:
                file_type_name = file_type.get('file_type') or 'unknown'
                count = file_type.get('count', 0)
                print(f"   {file_type_name}: {count} files")
        
        # Recent activity
        recent_activity = stats.get('recent_activity', [])
        if recent_activity:
            print(f"\n📅 RECENT ACTIVITY (Last 7 days)")
            for activity in recent_activity:
                date = activity.get('date')
                files_indexed = activity.get('files_indexed', 0)
                print(f"   {date}: {files_indexed} files indexed")
        
        # Recent files
        print(f"\n📝 RECENTLY INDEXED FILES")
        recent_files = db.get_indexed_files(limit=10)
        
        if recent_files:
            for file in recent_files:
                filename = file['filename']
                indexed_at = file['indexed_at']
                total_chunks = file['total_chunks']
                file_type = file.get('file_type', 'unknown')
                status = file.get('status', 'unknown')
                
                # Format the timestamp
                if isinstance(indexed_at, str):
                    try:
                        indexed_at = datetime.fromisoformat(indexed_at.replace('Z', '+00:00'))
                    except:
                        pass
                
                time_str = indexed_at.strftime("%Y-%m-%d %H:%M") if hasattr(indexed_at, 'strftime') else str(indexed_at)
                
                print(f"   📄 {filename}")
                print(f"      Type: {file_type} | Chunks: {total_chunks} | Status: {status}")
                print(f"      Indexed: {time_str}")
                print()
        else:
            print("   No files found in database")
        
        # Show sample metadata
        print(f"\n🔍 SAMPLE FILE DETAILS")
        if recent_files:
            sample_file = recent_files[0]
            print(f"   File: {sample_file['filename']}")
            print(f"   Path: {sample_file.get('file_path', 'N/A')}")
            print(f"   Size: {sample_file.get('file_size', 'N/A')} bytes")
            print(f"   Hash: {sample_file.get('file_hash', 'N/A')[:16]}...")
        
        db.close()
        
    except Exception as e:
        print(f"❌ Error displaying stats: {e}")
        print("💡 Make sure PostgreSQL is running and environment variables are set")

def list_all_files():
    """List all indexed files with details"""
    try:
        db = DatabaseManager()
        
        print("\n📋 ALL INDEXED FILES")
        print("=" * 80)
        
        all_files = db.get_indexed_files(limit=1000)  # Get more files
        
        if not all_files:
            print("No files found in database")
            return
        
        print(f"Found {len(all_files)} indexed files:\n")
        
        for i, file in enumerate(all_files, 1):
            filename = file['filename']
            indexed_at = file['indexed_at']
            total_chunks = file['total_chunks']
            file_type = file.get('file_type', 'unknown')
            status = file.get('status', 'unknown')
            
            time_str = indexed_at.strftime("%Y-%m-%d %H:%M") if hasattr(indexed_at, 'strftime') else str(indexed_at)
            
            print(f"{i:3d}. {filename}")
            print(f"     Type: {file_type} | Chunks: {total_chunks} | Status: {status} | {time_str}")
        
        db.close()
        
    except Exception as e:
        print(f"❌ Error listing files: {e}")

def main():
    """Main function with menu"""
    while True:
        print("\n🎯 Jeopardy Indexer Database Viewer")
        print("=" * 40)
        print("1. View Statistics")
        print("2. List All Files")
        print("3. Exit")
        
        choice = input("\nSelect option (1-3): ").strip()
        
        if choice == '1':
            display_stats()
        elif choice == '2':
            list_all_files()
        elif choice == '3':
            print("👋 Goodbye!")
            break
        else:
            print("❌ Invalid choice. Please select 1, 2, or 3.")

if __name__ == "__main__":
    main()
