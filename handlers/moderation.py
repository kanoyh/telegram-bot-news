from aiogram import types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from . import router
from config import ADMIN_IDS
from services.news import approve_news, reject_news

class ModerationState(StatesGroup):
    viewing_pending = State()

@router.message(Command("pending"))
async def cmd_pending(message: types.Message):
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("⛔ У вас нет прав доступа")
        return
    
    from services.news import get_pending_news
    pending = await get_pending_news(limit=10)
    
    if not pending:
        await message.answer("✅ Нет новостей на модерации")
        return
    
    text = "📝 Новости на модерации:\n\n"
    for news in pending:
        text += f"ID: {news.id}\n"
        text += f"📰 {news.title}\n"
        text += f"📝 {news.summary[:100]}...\n\n"
    
    text += "\nИспользуйте:\n"
    text += "/approve <id> - одобрить\n"
    text += "/reject <id> - отклонить"
    
    await message.answer(text)

@router.message(Command("approve"))
async def cmd_approve(message: types.Message):
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("⛔ У вас нет прав доступа")
        return
    
    try:
        news_id = int(message.text.split()[1])
        result = await approve_news(news_id)
        
        if result:
            await message.answer(f"✅ Новость {news_id} одобрена и опубликована")
        else:
            await message.answer("❌ Новость не найдена")
    except (IndexError, ValueError):
        await message.answer("Используйте: /approve <id>")

@router.message(Command("reject"))
async def cmd_reject(message: types.Message):
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("⛔ У вас нет прав доступа")
        return
    
    try:
        news_id = int(message.text.split()[1])
        result = await reject_news(news_id)
        
        if result:
            await message.answer(f"🗑 Новость {news_id} отклонена")
        else:
            await message.answer("❌ Новость не найдена")
    except (IndexError, ValueError):
        await message.answer("Используйте: /reject <id>")