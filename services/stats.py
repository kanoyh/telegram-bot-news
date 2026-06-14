from datetime import datetime, timedelta
from typing import Dict

from .database import async_session, News, Stats
from sqlalchemy import select, func

async def get_channel_stats() -> Dict:
    async with async_session() as session:
        week_ago = datetime.utcnow() - timedelta(days=7)
        
        views_result = await session.execute(
            select(func.sum(Stats.views))
            .where(Stats.date >= week_ago)
        )
        views_week = views_result.scalar() or 0
        
        clicks_result = await session.execute(
            select(func.sum(Stats.clicks))
            .where(Stats.date >= week_ago)
        )
        clicks_week = clicks_result.scalar() or 0
        
        engagement = round((clicks_week / views_week * 100) if views_week > 0 else 0, 1)
        
        return {
            "subscribers": "N/A",
            "views_week": views_week,
            "engagement": engagement,
        }

async def get_news_stats() -> Dict:
    async with async_session() as session:
        total = await session.scalar(select(func.count(News.id)))

        sent = await session.scalar(
            select(func.count(News.id)).where(News.sent_to_channel == True)
        )

        pending = await session.scalar(
            select(func.count(News.id)).where(News.approved == False, News.published == False)
        )

        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        today = await session.scalar(
            select(func.count(News.id)).where(News.sent_to_channel == True, News.published_at >= today_start)
        )

        return {
            "total": total or 0,
            "sent": sent or 0,
            "pending": pending or 0,
            "today": today or 0,
        }