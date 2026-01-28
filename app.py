import os
import json
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from dotenv import load_dotenv

from models import init_db, Link
from scraper import fetch_url_metadata
from categorizer import categorize_link, CATEGORIES

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')

# Initialize database
db = init_db()


@app.route('/')
def index():
    """List all links with optional filtering."""
    category = request.args.get('category')
    search = request.args.get('search', '').strip()

    query = db.query(Link)

    if category and category in CATEGORIES:
        query = query.filter(Link.category == category)

    if search:
        search_term = f'%{search}%'
        query = query.filter(
            (Link.title.ilike(search_term)) |
            (Link.notes.ilike(search_term)) |
            (Link.description.ilike(search_term))
        )

    links = query.order_by(Link.created_at.desc()).all()

    return render_template(
        'index.html',
        links=links,
        categories=CATEGORIES,
        current_category=category,
        search=search
    )


@app.route('/add', methods=['POST'])
def add_link():
    """Add a new link."""
    url = request.form.get('url', '').strip()

    if not url:
        flash('Please enter a URL', 'error')
        return redirect(url_for('index'))

    # Check if URL already exists
    existing = db.query(Link).filter(Link.url == url).first()
    if existing:
        flash('This link has already been saved', 'error')
        return redirect(url_for('index'))

    # Fetch metadata
    metadata = fetch_url_metadata(url)

    # Categorize with AI
    categorization = categorize_link(
        url,
        metadata.get('title', ''),
        metadata.get('description', ''),
        metadata.get('content', '')
    )

    # Create new link
    link = Link(
        url=url,
        title=metadata.get('title'),
        description=metadata.get('description'),
        image_url=metadata.get('image_url'),
        source_type=metadata.get('source_type'),
        category=categorization.get('category', 'Other'),
        ingredients=categorization.get('ingredients'),
        address=categorization.get('address'),
        google_maps_url=categorization.get('google_maps_url'),
        spotify_url=categorization.get('spotify_url'),
        artist=categorization.get('artist'),
    )

    db.add(link)
    db.commit()

    flash(f'Link saved and categorized as "{link.category}"', 'success')
    return redirect(url_for('index'))


@app.route('/link/<int:link_id>')
def view_link(link_id):
    """View a single link's details."""
    link = db.query(Link).filter(Link.id == link_id).first()
    if not link:
        flash('Link not found', 'error')
        return redirect(url_for('index'))

    # Parse ingredients JSON if present
    ingredients = None
    if link.ingredients:
        try:
            ingredients = json.loads(link.ingredients)
        except json.JSONDecodeError:
            ingredients = None

    return render_template(
        'link.html',
        link=link,
        ingredients=ingredients,
        categories=CATEGORIES
    )


@app.route('/link/<int:link_id>/edit', methods=['POST'])
def edit_link(link_id):
    """Update a link's category and notes."""
    link = db.query(Link).filter(Link.id == link_id).first()
    if not link:
        flash('Link not found', 'error')
        return redirect(url_for('index'))

    category = request.form.get('category')
    notes = request.form.get('notes', '').strip()

    if category and category in CATEGORIES:
        link.category = category

    link.notes = notes
    link.updated_at = datetime.utcnow()

    db.commit()
    flash('Link updated successfully', 'success')
    return redirect(url_for('view_link', link_id=link_id))


@app.route('/link/<int:link_id>/delete', methods=['POST'])
def delete_link(link_id):
    """Delete a link."""
    link = db.query(Link).filter(Link.id == link_id).first()
    if not link:
        flash('Link not found', 'error')
        return redirect(url_for('index'))

    db.delete(link)
    db.commit()

    flash('Link deleted', 'success')
    return redirect(url_for('index'))


@app.route('/api/links')
def api_links():
    """API endpoint to get all links as JSON."""
    links = db.query(Link).order_by(Link.created_at.desc()).all()
    return jsonify([link.to_dict() for link in links])


if __name__ == '__main__':
    app.run(debug=True, port=5000)
