from typing import List, Optional
from datetime import datetime

from .database import async_session, News
from sqlalchemy import select, func

async def search_news(query: str, limit: int = 10) -> List[News]:
    async with async_session() as session:
        result = await session.execute(
            select(News)
            .where(News.title.ilike(f"%{query}%") | News.summary.ilike(f"%{query}%"))
            .where(News.published == True)
            .order_by(News.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

async def get_pending_news(limit: int = 10) -> List[News]:
    async with async_session() as session:
        result = await session.execute(
            select(News)
            .where(News.approved == False, News.published == False)
            .order_by(News.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

async def approve_news(news_id: int) -> Optional[News]:
    async with async_session() as session:
        news = await session.get(News, news_id)
        if news:
            news.approved = True
            news.published = True
            news.sent_to_channel = True
            news.published_at = datetime.utcnow()
            await session.commit()
            return news
        return None

async def reject_news(news_id: int) -> bool:
    async with async_session() as session:
        news = await session.get(News, news_id)
        if news:
            await session.delete(news)
            await session.commit()
            return True
        return False

async def skip_news(news_id: int) -> bool:
    from datetime import datetime
    async with async_session() as session:
        news = await session.get(News, news_id)
        if news:
            news.published = True
            news.sent_to_channel = False
            news.published_at = datetime.utcnow()
            await session.commit()
            return True
        return False

async def get_unpublished_approved() -> List[News]:
    async with async_session() as session:
        result = await session.execute(
            select(News)
            .where(News.approved == True, News.published == False)
            .order_by(News.created_at.asc())
            .limit(5)
        )
        return list(result.scalars().all())