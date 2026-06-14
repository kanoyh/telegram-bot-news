import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

BOT_TOKEN = os.getenv("BOT_TOKEN")
CHANNEL_ID = os.getenv("CHANNEL_ID")
ADMIN_IDS = list(map(int, os.getenv("ADMIN_IDS", "0").split(",")))

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///news_bot.db")

RSS_FEEDS = {
    "local_news": "https://example.com/rss/local",
    "events": "https://example.com/rss/events",
    "transport": "https://example.com/rss/transport",
}

NEWS_CHECK_INTERVAL = 300
MAX_NEWS_PER_CHECK = 5