import requests
from bs4 import BeautifulSoup
import time
import re
from urllib.parse import urljoin, urlparse
from collections import deque

class SimpleWebScraper:
    def __init__(self, delay=1):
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
        text = re.sub(r'[^\w\s\.\,\!\?\;\:\-\(\)\'\"]', '', text)
        return text.strip()
    
    def extract_text_from_html(self, html_content, url):
        """Extract and print meaningful text from HTML"""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Get page title
            title = soup.find('title')
            if title:
                print(f"\n📄 PAGE TITLE: {title.get_text().strip()}")
                print("=" * 80)
            
            # Remove script and style elements
            for script in soup(["script", "style", "nav", "header", "footer", "aside", "form"]):
                script.decompose()
            
            # Try to find main content areas
            main_content = (
                soup.find('main') or 
                soup.find('article') or 
                soup.find('div', class_=re.compile(r'content|main|article|post|body')) or
                soup.find('div', id=re.compile(r'content|main|article|post|body'))
            )
            
            if main_content:
                text = main_content.get_text()
                print("📝 MAIN CONTENT:")
            else:
                # Fallback to body text
                body = soup.find('body')
                if body:
                    text = body.get_text()
                    print("📝 BODY CONTENT:")
                else:
                    text = soup.get_text()
                    print("📝 ALL CONTENT:")
            
            # Clean the text
            cleaned_text = self.clean_text(text)
            
            if cleaned_text:
                # Print text in chunks for readability
                words = cleaned_text.split()
                current_line = []
                line_length = 0
                
                for word in words:
                    if line_length + len(word) + 1 > 100:  # Wrap at ~100 characters
                        if current_line:
                            print(' '.join(current_line))
                            current_line = [word]
                            line_length = len(word)
                    else:
                        current_line.append(word)
                        line_length += len(word) + 1
                
                if current_line:
                    print(' '.join(current_line))
                
                print(f"\n📊 STATS: {len(words)} words, {len(cleaned_text)} characters")
            else:
                print("⚠️  No readable text content found")
            
            print("-" * 80)
            
        except Exception as e:
            print(f"❌ Error extracting text from {url}: {e}")
    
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
                    if clean_url != url and clean_url not in self.visited_urls:
                        links.add(clean_url)
            
            return links
            
        except Exception as e:
            print(f"❌ Error extracting links from {url}: {e}")
            return set()
    
    def scrape_single_page(self, url):
        """Scrape a single page and print its content"""
        print(f"\n🌐 SCRAPING: {url}")
        print("=" * 100)
        
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            print(f"✅ Status: {response.status_code}")
            print(f"📄 Content-Type: {response.headers.get('content-type', 'unknown')}")
            
            # Extract and print text content
            self.extract_text_from_html(response.text, url)
            
            return response.text
            
        except requests.exceptions.RequestException as e:
            print(f"❌ Network Error: {e}")
            return None
        except Exception as e:
            print(f"❌ Error scraping {url}: {e}")
            return None
    
    def scrape_website(self, start_url, max_pages=5):
        """Scrape multiple pages from a website"""
        # print(f"🕷️  STARTING WEB SCRAPER")
        # print(f"🎯 Target: {start_url}")
        # print(f"📊 Max pages: {max_pages}")
        # print("=" * 100)
        
        to_visit = deque([start_url])
        pages_scraped = 0
        
        while to_visit and pages_scraped < max_pages:
            url = to_visit.popleft()
            
            if url in self.visited_urls:
                continue
            
            # Scrape the page
            html_content = self.scrape_single_page(url)
            
            if html_content:
                self.visited_urls.add(url)
                pages_scraped += 1
                
                print(f"✅ Page {pages_scraped}/{max_pages} completed")
                
                # Get more links to visit (only if we haven't reached max pages)
                if pages_scraped < max_pages:
                    new_links = self.get_links_from_page(url, html_content)
                    print(f"🔗 Found {len(new_links)} internal links")
                    
                    # Add some links to visit queue
                    for link in list(new_links)[:3]:  # Limit to 3 new links per page
                        to_visit.append(link)
                
                # Be respectful - add delay between requests
                if pages_scraped < max_pages:
                    print(f"⏳ Waiting {self.delay} seconds...")
                    time.sleep(self.delay)
            
            print("\n" + "="*100)
        
        print(f"\n🎉 SCRAPING COMPLETED!")
        print(f"📊 Total pages scraped: {pages_scraped}")
        print(f"🔗 Total URLs visited: {len(self.visited_urls)}")

def scrape_from_url_list(urls, max_pages_per_site=3):
    """Scrape multiple URLs from a list"""
    scraper = SimpleWebScraper(delay=1)
    
    print(f"🚀 BATCH SCRAPING {len(urls)} WEBSITES")
    print("=" * 100)
    
    for i, url in enumerate(urls, 1):
   
        scraper.scrape_website(url, max_pages=max_pages_per_site)
        
        if i < len(urls):
            print(f"\n⏳ Waiting before next website...")
            time.sleep(2)

if __name__ == "__main__":
    # Create scraper instance
    scraper = SimpleWebScraper(delay=1)
    
    print("🕷️  SIMPLE WEB SCRAPER")
    print("=" * 50)
    
    # Example 1: Scrape a single page
    print("\n📄 SINGLE PAGE SCRAPING EXAMPLE:")
    single_url = "https://example.com"
    scraper.scrape_single_page(single_url)
    
    # Example 2: Scrape multiple pages from a website
    print("\n🌐 MULTI-PAGE SCRAPING EXAMPLE:")
    website_url = "https://example.com"
    scraper.scrape_website(website_url, max_pages=3)
    
    # Example 3: Scrape from a list of URLs
    print("\n📋 BATCH SCRAPING EXAMPLE:")
    url_list = [
      "https://www.ownerdirect.com/accommodation/caribbean&sa=U&ved=0ahUKEwi5nJ3Yq4HQAhWBcyYKHRMiCHUQFgj-AjBi&usg=AFQjCNGONoI2CX5qkkwhPPRaSnyrXwfAdg"
    ]
    scrape_from_url_list(url_list, max_pages_per_site=2)
    

