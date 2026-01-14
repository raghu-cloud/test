from vecx.vectorx import VectorX
import json
import time
import glob
from sentence_transformers import SentenceTransformer
import torch
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import re
from collections import deque
import hashlib

# Initialize VectorX client
vx = VectorX(token="c24nnhui:0rvYe10p7JIGdayIKx55BJtdLfb4zydw:iw1")

# Create index for web content
vx.delete_index("web_index")
vx.create_index(
    name="web_index",
    dimension=1024,  # E5-large-v2 embedding dimension
    space_type="cosine"
)

# Initialize E5-large-v2 embedding model
MODEL_NAME = "intfloat/e5-large-v2"
print(f"Loading embedding model: {MODEL_NAME}")

device = "cuda" if torch.cuda.is_available() else "cpu"
print(f"Using device: {device}")

embedding_model = SentenceTransformer(MODEL_NAME, device=device)

def generate_embeddings(text):
    """Generate embeddings using E5-large-v2 transformer model"""
    try:
        # For web content, use "passage:" prefix
        prefixed_text = f"passage: {text}"
        
        # Generate embedding
        embedding_vector = embedding_model.encode(prefixed_text, convert_to_tensor=False)
        
        # Convert to list if numpy array
        if hasattr(embedding_vector, 'tolist'):
            embedding_vector = embedding_vector.tolist()
        
        return embedding_vector
        
    except Exception as e:
        print(f"Error generating embedding: {e}")
        return None

class WebScraper:
    def __init__(self, max_pages=50, delay=1):
        self.max_pages = max_pages
        self.delay = delay
        self.visited_urls = set()
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
    
    def clean_text(self, text):
        """Clean and normalize text content"""
        # Remove extra whitespace and newlines
        text = re.sub(r'\s+', ' ', text)
        # Remove special characters but keep basic punctuation
        text = re.sub(r'[^\w\s\.\,\!\?\;\:\-\(\)]', '', text)
        return text.strip()
    
    def extract_text_from_html(self, html_content):
        """Extract meaningful text from HTML"""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style", "nav", "header", "footer", "aside"]):
                script.decompose()
            
            # Get text from main content areas
            main_content = soup.find('main') or soup.find('article') or soup.find('div', class_=re.compile(r'content|main|article'))
            
            if main_content:
                text = main_content.get_text()
            else:
                # Fallback to body text
                text = soup.get_text()
            
            # Clean the text
            cleaned_text = self.clean_text(text)
            
            # Split into chunks if too long (max 1000 chars per chunk)
            chunks = []
            if len(cleaned_text) > 1000:
                words = cleaned_text.split()
                current_chunk = []
                current_length = 0
                
                for word in words:
                    if current_length + len(word) + 1 > 1000:
                        if current_chunk:
                            chunks.append(' '.join(current_chunk))
                            current_chunk = [word]
                            current_length = len(word)
                    else:
                        current_chunk.append(word)
                        current_length += len(word) + 1
                
                if current_chunk:
                    chunks.append(' '.join(current_chunk))
            else:
                chunks = [cleaned_text] if cleaned_text else []
            
            return chunks
            
        except Exception as e:
            print(f"Error extracting text: {e}")
            return []
    
    def get_links_from_page(self, url, html_content):
        """Extract internal links from a page"""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            base_domain = urlparse(url).netloc
            links = set()
            
            for link in soup.find_all('a', href=True):
                href = link['href']
                full_url = urljoin(url, href)
                parsed_url = urlparse(full_url)
                
                # Only include links from the same domain
                if parsed_url.netloc == base_domain:
                    # Remove fragments and query parameters for cleaner URLs
                    clean_url = f"{parsed_url.scheme}://{parsed_url.netloc}{parsed_url.path}"
                    links.add(clean_url)
            
            return links
            
        except Exception as e:
            print(f"Error extracting links: {e}")
            return set()
    
    def scrape_website(self, start_url):
        """Scrape website starting from a URL"""
        print(f"🕷️  Starting to scrape: {start_url}")
        
        to_visit = deque([start_url])
        scraped_data = []
        pages_scraped = 0
        
        while to_visit and pages_scraped < self.max_pages:
            url = to_visit.popleft()
            
            if url in self.visited_urls:
                continue
            
            try:
                print(f"📄 Scraping page {pages_scraped + 1}/{self.max_pages}: {url}")
                
                response = self.session.get(url, timeout=10)
                response.raise_for_status()
                
                self.visited_urls.add(url)
                pages_scraped += 1
                
                # Extract text content
                text_chunks = self.extract_text_from_html(response.text)
                
                # Store each chunk as a separate document
                for i, chunk in enumerate(text_chunks):
                    if len(chunk.strip()) > 100:  # Only store substantial content
                        scraped_data.append({
                            'url': url,
                            'text': chunk,
                            'chunk_index': i,
                            'total_chunks': len(text_chunks)
                        })
                
                # Get more links to visit (only if we haven't reached max pages)
                if pages_scraped < self.max_pages:
                    new_links = self.get_links_from_page(url, response.text)
                    for link in new_links:
                        if link not in self.visited_urls:
                            to_visit.append(link)
                
                # Be respectful - add delay between requests
                time.sleep(self.delay)
                
            except Exception as e:
                print(f"❌ Error scraping {url}: {e}")
                continue
        
        print(f"✅ Scraping completed. Found {len(scraped_data)} text chunks from {pages_scraped} pages")
        return scraped_data

