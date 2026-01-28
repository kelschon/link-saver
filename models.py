from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker

Base = declarative_base()


class Link(Base):
    __tablename__ = 'links'

    id = Column(Integer, primary_key=True)
    url = Column(Text, nullable=False, unique=True)
    title = Column(String(500))
    description = Column(Text)
    image_url = Column(Text)
    category = Column(String(50))
    notes = Column(Text)
    ingredients = Column(Text)  # JSON array for recipes
    address = Column(Text)  # For locations
    google_maps_url = Column(Text)  # Generated Maps link
    spotify_url = Column(Text)  # Generated Spotify link for music
    artist = Column(String(255))  # For music
    source_type = Column(String(50))  # web, instagram, etc.
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'url': self.url,
            'title': self.title,
            'description': self.description,
            'image_url': self.image_url,
            'category': self.category,
            'notes': self.notes,
            'ingredients': self.ingredients,
            'address': self.address,
            'google_maps_url': self.google_maps_url,
            'spotify_url': self.spotify_url,
            'artist': self.artist,
            'source_type': self.source_type,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


def init_db(db_path='sqlite:///links.db'):
    engine = create_engine(db_path)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    return Session()
