import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse
import re


def get_source_type(url):
    """Determine the source type from the URL."""
    parsed = urlparse(url)
    domain = parsed.netloc.lower()

    if 'instagram.com' in domain:
        return 'instagram'
    elif 'spotify.com' in domain:
        return 'spotify'
    elif 'youtube.com' in domain or 'youtu.be' in domain:
        return 'youtube'
    else:
        return 'web'


def fetch_instagram_embed(url):
    """Fetch Instagram post data via oEmbed API."""
    try:
        oembed_url = f"https://api.instagram.com/oembed?url={url}"
        response = requests.get(oembed_url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            return {
                'title': data.get('title', 'Instagram Post'),
                'description': data.get('title', ''),
                'image_url': data.get('thumbnail_url'),
                'author': data.get('author_name'),
            }
    except Exception:
        pass
    return None


def fetch_url_metadata(url):
    """Fetch metadata from a URL."""
    source_type = get_source_type(url)

    # Handle Instagram specially
    if source_type == 'instagram':
        embed_data = fetch_instagram_embed(url)
        if embed_data:
            return {
                'title': embed_data['title'],
                'description': embed_data['description'],
                'image_url': embed_data['image_url'],
                'content': embed_data['description'],
                'source_type': source_type,
            }

    # Standard web scraping
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
    }

    try:
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')

        # Extract title
        title = None
        og_title = soup.find('meta', property='og:title')
        if og_title and og_title.get('content'):
            title = og_title['content']
        elif soup.title:
            title = soup.title.string

        # Extract description
        description = None
        og_desc = soup.find('meta', property='og:description')
        if og_desc and og_desc.get('content'):
            description = og_desc['content']
        else:
            meta_desc = soup.find('meta', attrs={'name': 'description'})
            if meta_desc and meta_desc.get('content'):
                description = meta_desc['content']

        # Extract image
        image_url = None
        og_image = soup.find('meta', property='og:image')
        if og_image and og_image.get('content'):
            image_url = og_image['content']

        # Extract main content for AI categorization
        content = extract_main_content(soup)

        return {
            'title': title or 'Untitled',
            'description': description,
            'image_url': image_url,
            'content': content,
            'source_type': source_type,
        }

    except Exception as e:
        return {
            'title': 'Could not fetch page',
            'description': str(e),
            'image_url': None,
            'content': '',
            'source_type': source_type,
        }


def extract_main_content(soup):
    """Extract main text content from page for AI categorization."""
    # Remove script and style elements
    for element in soup(['script', 'style', 'nav', 'header', 'footer', 'aside']):
        element.decompose()

    # Try to find main content area
    main_content = soup.find('main') or soup.find('article') or soup.find('body')

    if main_content:
        text = main_content.get_text(separator=' ', strip=True)
        # Clean up whitespace
        text = re.sub(r'\s+', ' ', text)
        # Limit content length for API
        return text[:4000]

    return ''
