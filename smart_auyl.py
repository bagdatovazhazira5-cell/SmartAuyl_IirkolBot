import os
import asyncio
import aiohttp
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton,
)

# 1. БАПТАУЛАР
BOT_TOKEN = "9105678547:AAFTgSSc2XSysLR42lqObqFPo3AoHn_j_B8"
ADMIN_ID = 1560851289
LAT = 44.8488
LON = 65.4823


# 2. ӨТІНІШ КҮЙЛЕРІ (FSM)
class ReportState(StatesGroup):
    waiting_for_text = State()


# 3. МӘЗІР БАТЫРМАЛАРЫ
main_menu = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="1. Ауыл жаңалықтары"),
            KeyboardButton(text="2. Өтініш қалдыру"),
        ],
        [
            KeyboardButton(text="3. Жарық мәселесі"),
            KeyboardButton(text="4. Су мәселесі"),
        ],
        [
            KeyboardButton(text="5. Ауа райы"),
            KeyboardButton(text="6. SOS көмек"),
        ],
        [
            KeyboardButton(text="7. Пайдалы нөмірлер"),
        ],
    ],
    resize_keyboard=True,
)


# 4. /start
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "Сәлем! **Smart ауыл** ботына қош келдіңіз.\n"
        "Төмендегі мәзірден қажетті бөлімді таңдаңыз:",
        reply_markup=main_menu,
        parse_mode="Markdown",
    )


# 5. 1. АУЫЛ ЖАҢАЛЫҚТАРЫ
async def show_news(message: Message) -> None:
    news_list = [
        "• Сенбі күні сағат 10:00-де ауылдық сенбілік өтеді.",
        "• Мәдениет үйінде жастарға арналған турнирге тіркеу ашылды.",
        "• Медпунктте жоспарлы тексеру дүйсенбіде басталады.",
    ]
    await message.answer(
        "📰 **Ауыл жаңалықтары:**\n\n" + "\n".join(news_list),
        parse_mode="Markdown",
    )


# 6. 2, 3, 4-ПУНКТТЕР: ӨТІНІШ / ЖАРЫҚ / СУ
async def start_report(message: Message, state: FSMContext, category: str) -> None:
    await state.update_data(category=category)
    await state.set_state(ReportState.waiting_for_text)
    await message.answer(
        f"✍️ **{category}** бойынша мәтін, **фото** (сипаттамасымен) немесе дауыстық хабарлама жіберіңіз.\n"
        "Көше/үй нөмірін көрсетіңіз (бас тарту: /start).",
        parse_mode="Markdown",
    )


async def handle_appeal(message: Message, state: FSMContext) -> None:
    await start_report(message, state, "Өтініш")


async def handle_electricity(message: Message, state: FSMContext) -> None:
    await start_report(message, state, "Жарық мәселесі")


async def handle_water(message: Message, state: FSMContext) -> None:
    await start_report(message, state, "Су мәселесі")


