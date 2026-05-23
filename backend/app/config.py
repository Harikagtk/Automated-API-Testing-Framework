import os
from dataclasses import dataclass, field
from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class Settings:
    mongo_uri: str = os.getenv('MONGO_URI', 'mongodb://localhost:27017')
    db_name: str = os.getenv('DB_NAME', 'api_test_framework')
    allowed_origins: list[str] = field(
        default_factory=lambda: [
            item.strip() for item in os.getenv('ALLOWED_ORIGINS', 'http://localhost:5173').split(',') if item.strip()
        ]
    )


settings = Settings()
