import feedparser
import re
from datetime import datetime
from typing import List, Optional

from .database import async_session, RSSSource, News
from sqlalchemy import select

def extract_image(entry) -> Optional[str]:
    # media:thumbnail
    if hasattr(entry, "media_thumbnail") and entry.media_thumbnail:
        return entry.media_thumbnail[0].get("url")
    # media:content
    if hasattr(entry, "media_content") and entry.media_content:
        for m in entry.media_content:
            if m.get("medium") == "image" or m.get("type", "").startswith("image"):
                return m.get("url")
    # enclosure
    if hasattr(entry, "enclosures") and entry.enclosures:
        for e in entry.enclosures:
            if e.get("type", "").startswith("image"):
                return e.get("href") or e.get("url")
    # og:image из summary/html
    summary = entry.get("summary", "")
    match = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', summary)
    if match:
        return match.group(1)
    return None

def clean_html(text: str) -> str:
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'\s+', ' ', text).strip()
    if len(text) > 800:
        text = text[:800] + "..."
    return text

async def get_sources() -> List[RSSSource]:
    async with async_session() as session:
        result = await session.execute(select(RSSSource).where(RSSSource.active == True))
        return list(result.scalars().all())

async def add_source(name: str, url: str) -> RSSSource:
    async with async_session() as session:
        source = RSSSource(name=name, url=url)
        session.add(source)
        await session.commit()
        await session.refresh(source)
        return source

async def remove_source(source_id: int) -> bool:
    async with async_session() as session:
        source = await session.get(RSSSource, source_id)
        if source:
            source.active = False
            await session.commit()
            return True
        return False

async def fetch_news_from_source(source: RSSSource) -> List[dict]:
    try:
        feed = feedparser.parse(source.url)
        news_items = []

        for entry in feed.entries[:10]:
            summary = clean_html(entry.get("summary", ""))
            image_url = extract_image(entry)

            news_items.append({
                "title": entry.get("title", "Без заголовка"),
                "summary": summary,
                "url": entry.get("link", ""),
                "image_url": image_url,
                "published": entry.get("published_parsed"),
            })

        return news_items
    except Exception as e:
        print(f"Error fetching {source.url}: {e}")
        return []

def normalize_title(title: str) -> str:
    title = title.lower().strip()
    title = re.sub(r'[^\w\s]', '', title)
    title = re.sub(r'\s+', ' ', title)
    return title

async def is_duplicate(title: str, url: str, session) -> bool:
    existing_url = await session.execute(
        select(News).where(News.url == url)
    )
    if existing_url.scalar_one_or_none():
        return True

    norm_title = normalize_title(title)
    existing_title = await session.execute(
        select(News).where(
            News.title.ilike(f"%{norm_title[:50]}%")
        )
    )
    if existing_title.scalar_one_or_none():
        return True

    return False

async def check_all_sources() -> List[News]:
    from services.importance import calculate_importance

    sources = await get_sources()
    new_news = []

    for source in sources:
        items = await fetch_news_from_source(source)

        async with async_session() as session:
            for item in items:
                if not await is_duplicate(item["title"], item["url"], session):
                    has_image = bool(item.get("image_url"))
                    importance = calculate_importance(
                        item["title"],
                        item["summary"],
                        has_image
                    )

                    news = News(
                        title=item["title"],
                        summary=item["summary"],
                        url=item["url"],
                        image_url=item.get("image_url"),
                        source_id=source.id,
                        importance=importance,
                    )
                    session.add(news)
                    new_news.append(news)

            source.last_check = datetime.utcnow()
            await session.commit()

    return new_news