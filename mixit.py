import logging
import gspread
from google.oauth2.service_account import Credentials
from aiogram import Bot, Dispatcher, F, types
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    BotCommand,
)
from aiogram.filters import Command, StateFilter
import asyncio

# === НАСТРОЙКИ ===
BOT_TOKEN = "8498821601:AAEquajVtYUrwLcO2Y01xZlE2d86O9m0ydI"
SPREADSHEET_NAME = "MIXIT Опрос"
CREDS_FILE = "creds.json"

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Google Sheets
creds = Credentials.from_service_account_file(
    CREDS_FILE,
    scopes=["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"],
)
client = gspread.authorize(creds)
sheet = client.open(SPREADSHEET_NAME).sheet1

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# === СОСТОЯНИЯ ===
class Survey(StatesGroup):
    consent = State()
    name = State()
    age = State()
    city = State()
    q1 = State()
    q2 = State()
    q3 = State()
    q4 = State()
    q5 = State()
    q6 = State()
    q7 = State()
    q8 = State()
    q9 = State()
    q10 = State()


# === ХЕЛПЕРЫ ===
def get_inline_keyboard(options, selected):
    keyboard = []
    for i, option in enumerate(options):
        text = f"✅ {option}" if i in selected else option
        keyboard.append([InlineKeyboardButton(text=text, callback_data=f"opt:{i}")])
    keyboard.append([InlineKeyboardButton(text="✅ Ответить", callback_data="done")])
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


async def remove_reply_keyboard(chat_id: int):
    try:
        tmp = await bot.send_message(chat_id, ".", reply_markup=ReplyKeyboardRemove())
        await bot.delete_message(chat_id, tmp.message_id)
    except Exception:
        pass


# === СТАРТ ===
@dp.message(Command("start"))
async def start(message: types.Message, state: FSMContext):
    kb = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="Да"), KeyboardButton(text="Нет")]], resize_keyboard=True
    )
    await message.answer(
        "🤖 Привет! Я бот MIXIT.\nМы проводим опрос, чтобы лучше понять ваши предпочтения "
        "в косметической продукции. Это займет всего 3 минуты! Готовы начать?",
        reply_markup=kb,
    )
    await state.set_state(Survey.consent)


@dp.message(Command("stop"))
async def stop(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("⛔ Опрос остановлен. /start чтобы начать заново", reply_markup=ReplyKeyboardRemove())


# === ВОПРОСЫ ===
@dp.message(StateFilter(Survey.consent))
async def process_consent(message: types.Message, state: FSMContext):
    if message.text.lower() == "да":
        await state.update_data(consent="Да")
        await message.answer("Как тебя зовут?", reply_markup=ReplyKeyboardRemove())
        await state.set_state(Survey.name)
    else:
        await message.answer("Спасибо! Вы можете вернуться позже.", reply_markup=ReplyKeyboardRemove())
        await state.clear()


@dp.message(StateFilter(Survey.name))
async def process_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer(f"{message.text}, сколько тебе лет?")
    await state.set_state(Survey.age)


@dp.message(StateFilter(Survey.age))
async def process_age(message: types.Message, state: FSMContext):
    await state.update_data(age=message.text)
    await message.answer("Отлично! В каком городе ты живешь?")
    await state.set_state(Survey.city)


@dp.message(StateFilter(Survey.city))
async def process_city(message: types.Message, state: FSMContext):
    await state.update_data(city=message.text)
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Каждый день")],
            [KeyboardButton(text="Несколько раз в неделю")],
            [KeyboardButton(text="Раз в месяц")],
            [KeyboardButton(text="Никогда")],
        ],
        resize_keyboard=True,
    )
    await message.answer("Как часто вы используете косметическую продукцию MIXIT?", reply_markup=kb)
    await state.set_state(Survey.q1)


@dp.message(StateFilter(Survey.q1))
async def process_q1(message: types.Message, state: FSMContext):
    await state.update_data(q1=message.text)
    options = ["Уход за лицом", "Уход за телом", "Уход за волосами", "Декоративная косметика"]
    await state.update_data(q2=[])
    await remove_reply_keyboard(message.chat.id)
    await message.answer(
        "Какой тип продукции MIXIT вы используете чаще всего? (выберите все подходящие варианты)",
        reply_markup=get_inline_keyboard(options, []),
    )
    await state.set_state(Survey.q2)


