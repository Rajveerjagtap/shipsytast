import os
import logging
from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker, relationship, Session
from sqlalchemy.engine.url import make_url
from sqlalchemy.exc import OperationalError, SQLAlchemyError

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_database_url() -> str:
    """Resolve database URL preference:
    1. Use DATABASE_URL (e.g., Railway Postgres)
    2. If not present and running on Railway, use /app/data/assessment.db (persistent volume)
    3. Fallback to local ./data/assessment.db for development
    """
    # 1. Primary: explicit DATABASE_URL (Postgres plugin)
    env_db = os.getenv("DATABASE_URL")
    if env_db:
        logger.info("Using DATABASE_URL from environment")
        return env_db

    # 2. Railway persistent SQLite
    if os.getenv("RAILWAY_ENVIRONMENT"):
        db_dir = "/app/data"
        os.makedirs(db_dir, exist_ok=True)
        db_path = os.path.join(db_dir, "assessment.db")
        logger.info(f"Using Railway SQLite database path: {db_path}")
        return f"sqlite:///{db_path}"

    # 3. Local development SQLite
    db_dir = os.path.join(os.getcwd(), "data")
    os.makedirs(db_dir, exist_ok=True)
    db_path = os.path.join(db_dir, "assessment.db")
    logger.info(f"Using local SQLite database path: {db_path}")
    return f"sqlite:///{db_path}"

# Get the database URL
DATABASE_URL = get_database_url()

# Normalize PostgreSQL URL format if necessary
if isinstance(DATABASE_URL, str) and DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

# Configure engine with proper settings for production and development
try:
    if DATABASE_URL.startswith("sqlite"):
        engine = create_engine(
            DATABASE_URL,
            connect_args={"check_same_thread": False}
        )
    else:
        engine = create_engine(
            DATABASE_URL,
            pool_size=5,
            pool_timeout=30,
            pool_recycle=1800,  # Recycle connections every 30 minutes
            max_overflow=2,
            connect_args={
                "sslmode": "require",
                "connect_timeout": 30
            }
        )

        # Add connection health check
        @event.listens_for(engine, "engine_connect")
        def ping_connection(connection, branch):
            if branch:
                return
            try:
                connection.scalar("SELECT 1")
            except Exception:
                logger.error("Database connection check failed")
                connection.close()
                raise
except SQLAlchemyError as e:
    logger.error(f"Failed to create database engine: {str(e)}")
    raise
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
