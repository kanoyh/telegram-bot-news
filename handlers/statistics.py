from aiogram import types
from aiogram.filters import Command

from . import router
from services.stats import get_channel_stats, get_news_stats

@router.message(Command("stats"))
async def cmd_stats(message: types.Message):
    channel_stats = await get_channel_stats()
    news_stats = await get_news_stats()
    
    text = "📊 Статистика канала\n\n"
    text += f"👥 Подписчики: {channel_stats['subscribers']}\n"
    text += f"👁 Просмотры за неделю: {channel_stats['views_week']}\n"
    text += f"💬 Вовлечённость: {channel_stats['engagement']}%\n\n"
    text += f"📰 Всего новостей: {news_stats['total']}\n"
    text += f"✅ Опубликовано: {news_stats['published']}\n"
    text += f"⏳ На модерации: {news_stats['pending']}\n"
    text += f"📅 За сегодня: {news_stats['today']}\n"
    
    await message.answer(text)