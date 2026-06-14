import aiohttp
from io import BytesIO
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram import Bot

from config import CHANNEL_ID, NEWS_CHECK_INTERVAL, MAX_NEWS_PER_CHECK
from services.rss import check_all_sources
from services.news import get_unpublished_approved
from services.importance import get_importance_label, should_publish

scheduler = AsyncIOScheduler()

def format_news_text(news) -> str:
    importance_label = get_importance_label(news.importance)
    text = f"{importance_label}\n\n"
    text += f"<b>{news.title}</b>\n\n"
    if news.summary:
        text += f"{news.summary}\n\n"
    text += f"🔗 <a href=\"{news.url}\">Читать полностью</a>"
    return text

async def download_image(url: str) -> BytesIO | None:
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status == 200:
                    content_type = resp.headers.get("Content-Type", "")
                    if "image" in content_type:
                        data = await resp.read()
                        buf = BytesIO(data)
                        buf.name = "image.jpg"
                        return buf
    except Exception as e:
        print(f"Error downloading image {url}: {e}")
    return None

async def check_and_publish_news(bot: Bot):
    try:
        new_news = await check_all_sources()
        print(f"Found {len(new_news)} new news items")

        approved_news = await get_unpublished_approved()
        published_count = 0

        for news in approved_news:
            if published_count >= MAX_NEWS_PER_CHECK:
                break

            if not should_publish(news.importance):
                print(f"Skipping low importance: {news.title} (score: {news.importance})")
                from .database import async_session
                from sqlalchemy import update
                async with async_session() as session:
                    await session.execute(
                        update(type(news))
                        .where(type(news).id == news.id)
                        .values(
                            published=True,
                            sent_to_channel=False,
                            published_at=datetime.utcnow()
                        )
                    )
                    await session.commit()
                continue

            text = format_news_text(news)

            try:
                if news.image_url:
                    image = await download_image(news.image_url)
                    if image:
                        await bot.send_photo(
                            chat_id=CHANNEL_ID,
                            photo=image,
                            caption=text,
                            parse_mode="HTML",
                            disable_web_page_preview=True,
                        )
                    else:
                        await bot.send_message(
                            chat_id=CHANNEL_ID,
                            text=text,
                            parse_mode="HTML",
                            disable_web_page_preview=True,
                        )
                else:
                    await bot.send_message(
                        chat_id=CHANNEL_ID,
                        text=text,
                        parse_mode="HTML",
                        disable_web_page_preview=True,
                    )

                from .database import async_session
                from sqlalchemy import update

                async with async_session() as session:
                    await session.execute(
                        update(type(news))
                        .where(type(news).id == news.id)
                        .values(
                            published=True,
                            sent_to_channel=True,
                            published_at=datetime.utcnow()
                        )
                    )
                    await session.commit()

                published_count += 1
                print(f"Published: {news.title} (importance: {news.importance})")
            except Exception as e:
                print(f"Error publishing: {e}")
    except Exception as e:
        print(f"Scheduler error: {e}")

async def send_daily_summary(bot: Bot):
    try:
        from .database import async_session, News
        from sqlalchemy import select

        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

        async with async_session() as session:
            result = await session.execute(
                select(News)
                .where(News.sent_to_channel == True, News.published_at >= today_start)
                .order_by(News.importance.desc())
            )
            today_news = list(result.scalars().all())

        if not today_news:
            return

        summary = "📊 <b>ИТОГИ ДНЯ</b>\n"
        summary += f"📅 {datetime.now().strftime('%d.%m.%Y')}\n"
        summary += f"📰 Новостей сегодня: {len(today_news)}\n\n"

        important = [n for n in today_news if n.importance >= 70]
        if important:
            summary += "🔴 <b>Главное:</b>\n"
            for n in important[:5]:
                summary += f"• {n.title}\n"
            summary += "\n"

        summary += "📰 <b>Все новости дня:</b>\n"
        for i, n in enumerate(today_news[:15], 1):
            label = get_importance_label(n.importance)
            summary += f"{i}. {label} {n.title}\n"

        if len(today_news) > 15:
            summary += f"\n... и ещё {len(today_news) - 15} новостей"

        summary += f"\n\n🤖 Собрано из {len(set(n.source_id for n in today_news))} источников"

        await bot.send_message(
            chat_id=CHANNEL_ID,
            text=summary,
            parse_mode="HTML",
        )
        print(f"Daily summary sent: {len(today_news)} news")
    except Exception as e:
        print(f"Error sending daily summary: {e}")

def start_scheduler(bot: Bot):
    scheduler.add_job(
        check_and_publish_news,
        "interval",
        seconds=NEWS_CHECK_INTERVAL,
        args=[bot]
    )

    scheduler.add_job(
        send_daily_summary,
        "cron",
        hour=21,
        minute=0,
        args=[bot]
    )

    scheduler.start()
    print(f"Scheduler started:")
    print(f"  - News check: every {NEWS_CHECK_INTERVAL}s")
    print(f"  - Daily summary: at 21:00")
