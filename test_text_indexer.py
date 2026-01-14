#!/usr/bin/env python3
"""
Test script for the text file indexer

This script tests the RecursiveCharacterTextSplitter functionality.
"""

import tempfile
import os
from langchain.text_splitter import RecursiveCharacterTextSplitter

def test_text_splitter():
    """Test the RecursiveCharacterTextSplitter"""
    print("🧪 Testing RecursiveCharacterTextSplitter")
    print("=" * 50)
    
    # Sample text content
    sample_text = """
This is a sample document for testing the RecursiveCharacterTextSplitter.

The RecursiveCharacterTextSplitter is a powerful tool from LangChain that intelligently splits text into chunks. It tries to keep related content together by using different separators in order of preference.

First, it tries to split on paragraphs (double newlines), then on single newlines, then on spaces, and finally on individual characters if needed.

This approach helps maintain semantic coherence in the chunks, which is important for embedding and retrieval tasks.

The splitter also supports overlap between chunks, which can help maintain context across chunk boundaries. This is particularly useful when the text contains information that spans across the natural splitting points.

For example, if we have a long paragraph that gets split, the overlap ensures that some context from the previous chunk is maintained in the next chunk.

This makes the chunked text more suitable for vector search and retrieval applications, where maintaining semantic meaning is crucial for accurate results.
"""
    
    # Test different chunk sizes
    test_configs = [
        {"chunk_size": 200, "chunk_overlap": 50},
        {"chunk_size": 400, "chunk_overlap": 100},
        {"chunk_size": 600, "chunk_overlap": 150}
    ]
    
    for config in test_configs:
        print(f"\n📏 Testing chunk_size={config['chunk_size']}, overlap={config['chunk_overlap']}")
        
        # Initialize splitter
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=config['chunk_size'],
            chunk_overlap=config['chunk_overlap'],
            length_function=len,
            separators=["\n\n", "\n", " ", ""]
        )
        
        # Split the text
        chunks = splitter.split_text(sample_text)
        
        print(f"   📊 Created {len(chunks)} chunks")
        
        for i, chunk in enumerate(chunks, 1):
            print(f"   📄 Chunk {i} (length: {len(chunk)}):")
            print(f"      {chunk[:100]}...")
            print()

def test_file_processing():
    """Test processing a sample text file"""
    print("\n🧪 Testing File Processing")
    print("=" * 40)
    
    # Create a temporary text file
    sample_content = """
WRITTEN QUESTION E-1667/06
by Cristiana Muscardini (UEN), Roberta Angelilli (UEN), Sergio Berlato (UEN) and Umberto Pirilli (UEN)
to the Commission
(20 April 2006)

Subject: Statements made by Mr Batten, MEP

During a plenary sitting of the European Parliament Gerard Batten MEP levelled serious accusations against the former President of the Commission, Romano Prodi, as evidence of his supposed involvement in spying in collaboration with the secret services of the former Soviet Union.

In order to back up his allegations Mr Batten seems to have explicitly named authoritative persons who had supposedly forwarded to him the information he passed on in plenary.

Partly in order to prevent the situation from being exploited in order to poison the political climate at the time of the Italian elections, but above all in order to safeguard the image of the Community institutions, can the Commission say:

1. whether it does not consider it should take immediate action to ascertain the truth regarding the serious allegations made by Mr Batten;

2. whether it does not consider it appropriate to tell Parliament the outcome of such checks as soon as possible, in order to clarify the position of the ex-President of the Commission, Romano Prodi, who during the whole of the last legislature held the highest office in the Commission and represented it both inside and outside the European Union?
"""
    
    # Create temporary file
    temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False)
    temp_file.write(sample_content)
    temp_file.close()
    
    try:
        print(f"✅ Created test file: {os.path.basename(temp_file.name)}")
        print(f"   File size: {len(sample_content)} characters")
        
        # Test the splitting
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=100,
            length_function=len,
            separators=["\n\n", "\n", " ", ""]
        )
        
        chunks = splitter.split_text(sample_content)
        
        print(f"   📊 Split into {len(chunks)} chunks")
        
        for i, chunk in enumerate(chunks, 1):
            print(f"\n   📄 Chunk {i} ({len(chunk)} chars):")
            print(f"      {chunk[:150]}...")
            
        # Show what metadata would be created
        print(f"\n📋 Sample metadata structure:")
        sample_metadata = {
            "title": f"{os.path.basename(temp_file.name)} - Chunk 1",
            "text": chunks[0][:100] + "...",
            "filename": os.path.basename(temp_file.name),
            "chunk_size": len(chunks[0]),
            "total_chunks_available": len(chunks),
            "content_type": "text_file",
            "splitting_method": "RecursiveCharacterTextSplitter"
        }
        
        for key, value in sample_metadata.items():
            print(f"      {key}: {value}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False
    
    finally:
        # Cleanup
        try:
            os.unlink(temp_file.name)
        except:
            pass

def test_langchain_import():
    """Test if LangChain is properly installed"""
    print("🧪 Testing LangChain Installation")
    print("=" * 40)
    
    try:
        from langchain.text_splitter import RecursiveCharacterTextSplitter
        print("✅ LangChain imported successfully")
        
        # Test basic functionality
        splitter = RecursiveCharacterTextSplitter(chunk_size=100, chunk_overlap=20)
        test_text = "This is a test. This is only a test. If this were a real emergency, you would be instructed where to tune for information."
        chunks = splitter.split_text(test_text)
        
        print(f"✅ Text splitting working: {len(chunks)} chunks created")
        return True
        
    except ImportError as e:
        print(f"❌ LangChain not installed: {e}")
        print("💡 Install with: pip install langchain")
        return False
    except Exception as e:
        print(f"❌ Error testing LangChain: {e}")
        return False

def main():
    """Main test function"""
    print("🚀 Text File Indexer Test Suite")
    print("=" * 60)
    
    # Test 1: LangChain import
    if not test_langchain_import():
        print("\n❌ Please install LangChain first:")
        print("   pip install langchain")
        return
    
    # Test 2: Text splitter functionality
    test_text_splitter()
    
    # Test 3: File processing
    test_file_processing()
    
    print("\n🎉 All tests completed!")
    print("✅ Text file indexer is ready to use")
    print("\n🚀 To run the indexer:")
    print("   python text_file_indexer.py")

if __name__ == "__main__":
    main()