# === ОБРАБОТКА ВЫБОРА ===
@dp.callback_query(F.data.startswith("opt:"))
async def opt_handler(call: types.CallbackQuery, state: FSMContext):
    current = await state.get_state()
    if not current:
        await call.answer()
        return
    data = await state.get_data()
    chat_id = call.message.chat.id
    msg_id = call.message.message_id

    # варианты по вопросам
    if current.endswith("q2"):
        options = ["Уход за лицом", "Уход за телом", "Уход за волосами", "Декоративная косметика"]
        key = "q2"
    elif current.endswith("q3"):
        options = [
            "Пилинги / Скрабы", "Увлажняющие кремы / гели", "Сыворотки / ампулы",
            "Маски (тканевые/кремовые)", "Очищение (пенки, гели)",
            "Солнцезащита (SPF)", "Уход для тела", "Не покупаю",
        ]
        key = "q3"
    elif current.endswith("q4"):
        options = ["Улучшение состояния кожи", "Увлажнение", "Снижение раздражительности", "Никаких изменений"]
        key = "q4"
    elif current.endswith("q5"):
        options = [
            "Тональные средства (тон/ВВ/СС)", "Консилер / корректор", "Пудра / фиксатор макияжа",
            "Румяна / бронзер / хайлайтер", "Тени для век / палетки", "Тушь для ресниц",
            "Подводка / карандаш для глаз", "Средства для бровей",
            "Помады / тинты / блески для губ", "Праймер / база под макияж",
            "Снятие макияжа / очищение", "Кисти и спонжи",
        ]
        key = "q5"
    elif current.endswith("q6"):
        options = [
            "Лучший эффект и покрытие", "Идеально подходящий цвет или оттенок",
            "Долговечность и стойкость", "Привлекательная текстура и финиш",
            "Оптимальное соотношение цены и качества", "Натуральный состав и безопасность",
            "Рекомендация блогеров или отзывы",
        ]
        key = "q6"
    else:
        await call.answer()
        return

    selected = data.get(key, [])
    idx = int(call.data.split(":")[1])

    if idx in selected:
        selected.remove(idx)
    else:
        if key == "q4" and len(selected) >= 2:
            await call.answer("Можно выбрать максимум 2 варианта!", show_alert=True)
            return
        selected.append(idx)

    await state.update_data(**{key: selected})

    await bot.edit_message_reply_markup(chat_id=chat_id, message_id=msg_id, reply_markup=get_inline_keyboard(options, selected))

    await call.answer()


# === "ОТВЕТИТЬ" ===
@dp.callback_query(F.data == "done")
async def done_handler(call: types.CallbackQuery, state: FSMContext):
    current = await state.get_state()
    data = await state.get_data()
    chat_id = call.message.chat.id
    await call.answer()

    async def send_next(qkey, text, opts):
        await state.update_data(**{qkey: []})
        await bot.send_message(chat_id, text, reply_markup=get_inline_keyboard(opts, []))
        await state.set_state(getattr(Survey, qkey))

    next_map = {
        "Survey:q2": ("q3", "Какие продукты MIXIT являются для вас фаворитами?", [
            "Пилинги / Скрабы", "Увлажняющие кремы / гели", "Сыворотки / ампулы",
            "Маски (тканевые/кремовые)", "Очищение (пенки, гели)", "Солнцезащита (SPF)", "Уход для тела", "Не покупаю",
        ]),
        "Survey:q3": ("q4", "Какой эффект вы заметили после использования продукта? (до 2 вариантов)", [
            "Улучшение состояния кожи", "Увлажнение", "Снижение раздражительности", "Никаких изменений",
        ]),
        "Survey:q4": ("q5", "Какие категории декоративной косметики MIXIT вы покупаете чаще всего?", [
            "Тональные средства (тон/ВВ/СС)", "Консилер / корректор", "Пудра / фиксатор макияжа",
            "Румяна / бронзер / хайлайтер", "Тени для век / палетки", "Тушь для ресниц",
            "Подводка / карандаш для глаз", "Средства для бровей",
            "Помады / тинты / блески для губ", "Праймер / база под макияж",
            "Снятие макияжа / очищение", "Кисти и спонжи",
        ]),
        "Survey:q5": ("q6", "Почему Вы предпочитаете продукцию MIXIT? Что именно она вам дает?", [
            "Лучший эффект и покрытие", "Идеально подходящий цвет или оттенок",
            "Долговечность и стойкость", "Привлекательная текстура и финиш",
            "Оптимальное соотношение цены и качества", "Натуральный состав и безопасность",
            "Рекомендация блогеров или отзывы",
        ]),
    }

    if current in next_map:
        qkey, text, opts = next_map[current]
        await send_next(qkey, text, opts)
        return

    if current.endswith("q6"):
        kb = ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="Качество")],
                [KeyboardButton(text="Цена")],
                [KeyboardButton(text="Упаковка")],
                [KeyboardButton(text="Эффективность")],
            ],
            resize_keyboard=True,
        )
        await bot.send_message(chat_id, "Какую характеристику продукции MIXIT вы цените больше всего?", reply_markup=kb)
        await state.set_state(Survey.q7)
        return


