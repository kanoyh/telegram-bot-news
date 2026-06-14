from aiogram import types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from . import router
from services.news import search_news

class SearchState(StatesGroup):
    waiting_query = State()

@router.message(Command("search"))
async def cmd_search(message: types.Message, state: FSMContext):
    await message.answer("🔍 Введите поисковый запрос:")
    await state.set_state(SearchState.waiting_query)

@router.message(SearchState.waiting_query)
async def process_search(message: types.Message, state: FSMContext):
    query = message.text
    results = await search_news(query, limit=5)
    
    if not results:
        await message.answer("Ничего не найдено по запросу: " + query)
        await state.clear()
        return
    
    text = f"🔍 Результаты поиска по запросу: {query}\n\n"
    for i, news in enumerate(results, 1):
        text += f"{i}. {news.title}\n"
        text += f"   📅 {news.date.strftime('%d.%m.%Y %H:%M')}\n"
        text += f"   🔗 {news.url}\n\n"
    
    await message.answer(text)
    await state.clear()