def process_url_json_files(json_directory, max_pages_per_site=20):
    """Process JSON files containing URLs and scrape the websites"""
    
    # Find all JSON files (excluding context files)
    json_files = glob.glob(f"{json_directory}/*.json")
    json_files = [f for f in json_files if 'context' not in f.lower()]
    
    print(f"Found {len(json_files)} non-context JSON files to process")
    
    scraper = WebScraper(max_pages=max_pages_per_site, delay=1)
    index = vx.get_index(name="web_index")
    
    total_indexed = 0
    
    for json_file in json_files:
        print(f"\n🔄 Processing {json_file}")
        
        try:
            with open(json_file, 'r') as f:
                data = json.load(f)
            
            # Extract URLs from JSON (flexible structure)
            urls = extract_urls_from_json(data)
            
            if not urls:
                print(f"⚠️  No URLs found in {json_file}")
                continue
            
            print(f"📍 Found {len(urls)} URLs in {json_file}")
            
            # Scrape each URL
            for url in urls:
                try:
                    scraped_data = scraper.scrape_website(url)
                    
                    # Index the scraped content
                    items_to_upsert = []
                    
                    for data_item in scraped_data:
                        # Generate unique ID
                        url_hash = hashlib.md5(data_item['url'].encode()).hexdigest()[:8]
                        item_id = f"web_{url_hash}_chunk_{data_item['chunk_index']}"
                        
                        # Generate embedding
                        vector = generate_embeddings(data_item['text'])
                        
                        if vector is not None:
                            item = {
                                "id": item_id,
                                "vector": vector,
                                "meta": {
                                    "url": data_item['url'],
                                    "text": data_item['text'],
                                    "chunk_index": data_item['chunk_index'],
                                    "total_chunks": data_item['total_chunks'],
                                    "source_json": json_file
                                },
                                "filter": {
                                    "url": data_item['url'],
                                    "source": "web_scrape"
                                }
                            }
                            items_to_upsert.append(item)
                    
                    # Batch upsert
                    if items_to_upsert:
                        batch_size = 50
                        for i in range(0, len(items_to_upsert), batch_size):
                            batch = items_to_upsert[i:i + batch_size]
                            index.upsert(batch)
                        
                        total_indexed += len(items_to_upsert)
                        print(f"✅ Indexed {len(items_to_upsert)} chunks from {url}")
                    
                except Exception as e:
                    print(f"❌ Error processing URL {url}: {e}")
                    continue
                    
        except Exception as e:
            print(f"❌ Error processing {json_file}: {e}")
            continue
    
    print(f"\n🎉 Web scraping and indexing completed!")
    print(f"📊 Total indexed items: {total_indexed}")
    return total_indexed

def extract_urls_from_json(data):
    """Extract URLs from JSON data (flexible approach)"""
    urls = []
    
    def find_urls_recursive(obj):
        if isinstance(obj, dict):
            for key, value in obj.items():
                if isinstance(value, str) and (value.startswith('http://') or value.startswith('https://')):
                    urls.append(value)
                elif key.lower() in ['url', 'link', 'website', 'href', 'src']:
                    if isinstance(value, str) and ('http' in value):
                        urls.append(value)
                else:
                    find_urls_recursive(value)
        elif isinstance(obj, list):
            for item in obj:
                find_urls_recursive(item)
        elif isinstance(obj, str) and (obj.startswith('http://') or obj.startswith('https://')):
            urls.append(obj)
    
    find_urls_recursive(data)
    return list(set(urls))  # Remove duplicates

if __name__ == "__main__":
    # Set the directory containing JSON files with URLs
    json_directory = "/Users/raghunandanvenugopal/Downloads/final_train/"
    
    print("🚀 Starting web scraper and indexer...")
    
    # Process all JSON files and scrape websites
    total_items = process_url_json_files(json_directory, max_pages_per_site=10)
    
    print(f"\n✅ Process completed! {total_items} web pages indexed.")

