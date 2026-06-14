import asyncio
import logging
from aiogram import Bot, Dispatcher, Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from config import BOT_TOKEN, ADMIN_IDS
from services.database import init_db
from services.scheduler import start_scheduler

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = Router()

class AddSourceState(StatesGroup):
    waiting_name = State()
    waiting_url = State()

class SearchState(StatesGroup):
    waiting_query = State()

@router.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        "📰 News Bot для городского канала\n\n"
        "Доступные команды:\n"
        "/add_source - добавить RSS источник\n"
        "/remove_source <id> - удалить источник\n"
        "/sources - список источников\n"
        "/check - проверить новости сейчас\n"
        "/search <текст> - поиск новостей\n"
        "/pending - новости на модерации\n"
        "/summary - итоги дня\n"
        "/stats - статистика\n"
        "/help - помощь"
    )

@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "📋 Команды бота:\n\n"
        "/add_source - добавить RSS источник\n"
        "/remove_source <id> - удалить источник\n"
        "/sources - список источников\n"
        "/check - проверить новости сейчас\n"
        "/search <текст> - поиск новостей\n"
        "/pending - новости на модерации\n"
        "/approve <id> - одобрить новость\n"
        "/reject <id> - отклонить новость\n"
        "/skip <id> - пропустить новость\n"
        "/summary - итоги дня в канал\n"
        "/stats - статистика"
    )

@router.message(Command("add_source"))
async def cmd_add_source(message: Message, state: FSMContext):
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("⛔ У вас нет прав доступа")
        return
    await message.answer("📝 Введите название источника:")
    await state.set_state(AddSourceState.waiting_name)

@router.message(AddSourceState.waiting_name)
async def process_source_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("🔗 Введите URL RSS ленты:")
    await state.set_state(AddSourceState.waiting_url)

@router.message(AddSourceState.waiting_url)
async def process_source_url(message: Message, state: FSMContext):
    data = await state.get_data()
    from services.rss import add_source
    source = await add_source(data["name"], message.text)
    await message.answer(f"✅ Источник добавлен: {source.name}\nID: {source.id}")
    await state.clear()

@router.message(Command("remove_source"))
async def cmd_remove_source(message: Message):
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("⛔ У вас нет прав доступа")
        return
    try:
        source_id = int(message.text.split()[1])
        from services.rss import remove_source
        result = await remove_source(source_id)
        if result:
            await message.answer(f"🗑 Источник {source_id} удалён")
        else:
            await message.answer("❌ Источник не найден")
    except (IndexError, ValueError):
        await message.answer("Используйте: /remove_source <id>")

@router.message(Command("sources"))
async def cmd_sources(message: Message):
    from services.rss import get_sources
    sources = await get_sources()

    if not sources:
        await message.answer("Нет добавленных источников")
        return

    text = "📡 Источники новостей:\n\n"
    for s in sources:
        text += f"{s.id}. {s.name}\n   {s.url}\n\n"

    await message.answer(text)

@router.message(Command("check"))
async def cmd_check(message: Message):
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("⛔ У вас нет прав доступа")
        return
    await message.answer("🔄 Проверяю новости...")
    from services.rss import check_all_sources
    new_news = await check_all_sources()
    await message.answer(f"✅ Найдено новых новостей: {len(new_news)}")

@router.message(Command("search"))
async def cmd_search(message: Message, state: FSMContext):
    args = message.text.split(maxsplit=1)
    if len(args) > 1:
        query = args[1]
        from services.news import search_news
        results = await search_news(query, limit=5)
        if not results:
            await message.answer("Ничего не найдено")
            return
        text = f"🔍 Результаты по запросу: {query}\n\n"
        for i, news in enumerate(results, 1):
            text += f"{i}. {news.title}\n   {news.url}\n\n"
        await message.answer(text)
    else:
        await message.answer("🔍 Введите поисковый запрос после /search")

@router.message(Command("stats"))
async def cmd_stats(message: Message):
    from services.stats import get_channel_stats, get_news_stats
    channel_stats = await get_channel_stats()
    news_stats = await get_news_stats()

    text = "📊 Статистика\n\n"
    text += f"👁 Просмотры за неделю: {channel_stats['views_week']}\n"
    text += f"💬 Вовлечённость: {channel_stats['engagement']}%\n\n"
    text += f"📰 Всего новостей: {news_stats['total']}\n"
    text += f"✅ В канале: {news_stats['sent']}\n"
    text += f"⏳ На модерации: {news_stats['pending']}\n"
    text += f"📅 Сегодня в канале: {news_stats['today']}\n"

    await message.answer(text)

@router.message(Command("pending"))
async def cmd_pending(message: Message):
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("⛔ У вас нет прав доступа")
        return

    from services.news import get_pending_news
    from services.importance import get_importance_label
    pending = await get_pending_news(limit=10)

    if not pending:
        await message.answer("✅ Нет новостей на модерации")
        return

    text = "📝 Новости на модерации:\n\n"
    for news in pending:
        label = get_importance_label(news.importance)
        text += f"ID: {news.id} | {label} ({news.importance})\n"
        text += f"📰 {news.title}\n📝 {news.summary[:100]}...\n\n"

    text += "/approve <id> - одобрить\n/reject <id> - отклонить\n/skip <id> - пропустить"
    await message.answer(text)

@router.message(Command("approve"))
async def cmd_approve(message: Message):
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("⛔ У вас нет прав доступа")
        return
    try:
        news_id = int(message.text.split()[1])
        from services.news import approve_news
        result = await approve_news(news_id)
        if result:
            await message.answer(f"✅ Новость {news_id} одобрена")
        else:
            await message.answer("❌ Новость не найдена")
    except (IndexError, ValueError):
        await message.answer("Используйте: /approve <id>")

@router.message(Command("reject"))
async def cmd_reject(message: Message):
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("⛔ У вас нет прав доступа")
        return
    try:
        news_id = int(message.text.split()[1])
        from services.news import reject_news
        result = await reject_news(news_id)
        if result:
            await message.answer(f"🗑 Новость {news_id} отклонена")
        else:
            await message.answer("❌ Новость не найдена")
    except (IndexError, ValueError):
        await message.answer("Используйте: /reject <id>")

@router.message(Command("skip"))
async def cmd_skip(message: Message):
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("⛔ У вас нет прав доступа")
        return
    try:
        news_id = int(message.text.split()[1])
        from services.news import skip_news
        result = await skip_news(news_id)
        if result:
            await message.answer(f"⏭ Новость {news_id} пропущена")
        else:
            await message.answer("❌ Новость не найдена")
    except (IndexError, ValueError):
        await message.answer("Используйте: /skip <id>")

@router.message(Command("summary"))
async def cmd_summary(message: Message):
    from services.scheduler import send_daily_summary
    bot = message.bot
    await send_daily_summary(bot)
    await message.answer("📊 Итоги дня отправлены в канал")

async def main():
    bot = Bot(token=BOT_TOKEN)
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)

    dp.include_router(router)

    await init_db()
    start_scheduler(bot)

    logger.info("Bot starting...")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())