# === ОСТАЛЬНЫЕ ВОПРОСЫ ===
@dp.message(StateFilter(Survey.q7))
async def process_q7(message: types.Message, state: FSMContext):
    await state.update_data(q7=message.text)
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Очень удобно и красиво")],
            [KeyboardButton(text="Мне не нравится дизайн")],
            [KeyboardButton(text="Мне не подходят удобства упаковки")],
            [KeyboardButton(text="Мне все равно, главное, чтоб продукт был качественным")],
        ],
        resize_keyboard=True,
    )
    await message.answer("Как Вы оцениваете дизайн и удобство упаковки косметики MIXIT?", reply_markup=kb)
    await state.set_state(Survey.q8)


@dp.message(StateFilter(Survey.q8))
async def process_q8(message: types.Message, state: FSMContext):
    await state.update_data(q8=message.text)
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Сама продукция, мне она не подходит")],
            [KeyboardButton(text="Цена и качество не соответствуют ожиданиям")],
            [KeyboardButton(text="Упаковка/ дизайн")],
            [KeyboardButton(text="Меня все устраивает")],
        ],
        resize_keyboard=True,
    )
    await message.answer("Что вам не нравится в косметике MIXIT?", reply_markup=kb)
    await state.set_state(Survey.q9)


@dp.message(StateFilter(Survey.q9))
async def process_q9(message: types.Message, state: FSMContext):
    await state.update_data(q9=message.text)
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Социальные сети")],
            [KeyboardButton(text="Реклама")],
            [KeyboardButton(text="Рекомендации друзей")],
            [KeyboardButton(text="Другие источники")],
        ],
        resize_keyboard=True,
    )
    await message.answer("Как вы узнали о продукции MIXIT?", reply_markup=kb)
    await state.set_state(Survey.q10)


@dp.message(StateFilter(Survey.q10))
async def process_q10(message: types.Message, state: FSMContext):
    await state.update_data(q10=message.text)
    data = await state.get_data()

    # Преобразуем индексы обратно в тексты
    def decode(opts, indices):
        return ", ".join(opts[i] for i in indices) if isinstance(indices, list) else ""

    row = [
        data.get("consent", ""),
        data.get("name", ""),
        data.get("age", ""),
        data.get("city", ""),
        data.get("q1", ""),
        decode(["Уход за лицом", "Уход за телом", "Уход за волосами", "Декоративная косметика"], data.get("q2", [])),
        decode([
            "Пилинги / Скрабы", "Увлажняющие кремы / гели", "Сыворотки / ампулы",
            "Маски (тканевые/кремовые)", "Очищение (пенки, гели)",
            "Солнцезащита (SPF)", "Уход для тела", "Не покупаю",
        ], data.get("q3", [])),
        decode(["Улучшение состояния кожи", "Увлажнение", "Снижение раздражительности", "Никаких изменений"], data.get("q4", [])),
        decode([
            "Тональные средства (тон/ВВ/СС)", "Консилер / корректор", "Пудра / фиксатор макияжа",
            "Румяна / бронзер / хайлайтер", "Тени для век / палетки", "Тушь для ресниц",
            "Подводка / карандаш для глаз", "Средства для бровей",
            "Помады / тинты / блески для губ", "Праймер / база под макияж",
            "Снятие макияжа / очищение", "Кисти и спонжи",
        ], data.get("q5", [])),
        decode([
            "Лучший эффект и покрытие", "Идеально подходящий цвет или оттенок",
            "Долговечность и стойкость", "Привлекательная текстура и финиш",
            "Оптимальное соотношение цены и качества", "Натуральный состав и безопасность",
            "Рекомендация блогеров или отзывы",
        ], data.get("q6", [])),
        data.get("q7", ""),
        data.get("q8", ""),
        data.get("q9", ""),
        data.get("q10", ""),
    ]

    try:
        sheet.append_row(row)
    except Exception as e:
        logger.exception("Ошибка при записи в Google Sheets: %s", e)

    await message.answer("🎉 Спасибо за участие в опросе! Ваши ответы сохранены.", reply_markup=ReplyKeyboardRemove())
    await state.clear()


# === КОМАНДЫ ===
async def set_commands():
    await bot.set_my_commands([
        BotCommand(command="start", description="Начать опрос"),
        BotCommand(command="stop", description="Остановить опрос"),
    ])


if __name__ == "__main__":
    async def main():
        await set_commands()
        await dp.start_polling(bot)

    asyncio.run(main())
