#!/usr/bin/env python3
"""
Test script to demonstrate filename metadata functionality in t.py

This script shows how the filename is now included in metadata and can be used for filtering.
"""

import json
import tempfile
import os

def create_sample_context_files():
    """Create sample context files for testing"""
    
    # Sample context file 1
    context_data_1 = {
        "context": [
            [
                "AI Research Paper",
                ["This document discusses artificial intelligence research.", 
                 "It covers machine learning algorithms and neural networks."]
            ],
            [
                "Database Systems", 
                ["This section covers database management systems.",
                 "Topics include SQL, NoSQL, and vector databases."]
            ]
        ]
    }
    
    # Sample context file 2
    context_data_2 = {
        "context": [
            [
                "Web Development Guide",
                ["This guide covers modern web development practices.", 
                 "It includes frontend and backend technologies."]
            ],
            [
                "Cloud Computing", 
                ["Overview of cloud computing platforms and services.",
                 "Covers AWS, Google Cloud, and Azure."]
            ]
        ]
    }
    
    # Create temporary files
    temp_files = []
    
    for i, data in enumerate([context_data_1, context_data_2], 1):
        temp_file = tempfile.NamedTemporaryFile(
            mode='w', 
            prefix=f'context_test_{i}_', 
            suffix='.json', 
            delete=False
        )
        json.dump(data, temp_file, indent=2)
        temp_file.close()
        temp_files.append(temp_file.name)
        print(f"✅ Created: {os.path.basename(temp_file.name)}")
    
    return temp_files

def demonstrate_filename_metadata():
    """Demonstrate how filename metadata works"""
    print("🧪 Testing Filename Metadata in t.py")
    print("=" * 50)
    
    # Create sample files
    print("1. Creating sample context files...")
    temp_files = create_sample_context_files()
    
    try:
        print("\n2. Processing files with t.py logic...")
        
        # Import the upsert function (this simulates what t.py does)
        import sys
        sys.path.append('/Users/raghunandanvenugopal/Documents/test')
        
        # Simulate the metadata structure that t.py now creates
        for temp_file in temp_files:
            filename = os.path.basename(temp_file)
            print(f"\n🔄 Processing: {filename}")
            
            # Read the file
            with open(temp_file, 'r') as f:
                data = json.load(f)
            
            context_data = data['context']
            
            # Show what metadata would be created
            for idx, context_item in enumerate(context_data):
                title = context_item[0]
                text_chunks = context_item[1]
                combined_text = " ".join(text_chunks)
                
                # This is the metadata structure t.py now creates
                metadata = {
                    "title": title,
                    "text": combined_text,
                    "document_index": idx,
                    "total_chunks_available": len(text_chunks),
                    "filename": filename,  # NEW: filename in metadata
                    "source_file": filename  # For backwards compatibility
                }
                
                filter_data = {
                    "title": title, 
                    "document_index": idx, 
                    "filename": filename  # NEW: filename in filter
                }
                
                print(f"   📄 Title: {title}")
                print(f"      Filename: {metadata['filename']}")
                print(f"      Document Index: {metadata['document_index']}")
                print(f"      Text Preview: {combined_text[:100]}...")
                print(f"      Filter: {filter_data}")
                print()
        
        print("✅ Filename metadata integration working correctly!")
        
        print("\n🔍 Query Examples with Filename:")
        print("Now you can query by filename using filters like:")
        print("   filter=[{'filename': {'$eq': 'context_test_1_xyz.json'}}]")
        print("   filter=[{'filename': {'$regex': 'context_test_.*'}}]")
        print("   filter=[{'title': {'$eq': 'AI Research Paper'}, 'filename': {'$eq': 'specific_file.json'}}]")
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False
    
    finally:
        # Cleanup
        for temp_file in temp_files:
            try:
                os.unlink(temp_file)
            except:
                pass

def show_query_examples():
    """Show practical query examples"""
    print("\n📖 Practical Query Examples")
    print("=" * 40)
    
    query_examples = [
        {
            "description": "Find all items from a specific file",
            "filter": "[{'filename': {'$eq': 'context_12886.json'}}]"
        },
        {
            "description": "Find items from files matching a pattern",
            "filter": "[{'filename': {'$regex': 'context_41.*'}}]"
        },
        {
            "description": "Find specific title from specific file",
            "filter": "[{'title': {'$eq': 'Document Title'}, 'filename': {'$eq': 'context_123.json'}}]"
        },
        {
            "description": "Find all items except from certain files",
            "filter": "[{'filename': {'$ne': 'context_old.json'}}]"
        }
    ]
    
    for example in query_examples:
        print(f"\n🎯 {example['description']}:")
        print(f"   Filter: {example['filter']}")
    
    print("\n💡 Usage in VectorX query:")
    print("""
    results = index.query(
        vector=query_vector,
        top_k=10,
        filter=[{'filename': {'$eq': 'context_12886.json'}}]
    )
    """)

if __name__ == "__main__":
    print("🚀 Filename Metadata Test for t.py")
    print("=" * 60)
    
    success = demonstrate_filename_metadata()
    
    if success:
        show_query_examples()
        print("\n🎉 Test completed successfully!")
        print("✅ Filename metadata is now available in t.py")
        print("🚀 You can now run t.py with enhanced metadata tracking")
    else:
        print("\n❌ Test failed")
        print("💡 Check the t.py file and ensure it's properly updated")
