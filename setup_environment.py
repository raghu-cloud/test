#!/usr/bin/env python3
"""
Environment setup helper for PostgreSQL database integration

This script helps set up environment variables and test the database connection.
"""

import os
import subprocess
import sys

def check_postgresql_running():
    """Check if PostgreSQL is running"""
    try:
        # Try to connect to PostgreSQL using psql
        result = subprocess.run(['psql', '--version'], 
                              capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            print("✅ PostgreSQL client is installed")
            return True
        else:
            print("❌ PostgreSQL client not found")
            return False
    except (subprocess.TimeoutExpired, FileNotFoundError):
        print("❌ PostgreSQL client not found or not in PATH")
        return False

def get_shell_type():
    """Detect the current shell type"""
    shell = os.environ.get('SHELL', '/bin/bash')
    if 'zsh' in shell:
        return 'zsh', os.path.expanduser('~/.zshrc')
    elif 'bash' in shell:
        return 'bash', os.path.expanduser('~/.bashrc')
    elif 'fish' in shell:
        return 'fish', os.path.expanduser('~/.config/fish/config.fish')
    else:
        return 'bash', os.path.expanduser('~/.bashrc')

def create_env_script():
    """Create a script to set environment variables"""
    print("\n🔧 Setting up environment variables...")
    
    # Get database configuration
    host = input("PostgreSQL host (default: localhost): ").strip() or "localhost"
    port = input("PostgreSQL port (default: 5432): ").strip() or "5432"
    database = input("Database name (default: jeopardy_index): ").strip() or "jeopardy_index"
    user = input("PostgreSQL username (default: postgres): ").strip() or "postgres"
    
    # Get password securely
    import getpass
    password = getpass.getpass("PostgreSQL password: ")
    
    if not password:
        print("❌ Password is required!")
        return False
    
    # Create environment variables
    env_vars = {
        'POSTGRES_HOST': host,
        'POSTGRES_PORT': port,
        'POSTGRES_DB': database,
        'POSTGRES_USER': user,
        'POSTGRES_PASSWORD': password
    }
    
    # Test the connection first
    print("\n🧪 Testing database connection...")
    try:
        from database_manager import DatabaseManager
        db = DatabaseManager(**{k.lower().replace('postgres_', ''): v for k, v in env_vars.items()})
        print("✅ Database connection successful!")
        db.close()
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        print("Please check your PostgreSQL server and credentials.")
        return False
    
    # Create temporary environment script
    env_script_content = f"""#!/bin/bash
# PostgreSQL Environment Variables for Jeopardy Indexer
export POSTGRES_HOST={host}
export POSTGRES_PORT={port}
export POSTGRES_DB={database}
export POSTGRES_USER={user}
export POSTGRES_PASSWORD='{password}'

echo "✅ PostgreSQL environment variables loaded"
echo "Database: $POSTGRES_USER@$POSTGRES_HOST:$POSTGRES_PORT/$POSTGRES_DB"
"""
    
    # Write to temporary script
    with open('set_postgres_env.sh', 'w') as f:
        f.write(env_script_content)
    
    # Make it executable
    os.chmod('set_postgres_env.sh', 0o755)
    
    # Detect shell and provide instructions
    shell_type, shell_config = get_shell_type()
    
    print(f"\n✅ Environment script created: set_postgres_env.sh")
    print("\n🚀 To use the database integration, run ONE of these options:")
    print("\n📋 OPTION 1: Source the environment script (temporary - for this session)")
    print("   source ./set_postgres_env.sh")
    print("   python jeopardy_indexer.py")
    
    print("\n📋 OPTION 2: Export variables manually (temporary - for this session)")
    for key, value in env_vars.items():
        if key == 'POSTGRES_PASSWORD':
            print(f"   export {key}='your_password_here'")
        else:
            print(f"   export {key}={value}")
    
    print(f"\n📋 OPTION 3: Add to your shell profile (permanent)")
    print(f"   Add these lines to {shell_config}:")
    for key, value in env_vars.items():
        if key == 'POSTGRES_PASSWORD':
            print(f"   export {key}='your_password_here'")
        else:
            print(f"   export {key}={value}")
    print(f"   Then run: source {shell_config}")
    
    print("\n📋 OPTION 4: Use Python's os.environ (for testing)")
    print("   You can also set these in your Python script:")
    for key, value in env_vars.items():
        if key == 'POSTGRES_PASSWORD':
            print(f"   os.environ['{key}'] = 'your_password_here'")
        else:
            print(f"   os.environ['{key}'] = '{value}'")
    
    return True

def test_current_environment():
    """Test if environment variables are already set"""
    print("🔍 Checking current environment variables...")
    
    required_vars = [
        'POSTGRES_HOST',
        'POSTGRES_PORT', 
        'POSTGRES_DB',
        'POSTGRES_USER',
        'POSTGRES_PASSWORD'
    ]
    
    missing_vars = []
    for var in required_vars:
        value = os.getenv(var)
        if value:
            display_value = "***" if "PASSWORD" in var else value
            print(f"✅ {var}: {display_value}")
        else:
            print(f"❌ {var}: Not set")
            missing_vars.append(var)
    
    if not missing_vars:
        print("\n✅ All environment variables are set!")
        
        # Test database connection
        try:
            from database_manager import DatabaseManager
            db = DatabaseManager()
            print("✅ Database connection successful!")
            
            # Show some stats
            stats = db.get_indexing_stats()
            print(f"📊 Database contains {stats.get('total_files', 0)} files and {stats.get('total_chunks', 0)} chunks")
            
            db.close()
            return True
        except Exception as e:
            print(f"❌ Database connection failed: {e}")
            return False
    else:
        print(f"\n⚠️  Missing environment variables: {', '.join(missing_vars)}")
        return False

def show_quick_start_guide():
    """Show quick start guide"""
    print("\n📖 QUICK START GUIDE")
    print("=" * 50)
    print("1. Set up PostgreSQL environment variables (use this script)")
    print("2. Test database connection: python test_database_integration.py")
    print("3. Run Jeopardy indexer: python jeopardy_indexer.py")
    print("4. Run Context indexer: python t.py")
    print("5. View statistics: python view_database_stats.py")
    
    print("\n🔧 TROUBLESHOOTING")
    print("- Make sure PostgreSQL server is running")
    print("- Verify database exists (run setup_database.py first)")
    print("- Check username/password are correct")
    print("- Ensure environment variables are set in current shell")

def main():
    """Main function"""
    print("🚀 PostgreSQL Environment Setup Helper")
    print("=" * 50)
    
    # Check PostgreSQL
    if not check_postgresql_running():
        print("\n💡 Please install PostgreSQL first:")
        print("   macOS: brew install postgresql")
        print("   Ubuntu: sudo apt-get install postgresql postgresql-contrib")
        print("   Windows: Download from https://www.postgresql.org/download/")
        return
    
    # Test current environment
    if test_current_environment():
        print("\n🎉 Environment is already configured and working!")
        print("🚀 You can run the indexers now!")
        return
    
    print("\n" + "=" * 50)
    choice = input("Would you like to set up environment variables now? (y/n): ").strip().lower()
    
    if choice in ['y', 'yes']:
        if create_env_script():
            print("\n🎉 Setup completed!")
            print("🚀 Follow the instructions above to start using the indexers")
        else:
            print("\n❌ Setup failed. Please check your PostgreSQL configuration.")
    else:
        show_quick_start_guide()

if __name__ == "__main__":
    main()
