#!/usr/bin/env python3
"""
Quick fix to set PostgreSQL environment variables and test the database

Run this to quickly set up your environment variables for testing.
"""

import os
import getpass

def quick_setup():
    """Quick environment setup"""
    print("🚀 Quick PostgreSQL Environment Setup")
    print("=" * 40)
    
    # Set basic defaults
    os.environ['POSTGRES_HOST'] = 'localhost'
    os.environ['POSTGRES_PORT'] = '5432' 
    os.environ['POSTGRES_DB'] = 'jeopardy_index'
    os.environ['POSTGRES_USER'] = 'postgres'
    
    # Get password
    password = getpass.getpass("Enter PostgreSQL password: ")
    if not password:
        print("❌ Password is required!")
        return False
        
    os.environ['POSTGRES_PASSWORD'] = password
    
    print("✅ Environment variables set for this session")
    
    # Test the connection
    print("\n🧪 Testing database connection...")
    try:
        from database_manager import DatabaseManager
        db = DatabaseManager()
        print("✅ Database connection successful!")
        
        # Show stats
        stats = db.get_indexing_stats()
        print(f"📊 Database: {stats.get('total_files', 0)} files, {stats.get('total_chunks', 0)} chunks")
        
        db.close()
        
        print("\n🎉 Setup complete! You can now run:")
        print("   python jeopardy_indexer.py")
        print("   python t.py")
        print("   python view_database_stats.py")
        
        return True
        
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        print("\n💡 Make sure:")
        print("   - PostgreSQL server is running")
        print("   - Database 'jeopardy_index' exists")
        print("   - Username/password are correct")
        print("\n🔧 To create the database, run: python setup_database.py")
        return False

if __name__ == "__main__":
    quick_setup()
