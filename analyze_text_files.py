#!/usr/bin/env python3
"""
Text File Analysis and Chunking Strategy

This script analyzes the text files to determine optimal chunking strategies.
"""

import os
import glob
import json
from pathlib import Path

def analyze_file_content(file_path):
    """Analyze a single file's content and structure"""
    try:
        # Try different encodings
        encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
        content = None
        
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    content = f.read()
                break
            except UnicodeDecodeError:
                continue
        
        if not content:
            return None
        
        # Basic statistics
        file_stats = {
            'filename': os.path.basename(file_path),
            'size_bytes': os.path.getsize(file_path),
            'char_count': len(content),
            'line_count': content.count('\n') + 1,
            'paragraph_count': len([p for p in content.split('\n\n') if p.strip()]),
            'word_count': len(content.split()),
            'avg_line_length': len(content) / (content.count('\n') + 1) if content else 0
        }
        
        # Content type detection
        content_type = detect_content_type(content, file_stats['filename'])
        file_stats['content_type'] = content_type
        
        # Structure analysis
        structure = analyze_structure(content)
        file_stats.update(structure)
        
        return file_stats
        
    except Exception as e:
        print(f"Error analyzing {file_path}: {e}")
        return None

def detect_content_type(content, filename):
    """Detect the type of content in the file"""
    content_lower = content.lower()
    
    # JSON context files
    if content.strip().startswith('{ "context":') or content.strip().startswith('"'):
        return 'json_context'
    
    # European Parliament documents
    if any(marker in content_lower for marker in ['european parliament', 'council decision', 'p6_ta', 'written question']):
        return 'eu_document'
    
    # Legal/Political documents
    if any(marker in content_lower for marker in ['whereas', 'having regard to', 'article', 'regulation']):
        return 'legal_document'
    
    # Wikipedia-style entries
    if content.strip().startswith('"') and '] ]' in content:
        return 'wiki_entries'
    
    # Reports
    if any(marker in content_lower for marker in ['report', 'analysis', 'study', 'findings']):
        return 'report'
    
    return 'general_text'

def analyze_structure(content):
    """Analyze the structural elements of the text"""
    lines = content.split('\n')
    
    structure = {
        'has_headers': False,
        'has_numbered_sections': False,
        'has_bullet_points': False,
        'has_paragraphs': False,
        'has_json_structure': False,
        'avg_paragraph_length': 0,
        'max_line_length': 0,
        'empty_lines': 0
    }
    
    # Check for various structural elements
    for line in lines:
        line = line.strip()
        
        if not line:
            structure['empty_lines'] += 1
            continue
            
        if len(line) > structure['max_line_length']:
            structure['max_line_length'] = len(line)
        
        # Headers (lines that are short and potentially titles)
        if len(line) < 100 and line.isupper():
            structure['has_headers'] = True
        
        # Numbered sections
        if line.startswith(('1.', '2.', '3.', '4.', '5.')) or line.startswith(('(1)', '(2)', '(3)')):
            structure['has_numbered_sections'] = True
        
        # Bullet points
        if line.startswith(('-', '•', '*', '–')):
            structure['has_bullet_points'] = True
        
        # JSON structure
        if line.startswith(('{', '[', '"')) or line.endswith(('}', ']', ',')):
            structure['has_json_structure'] = True
    
    # Paragraph analysis
    paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]
    if paragraphs:
        structure['has_paragraphs'] = True
        structure['avg_paragraph_length'] = sum(len(p) for p in paragraphs) / len(paragraphs)
    
    return structure

def recommend_chunking_strategy(file_stats):
    """Recommend chunking strategy based on file analysis"""
    content_type = file_stats['content_type']
    char_count = file_stats['char_count']
    has_paragraphs = file_stats['has_paragraphs']
    has_numbered_sections = file_stats['has_numbered_sections']
    avg_paragraph_length = file_stats['avg_paragraph_length']
    
    recommendations = {
        'chunk_size': 1000,
        'chunk_overlap': 200,
        'separators': ["\n\n", "\n", " ", ""],
        'strategy': 'default',
        'reasoning': ''
    }
    
    if content_type == 'json_context':
        recommendations.update({
            'chunk_size': 2000,  # Larger chunks for structured data
            'chunk_overlap': 100,
            'separators': ['] ], [', '\n\n', '\n', ' ', ''],
            'strategy': 'json_aware',
            'reasoning': 'JSON context files need larger chunks to preserve structure'
        })
    
    elif content_type == 'eu_document':
        recommendations.update({
            'chunk_size': 1500,
            'chunk_overlap': 300,
            'separators': ['\n–\n', '\n\n', '–', '\n', ' ', ''],
            'strategy': 'legal_document',
            'reasoning': 'EU documents have specific formatting with numbered sections and references'
        })
    
    elif content_type == 'legal_document':
        recommendations.update({
            'chunk_size': 1200,
            'chunk_overlap': 250,
            'separators': ['\n\n', ', whereas ', ', having regard to ', '\n', ' ', ''],
            'strategy': 'legal_structure',
            'reasoning': 'Legal documents benefit from preserving clause structure'
        })
    
    elif content_type == 'wiki_entries':
        recommendations.update({
            'chunk_size': 800,
            'chunk_overlap': 150,
            'separators': ['] ], [', '\n\n', '\n', ' ', ''],
            'strategy': 'wiki_entries',
            'reasoning': 'Wikipedia entries are self-contained and can use smaller chunks'
        })
    
    # Adjust based on file size
    if char_count < 500:
        recommendations.update({
            'chunk_size': char_count,  # Don't split very small files
            'chunk_overlap': 0,
            'strategy': 'no_split',
            'reasoning': f'File too small ({char_count} chars) to split meaningfully'
        })
    
    elif char_count > 50000:  # Very large files
        recommendations.update({
            'chunk_size': 2000,
            'chunk_overlap': 400,
            'strategy': 'large_file',
            'reasoning': f'Large file ({char_count} chars) needs bigger chunks with more overlap'
        })
    
    # Adjust based on paragraph structure
    if has_paragraphs and avg_paragraph_length > 0:
        if avg_paragraph_length > 2000:
            recommendations['chunk_size'] = max(recommendations['chunk_size'], int(avg_paragraph_length * 1.2))
            recommendations['reasoning'] += f' | Long paragraphs ({avg_paragraph_length:.0f} chars avg)'
        elif avg_paragraph_length < 200:
            recommendations['chunk_size'] = min(recommendations['chunk_size'], 800)
            recommendations['reasoning'] += f' | Short paragraphs ({avg_paragraph_length:.0f} chars avg)'
    
    return recommendations

