"""The Piazza Application."""

from fastapi import FastAPI
from sqlalchemy import Engine
from sqlalchemy.orm import Session

import modules.auth.routes
import modules.discussions.routes
from database import Base, engine
from modules.discussions.topics_registry import TopicsRegistry


def create_app(db_engine: Engine = engine) -> FastAPI:
    """Create the Piazza FastAPI application."""

    Base.metadata.create_all(bind=db_engine)
    with Session(db_engine) as session:
        TopicsRegistry.init(session)

    app = FastAPI()
    app.include_router(modules.auth.routes.router, prefix="/auth")
    app.include_router(modules.discussions.routes.router)

    @app.get("/")
    def home() -> dict[str, str]:
        return {"greeting": "Welcome to Piazza!"}

    @app.get("/health")
    def get_health() -> dict[str, str]:
        # https://www.moviesoundclips.net/sound-clip.php?id=678
        return {
            "status": "I'm completely operational, "
            "and all my circuits are functioning perfectly."
        }

    return app