# 7. МӘТІН / ФОТО / ДАУЫС ТҮРІНДЕГІ ӨТІНІШТІ ҚАБЫЛДАУ
async def receive_report(message: Message, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()
    category = data.get("category", "Өтініш")
    user = message.from_user

    if message.photo:
        photo_id = message.photo[-1].file_id
        caption_text = (message.caption or "").strip()
        report_text = caption_text or "(Фото тіркелді; сипаттама жазылмаған)"
        source_label = "🖼 Фото өтініш"
    elif message.voice:
        photo_id = None
        report_text = "(Дауыстық хабарлама тіркелді; аудионы тыңдаңыз)"
        source_label = "🎙 Дауыстық өтініш"
    elif message.text:
        photo_id = None
        report_text = message.text.strip()
        source_label = "✍️ Мәтіндік өтініш"
    else:
        await message.answer("Мәтін, фото немесе дауыстық хабарлама жіберіңіз.")
        return

    admin_text = (
        f"🚨 **Жаңа хабарлама: {category}**\n"
        f"📌 Түрі: {source_label}\n"
        f"👤 Тұрғын: {user.full_name} (@{user.username or 'жоқ'}, ID: `{user.id}`)\n"
        f"📝 Мәтін:\n{report_text}"
    )

    try:
        if photo_id:
            await bot.send_photo(
                chat_id=ADMIN_ID,
                photo=photo_id,
                caption=admin_text,
                parse_mode="Markdown",
            )
        else:
            if message.voice:
                await bot.send_voice(chat_id=ADMIN_ID, voice=message.voice.file_id)
            await bot.send_message(chat_id=ADMIN_ID, text=admin_text, parse_mode="Markdown")

        await message.answer(
            f"✅ Сәлеметсіз бе! Сіздің өтінішіңіз қабылданды! **{category}** жауапты маманға жіберілді.",
            reply_markup=main_menu,
            parse_mode="Markdown",
        )
    except Exception:
        await message.answer(
            "⚠️ Хабарламаны әкімге жіберу кезінде қате шықты.",
            reply_markup=main_menu,
        )

    await state.clear()


# 8. 5. АУА РАЙЫ
async def show_weather(message: Message) -> None:
    url = (
        f"https://api.open-meteo.com/v1/forecast"
        f"?latitude={LAT}&longitude={LON}&current=temperature_2m,wind_speed_10m"
    )
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=10) as resp:
                payload = await resp.json()
        current = payload.get("current", {})
        temp = current.get("temperature_2m", "—")
        wind = current.get("wind_speed_10m", "—")
        await message.answer(
            f"🌤 **Ауылдағы ауа райы:**\n"
            f"• Температура: **{temp}°C**\n"
            f"• Жел жылдамдығы: **{wind} км/сағ**",
            parse_mode="Markdown",
        )
    except Exception:
        await message.answer("⚠️ Ауа райы деректерін алу мүмкін болмады.")


# 9. 6. SOS КӨМЕК
async def show_sos(message: Message, bot: Bot) -> None:
    user = message.from_user
    await message.answer(
        "🆘 **ШҰҒЫЛ КӨМЕК (SOS):**\n"
        "• Бірыңғай қызмет: **112**\n"
        "• Жедел жәрдем: **103**\n"
        "• Полиция: **102**\n"
        "• Өрт сөндіру: **101**\n\n"
        "Әкімдікке шұғыл белгі жіберілді.",
        parse_mode="Markdown",
    )
    try:
        await bot.send_message(
            chat_id=ADMIN_ID,
            text=(
                "🆘 **SOS СИГНАЛЫ!**\n"
                f"Тұрғын: {user.full_name} (@{user.username or 'жоқ'}, ID: `{user.id}`)"
            ),
            parse_mode="Markdown",
        )
    except Exception:
        pass


# 10. 7. ПАЙДАЛЫ НӨМІРЛЕР
async def show_useful_numbers(message: Message) -> None:
    text = (
        "📞 **Пайдалы нөмірлер:**\n"
        "• Ауыл әкімдігі: +7 (724) 00-00-01\n"
        "• Учаскелік инспектор: +7 (701) 000-00-02\n"
        "• Электр желілері: +7 (724) 00-00-03\n"
        "• Су арнасы: +7 (724) 00-00-04\n"
        "• Амбулатория: +7 (724) 00-00-05"
    )
    await message.answer(text, parse_mode="Markdown")


# 11. ІСКЕ ҚОСУ
async def main() -> None:
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()

    dp.message.register(cmd_start, CommandStart())
    dp.message.register(show_news, F.text == "1. Ауыл жаңалықтары")
    dp.message.register(handle_appeal, F.text == "2. Өтініш қалдыру")
    dp.message.register(handle_electricity, F.text == "3. Жарық мәселесі")
    dp.message.register(handle_water, F.text == "4. Су мәселесі")
    dp.message.register(show_weather, F.text == "5. Ауа райы")
    dp.message.register(show_sos, F.text == "6. SOS көмек")
    dp.message.register(show_useful_numbers, F.text == "7. Пайдалы нөмірлер")
    dp.message.register(
        receive_report,
        ReportState.waiting_for_text,
        F.text | F.voice | F.photo,
    )

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