def analyze_all_files():
    """Analyze all text files and provide chunking recommendations"""
    print("🔍 Analyzing Text Files for Optimal Chunking Strategy")
    print("=" * 70)
    
    # Find all text files
    text_extensions = ['*.txt', '*.text', '*.md', '*.rst']
    text_files = []
    
    for extension in text_extensions:
        files = glob.glob(extension)
        text_files.extend(files)
    
    if not text_files:
        print("❌ No text files found in current directory")
        return
    
    print(f"📊 Found {len(text_files)} text files")
    
    # Analyze each file
    all_stats = []
    content_types = {}
    
    for file_path in text_files:
        stats = analyze_file_content(file_path)
        if stats:
            all_stats.append(stats)
            content_type = stats['content_type']
            content_types[content_type] = content_types.get(content_type, 0) + 1
    
    if not all_stats:
        print("❌ No files could be analyzed")
        return
    
    # Summary statistics
    print(f"\n📋 Content Type Distribution:")
    for content_type, count in sorted(content_types.items()):
        print(f"   {content_type}: {count} files")
    
    print(f"\n📏 File Size Analysis:")
    sizes = [s['char_count'] for s in all_stats]
    print(f"   Average size: {sum(sizes) / len(sizes):.0f} characters")
    print(f"   Smallest: {min(sizes)} characters")
    print(f"   Largest: {max(sizes)} characters")
    
    # Sample analysis for each content type
    print(f"\n🎯 Chunking Recommendations by Content Type:")
    print("=" * 50)
    
    analyzed_types = set()
    for stats in all_stats:
        content_type = stats['content_type']
        if content_type in analyzed_types:
            continue
        analyzed_types.add(content_type)
        
        recommendations = recommend_chunking_strategy(stats)
        
        print(f"\n📄 {content_type.upper().replace('_', ' ')}:")
        print(f"   Example file: {stats['filename']}")
        print(f"   File size: {stats['char_count']} chars, {stats['line_count']} lines")
        print(f"   Structure: Paragraphs={stats['has_paragraphs']}, Sections={stats['has_numbered_sections']}")
        print(f"   📏 Recommended chunk size: {recommendations['chunk_size']}")
        print(f"   🔄 Recommended overlap: {recommendations['chunk_overlap']}")
        print(f"   📝 Strategy: {recommendations['strategy']}")
        print(f"   💡 Reasoning: {recommendations['reasoning']}")
        
        # Show sample separators
        separators_str = " → ".join([repr(s) for s in recommendations['separators'][:3]])
        print(f"   ✂️  Separators: {separators_str}...")
    
    # Overall recommendation
    print(f"\n🎯 OVERALL RECOMMENDATION:")
    print("=" * 30)
    
    # Most common content type
    most_common_type = max(content_types.items(), key=lambda x: x[1])[0]
    sample_stats = next(s for s in all_stats if s['content_type'] == most_common_type)
    final_rec = recommend_chunking_strategy(sample_stats)
    
    print(f"Based on analysis of {len(all_stats)} files:")
    print(f"📏 Recommended default chunk_size: {final_rec['chunk_size']}")
    print(f"🔄 Recommended default overlap: {final_rec['chunk_overlap']}")
    print(f"📝 Primary content type: {most_common_type}")
    
    print(f"\n🚀 Suggested RecursiveCharacterTextSplitter config:")
    print(f"""
RecursiveCharacterTextSplitter(
    chunk_size={final_rec['chunk_size']},
    chunk_overlap={final_rec['chunk_overlap']},
    length_function=len,
    separators={final_rec['separators']}
)
""")
    
    return final_rec

if __name__ == "__main__":
    analyze_all_files()
