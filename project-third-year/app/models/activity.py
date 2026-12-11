from datetime import datetime
from typing import Optional
from beanie import Document, Link
from pydantic import Field
from pymongo import ASCENDING, DESCENDING, IndexModel
from app.models.user import User

class Activity(Document):
    user_id: Link[User] 
    action_type: str    
    movie_id: int
    movie_title: str
    movie_poster_path: Optional[str] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.utcnow())

    class Settings:
        name = "activities"
        indexes = [
            IndexModel(
                [("user_id.$id", ASCENDING), ("timestamp", DESCENDING)],
                name="idx_user_timestamp",
            ),
            IndexModel(
                [("user_id.$id", ASCENDING), ("action_type", ASCENDING)],
                name="idx_user_action",
            ),
        ]