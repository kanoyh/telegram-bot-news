from aiogram import types
from aiogram.filters import Command

from . import router
from config import ADMIN_IDS

@router.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer(
        "📰 News Bot для городского канала\n\n"
        "Доступные команды:\n"
        "/search - поиск новостей\n"
        "/stats - статистика\n"
        "/help - помощь"
    )

@router.message(Command("help"))
async def cmd_help(message: types.Message):
    await message.answer(
        "📋 Команды бота:\n\n"
        "/start - 시작\n"
        "/search <текст> - поиск новостей\n"
        "/stats - статистика канала\n"
        "/sources - список источников\n"
        "/add_source <url> - добавить RSS источник\n"
        "/remove_source <id> - удалить источник"
    )

@router.message(Command("sources"))
async def cmd_sources(message: types.Message):
    from services.rss import get_sources
    sources = await get_sources()
    
    if not sources:
        await message.answer("Нет добавленных источников")
        return
    
    text = "📡 Источники новостей:\n\n"
    for s in sources:
        text += f"{s.id}. {s.name} - {s.url}\n"
    
    await message.answer(text)