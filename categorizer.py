import json
import os
from urllib.parse import quote_plus
from openai import OpenAI

CATEGORIES = [
    'Restaurants',
    'Events',
    'Places to Visit',
    'Media',
    'Hiking',
    'Recipes',
    'Music',
    'Other'
]


def get_openai_client():
    """Get OpenAI client."""
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        return None
    return OpenAI(api_key=api_key)


def generate_google_maps_url(address):
    """Generate a Google Maps search URL from an address."""
    if not address:
        return None
    return f"https://www.google.com/maps/search/?api=1&query={quote_plus(address)}"


def generate_spotify_search_url(artist, song=None):
    """Generate a Spotify search URL."""
    if not artist:
        return None
    query = f"{artist} {song}" if song else artist
    return f"https://open.spotify.com/search/{quote_plus(query)}"


def categorize_link(url, title, description, content):
    """Use AI to categorize a link and extract structured data."""
    client = get_openai_client()

    if not client:
        # Fallback: simple keyword-based categorization
        return fallback_categorize(url, title, description, content)

    prompt = f"""Analyze this webpage and provide categorization and structured data.

URL: {url}
Title: {title}
Description: {description}
Content excerpt: {content[:2000]}

Respond with a JSON object containing:
1. "category": One of {CATEGORIES}
2. "summary": A brief 1-2 sentence summary
3. "ingredients": If this is a recipe, extract ingredients as a JSON array of objects with "name" and "amount" fields. Otherwise null.
4. "address": If this is a location/restaurant/place, extract the full address. Otherwise null.
5. "artist": If this is music-related, extract the artist name. Otherwise null.
6. "song": If this is music-related, extract the song name. Otherwise null.

Return ONLY valid JSON, no other text."""

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a helpful assistant that categorizes web content and extracts structured data. Always respond with valid JSON only."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=1000
        )

        result_text = response.choices[0].message.content.strip()

        # Clean up markdown code blocks if present
        if result_text.startswith('```'):
            result_text = result_text.split('\n', 1)[1]
            if result_text.endswith('```'):
                result_text = result_text[:-3]

        result = json.loads(result_text)

        # Validate category
        if result.get('category') not in CATEGORIES:
            result['category'] = 'Other'

        # Generate URLs for locations and music
        if result.get('address'):
            result['google_maps_url'] = generate_google_maps_url(result['address'])

        if result.get('artist'):
            result['spotify_url'] = generate_spotify_search_url(
                result['artist'],
                result.get('song')
            )

        # Convert ingredients to JSON string if present
        if result.get('ingredients'):
            result['ingredients'] = json.dumps(result['ingredients'])

        return result

    except Exception as e:
        print(f"AI categorization error: {e}")
        return fallback_categorize(url, title, description, content)


def fallback_categorize(url, title, description, content):
    """Simple keyword-based categorization fallback."""
    text = f"{url} {title} {description} {content}".lower()

    if any(word in text for word in ['recipe', 'ingredients', 'cook', 'bake', 'tablespoon', 'teaspoon']):
        return {'category': 'Recipes', 'summary': description}
    elif any(word in text for word in ['restaurant', 'yelp', 'menu', 'dining', 'cafe', 'bar']):
        return {'category': 'Restaurants', 'summary': description}
    elif any(word in text for word in ['hike', 'trail', 'alltrails', 'hiking', 'mountain']):
        return {'category': 'Hiking', 'summary': description}
    elif any(word in text for word in ['event', 'concert', 'festival', 'show', 'ticket']):
        return {'category': 'Events', 'summary': description}
    elif any(word in text for word in ['spotify', 'music', 'song', 'album', 'artist', 'playlist']):
        return {'category': 'Music', 'summary': description}
    elif any(word in text for word in ['article', 'video', 'podcast', 'youtube', 'blog', 'news']):
        return {'category': 'Media', 'summary': description}
    elif any(word in text for word in ['visit', 'attraction', 'museum', 'park', 'landmark']):
        return {'category': 'Places to Visit', 'summary': description}
    else:
        return {'category': 'Other', 'summary': description}
