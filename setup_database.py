#!/usr/bin/env python3
"""
Database setup script for Jeopardy indexer

This script helps set up the PostgreSQL database and tables needed for tracking indexed files.
"""

import os
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

def create_database():
    """Create the PostgreSQL database if it doesn't exist"""
    
    # Database connection parameters
    host = input("PostgreSQL host (default: localhost): ").strip() or "localhost"
    port = input("PostgreSQL port (default: 5432): ").strip() or "5432"
    user = input("PostgreSQL username (default: postgres): ").strip() or "postgres"
    password = input("PostgreSQL password: ").strip()
    database = input("Database name (default: jeopardy_index): ").strip() or "jeopardy_index"
    
    if not password:
        print("❌ Password is required!")
        return False
    
    try:
        # Connect to PostgreSQL server (not to a specific database)
        print(f"🔌 Connecting to PostgreSQL at {host}:{port}...")
        conn = psycopg2.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database='postgres'  # Connect to default database first
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        
        cursor = conn.cursor()
        
        # Check if database exists
        cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (database,))
        exists = cursor.fetchone()
        
        if not exists:
            print(f"📊 Creating database '{database}'...")
            cursor.execute(f'CREATE DATABASE "{database}"')
            print(f"✅ Database '{database}' created successfully!")
        else:
            print(f"✅ Database '{database}' already exists")
        
        cursor.close()
        conn.close()
        
        # Now test connection to the specific database
        print(f"🧪 Testing connection to database '{database}'...")
        test_conn = psycopg2.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database=database
        )
        test_conn.close()
        print("✅ Database connection successful!")
        
        # Create environment variables file
        env_content = f"""# PostgreSQL Database Configuration
POSTGRES_HOST={host}
POSTGRES_PORT={port}
POSTGRES_DB={database}
POSTGRES_USER={user}
POSTGRES_PASSWORD={password}

# Add this to your shell profile (e.g., ~/.bashrc, ~/.zshrc):
# export POSTGRES_HOST={host}
# export POSTGRES_PORT={port}
# export POSTGRES_DB={database}
# export POSTGRES_USER={user}
# export POSTGRES_PASSWORD={password}
"""
        
        with open('database_config.txt', 'w') as f:
            f.write(env_content)
        
        print(f"""
🎉 Database setup completed!

📝 Configuration saved to 'database_config.txt'

🔧 To use the database with the indexer, set these environment variables:
   export POSTGRES_HOST={host}
   export POSTGRES_PORT={port}
   export POSTGRES_DB={database}
   export POSTGRES_USER={user}
   export POSTGRES_PASSWORD={password}

💡 Or add them to your shell profile for permanent use.

🚀 You can now run the jeopardy_indexer.py script!
""")
        
        return True
        
    except psycopg2.OperationalError as e:
        print(f"❌ Failed to connect to PostgreSQL: {e}")
        print("💡 Make sure PostgreSQL is running and credentials are correct")
        return False
    except Exception as e:
        print(f"❌ Error setting up database: {e}")
        return False

def test_database_manager():
    """Test the DatabaseManager class"""
    try:
        from database_manager import DatabaseManager
        
        print("\n🧪 Testing DatabaseManager...")
        
        # Try to initialize with environment variables
        db = DatabaseManager()
        
        # Test basic functionality
        stats = db.get_indexing_stats()
        print(f"✅ Database manager working! Stats: {stats}")
        
        db.close()
        return True
        
    except Exception as e:
        print(f"❌ DatabaseManager test failed: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Jeopardy Indexer Database Setup")
    print("=" * 50)
    
    success = create_database()
    
    if success:
        print("\n" + "=" * 50)
        test_choice = input("Would you like to test the DatabaseManager? (y/n): ").strip().lower()
        if test_choice in ['y', 'yes']:
            test_database_manager()
    
    print("\n✨ Setup complete!")
