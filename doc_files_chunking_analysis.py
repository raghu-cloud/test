#!/usr/bin/env python3
"""
Doc Files Chunking Analysis

Analysis of 88 doc_*.txt files to determine optimal chunking strategy.
"""

import os
import json
import re
from langchain.text_splitter import RecursiveCharacterTextSplitter

def analyze_doc_files():
    """Analyze the doc_*.txt files structure and content"""
    print("🔍 Analyzing doc_*.txt Files for Optimal Chunking")
    print("=" * 60)
    
    # Get all doc files
    doc_files = [f for f in os.listdir('.') if f.startswith('doc_') and f.endswith('.txt')]
    doc_files.sort(key=lambda x: int(x.split('_')[1].split('.')[0]))
    
    print(f"📊 Found {len(doc_files)} doc files")
    
    content_types = {
        'search_results': 0,
        'eu_documents': 0,
        'json_structured': 0,
        'plain_text': 0
    }
    
    file_stats = []
    
    for doc_file in doc_files[:20]:  # Analyze first 20 files for patterns
        try:
            with open(doc_file, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            file_size = len(content)
            
            # Detect content type
            content_type = detect_doc_content_type(content)
            content_types[content_type] += 1
            
            # Analyze structure
            structure = analyze_doc_structure(content)
            
            file_stats.append({
                'filename': doc_file,
                'size': file_size,
                'content_type': content_type,
                'structure': structure
            })
            
            print(f"📄 {doc_file}: {file_size} chars, type: {content_type}")
            
        except Exception as e:
            print(f"❌ Error reading {doc_file}: {e}")
    
    print(f"\n📋 Content Type Distribution:")
    for content_type, count in content_types.items():
        print(f"   {content_type}: {count} files")
    
    return file_stats, content_types

def detect_doc_content_type(content):
    """Detect the type of content in doc files"""
    content_lower = content.lower()
    
    # Search results format (URLs, snippets, titles)
    if '"url":' in content and '"snippet":' in content and '"title":' in content:
        return 'search_results'
    
    # EU documents (having regard to, whereas, etc.)
    if any(marker in content_lower for marker in [
        'having regard to', 'whereas', 'european parliament', 'council decision'
    ]):
        return 'eu_documents'
    
    # JSON structured data
    if content.strip().startswith('{') and content.strip().endswith('}'):
        return 'json_structured'
    
    return 'plain_text'

def analyze_doc_structure(content):
    """Analyze structural elements of doc files"""
    structure = {
        'has_urls': bool(re.search(r'https?://', content)),
        'has_snippets': '"snippet":' in content,
        'has_json_structure': content.strip().startswith('{'),
        'has_search_results': '"search_results"' in content,
        'has_legal_markers': any(marker in content.lower() for marker in [
            'having regard to', 'whereas', 'article'
        ]),
        'line_count': content.count('\n') + 1,
        'has_numbered_sections': bool(re.search(r'^\d+\.', content, re.MULTILINE)),
        'url_count': len(re.findall(r'https?://[^\s"]+', content)),
        'snippet_count': content.count('"snippet":')
    }
    
    return structure

def recommend_doc_chunking_strategy():
    """Recommend chunking strategy for doc files"""
    file_stats, content_types = analyze_doc_files()
    
    print(f"\n🎯 CHUNKING STRATEGY RECOMMENDATIONS")
    print("=" * 50)
    
    # Most common type
    primary_type = max(content_types.items(), key=lambda x: x[1])[0]
    print(f"Primary content type: {primary_type}")
    
    if primary_type == 'search_results':
        print(f"\n📍 SEARCH RESULTS CONTENT STRATEGY:")
        print(f"   🔍 Content: Google search results with URLs, snippets, titles")
        print(f"   📏 Recommended chunk_size: 2000-2500 characters")
        print(f"   🔄 Recommended overlap: 200-300 characters")
        print(f"   ✂️  Key separators:")
        print("      1. '}, {' - Between search result entries")
        print("      2. '\"url\":' - Start of new URL entry")
        print("      3. '\"snippet\":' - Start of snippet content")
        print("      4. '\"title\":' - Start of title")
        print("      5. Standard separators")
        
        strategy = {
            'chunk_size': 2200,
            'chunk_overlap': 250,
            'separators': [
                '}, {',           # Between search results
                '"url":',         # URL boundaries  
                '"snippet":',     # Snippet boundaries
                '"title":',       # Title boundaries
                '\n\n',           # Paragraphs
                '\n',             # Lines
                '. ',             # Sentences
                ' ',              # Words
                ''                # Characters
            ],
            'reasoning': 'Search results need larger chunks to preserve complete entries with URL, snippet, and title together'
        }
    
    elif primary_type == 'eu_documents':
        print(f"\n📍 EU DOCUMENTS STRATEGY:")
        print(f"   🏛️ Content: European Parliament documents with legal structure")
        print(f"   📏 Recommended chunk_size: 1800-2000 characters")
        print(f"   🔄 Recommended overlap: 300-400 characters")
        print(f"   ✂️  Key separators:")
        print("      1. '– having regard to' - Legal references")
        print("      2. ', whereas ' - Legal clauses")
        print("      3. Numbered sections")
        
        strategy = {
            'chunk_size': 1900,
            'chunk_overlap': 350,
            'separators': [
                '– having regard to',
                ', whereas ',
                ';\n',
                '\n\n',
                '\n',
                '. ',
                ' ',
                ''
            ],
            'reasoning': 'EU documents have complex legal structure requiring careful preservation of clause relationships'
        }
    
    else:  # Mixed or other content
        print(f"\n📍 MIXED CONTENT STRATEGY:")
        print(f"   📄 Content: Mixed document types")
        print(f"   📏 Recommended chunk_size: 2000 characters")
        print(f"   🔄 Recommended overlap: 300 characters")
        
        strategy = {
            'chunk_size': 2000,
            'chunk_overlap': 300,
            'separators': [
                '}, {',           # JSON boundaries
                '"url":',         # URL boundaries
                '– having regard to',  # Legal markers
                ', whereas ',     # Legal clauses
                '\n\n',           # Paragraphs
                '\n',             # Lines
                '. ',             # Sentences
                ' ',              # Words
                ''                # Characters
            ],
            'reasoning': 'Flexible strategy to handle multiple content types in doc files'
        }
    
    print(f"\n🚀 RECOMMENDED CONFIGURATION:")
    print(f"""
RecursiveCharacterTextSplitter(
    chunk_size={strategy['chunk_size']},
    chunk_overlap={strategy['chunk_overlap']},
    length_function=len,
    separators={strategy['separators']}
)
""")
    
    print(f"💡 Reasoning: {strategy['reasoning']}")
    
    return strategy

def test_chunking_on_sample():
    """Test the recommended chunking on a sample doc file"""
    print(f"\n🧪 TESTING CHUNKING ON SAMPLE FILE")
    print("=" * 40)
    
    # Find a sample file
    doc_files = [f for f in os.listdir('.') if f.startswith('doc_') and f.endswith('.txt')]
    if not doc_files:
        print("No doc files found for testing")
        return
    
    sample_file = doc_files[0]
    
    try:
        with open(sample_file, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        print(f"📄 Testing with: {sample_file}")
        print(f"📏 File size: {len(content)} characters")
        
        # Test recommended strategy
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=2200,
            chunk_overlap=250,
            length_function=len,
            separators=[
                '}, {',
                '"url":',
                '"snippet":',
                '"title":',
                '\n\n',
                '\n',
                '. ',
                ' ',
                ''
            ]
        )
        
        chunks = splitter.split_text(content)
        
        print(f"📊 Created {len(chunks)} chunks")
        print(f"📏 Average chunk size: {sum(len(c) for c in chunks) / len(chunks):.0f} characters")
        
        for i, chunk in enumerate(chunks[:3], 1):
            print(f"\n📄 Chunk {i} ({len(chunk)} chars):")
            print(f"   {chunk[:150]}...")
            if '}, {' in chunk:
                print(f"   ✅ Contains search result boundaries")
            if '"url":' in chunk:
                print(f"   ✅ Contains URL entries")
            if '"snippet":' in chunk:
                print(f"   ✅ Contains snippet content")
        
        if len(chunks) > 3:
            print(f"\n... and {len(chunks) - 3} more chunks")
        
    except Exception as e:
        print(f"❌ Error testing chunking: {e}")

if __name__ == "__main__":
    strategy = recommend_doc_chunking_strategy()
    test_chunking_on_sample()
    
    print(f"\n🎊 ANALYSIS COMPLETE!")
    print(f"✅ Optimal chunking strategy determined for doc_*.txt files")
    print(f"🚀 Ready to implement in text_file_indexer.py")
