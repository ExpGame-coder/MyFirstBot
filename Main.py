
# IMPORT — подключает модуль asyncio.
# Нужен для асинхронной работы программы и выполнения нескольких
# операций ввода-вывода без блокировки основного потока.
import asyncio

# IMPORT — подключает модуль os.
# Используется для получения переменных окружения,
# например токена бота, адреса сервера и номера порта.
import os

# IMPORT — импортирует веб-сервер web из библиотеки aiohttp.
# Он необходим для приёма входящих запросов Telegram через Webhook.
from aiohttp import web

# IMPORT — подключает библиотеку aiohttp.
# Используется для отправки HTTP-запросов к сервису Open-Meteo.
import aiohttp

# IMPORT — импортирует класс Bot и Dispatcher из библиотеки aiogram.
# Bot отвечает за взаимодействие с Telegram API.
# Dispatcher распределяет входящие сообщения между обработчиками.
from aiogram import Bot, Dispatcher

# IMPORT — импортирует фильтр CommandStart.
# Он позволяет определить команду /start от пользователя.
from aiogram.filters import CommandStart

# IMPORT — импортирует типы Message, ReplyKeyboardMarkup и KeyboardButton.
# Message описывает входящее сообщение.
# ReplyKeyboardMarkup создаёт клавиатуру под полем ввода.
# KeyboardButton создаёт отдельную кнопку клавиатуры.
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton
)


# TRY — пытается импортировать токен бота из файла config.py.
try:
    from config import BOT_TOKEN

# EXCEPT — выполняется, если импортировать BOT_TOKEN не удалось.
# В таком случае программа пытается получить токен
# из переменных окружения операционной системы.
except ImportError:
    BOT_TOKEN = os.getenv("BOT_TOKEN")


# IMPORT — импортирует функцию escape из модуля html.
# Она заменяет специальные HTML-символы на безопасные последовательности.
# Псевдоним h используется для сокращения записи в дальнейшем.
from html import escape as h


# GLOBAL VARIABLE — создаёт объект Telegram-бота.
# В качестве параметра передаётся токен доступа к Telegram Bot API.
bot = Bot(token=BOT_TOKEN)

# GLOBAL VARIABLE — создаёт диспетчер сообщений.
# Через него регистрируются обработчики команд и обычных сообщений.
dp = Dispatcher()

# GLOBAL VARIABLE — получает адрес сервера из переменных окружения.
# На сервере здесь должен находиться адрес размещённого приложения.
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

# GLOBAL CONSTANT — задаёт путь, по которому сервер принимает Webhook.
WEBHOOK_PATH = "/webhook"

# GLOBAL CONSTANT — секретный токен для проверки входящих запросов.
# Telegram должен передавать его в заголовке запроса.
# ВАЖНО: для реального размещения лучше хранить секрет в переменных окружения,
# а не непосредственно в исходном коде.
SECRET_TOKEN = "super-secret-evgeny-2026"


# GLOBAL VARIABLE — словарь для хранения выбранных городов пользователей.
# Ключом является Telegram ID пользователя,
# значением — название выбранного города.
USER_CITY = {}

# GLOBAL VARIABLE — словарь для хранения текущего этапа диалога.
# Например: start — начало работы, cities — выбор города,
# period — выбор периода прогноза.
USER_STEP = {}


# KEYBOARD — создаёт основную клавиатуру бота.
# ReplyKeyboardMarkup отображает кнопки непосредственно под полем ввода.
start_kb: ReplyKeyboardMarkup = ReplyKeyboardMarkup(
    keyboard=[
        # KEYBOARD BUTTON — кнопка запуска работы с ботом.
        [KeyboardButton(text="🚀 Старт")],
    ],

    # PROPERTY — автоматически подстраивает размер клавиатуры.
    resize_keyboard=True,
)


# KEYBOARD — создаёт клавиатуру выбора города.
city_kb = ReplyKeyboardMarkup(
    keyboard=[
        # KEYBOARD ROW — первая строка с двумя городами.
        [KeyboardButton(text="Краснодар"), KeyboardButton(text="Москва")],

        # KEYBOARD ROW — вторая строка с одним городом.
        [KeyboardButton(text="Санкт-Петербург")],

        # KEYBOARD BUTTON — возвращает пользователя на предыдущий этап.
        [KeyboardButton(text="🔙 Назад")],
    ],

    # PROPERTY — автоматически подстраивает размер клавиатуры.
    resize_keyboard=True,
)


# KEYBOARD — создаёт клавиатуру выбора периода прогноза.
period_kb = ReplyKeyboardMarkup(
    keyboard=[
        # KEYBOARD ROW — кнопки выбора продолжительности прогноза.
        [
            KeyboardButton(text="📅 3 дня"),
            KeyboardButton(text="📅 7 дней"),
            KeyboardButton(text="📅 14 дней")
        ],

        # KEYBOARD BUTTON — кнопка возврата назад.
        [KeyboardButton(text="🔙 Назад")],
    ],
    resize_keyboard=True,
)


# GLOBAL CONSTANT — словарь соответствия погодных кодов Open-Meteo
# текстовым описаниям погодных условий и эмодзи.
# Например, код 0 означает ясную погоду, а код 95 — грозу.
WEATHER_CODES = {
    0: "ясно ☀️", 1: "в основном ясно 🌤️",
    2: "переменная облачность ⛅", 3: "пасмурно ☁️",
    45: "туман 🌫️", 48: "туман 🌫️",
    51: "морось 🌦️", 53: "морось 🌦️", 55: "морось 🌦️",
    61: "небольшой дождь 🌧️", 63: "дождь 🌧️", 65: "сильный дождь 🌧️",
    71: "небольшой снег 🌨️", 73: "снег 🌨️", 75: "сильный снег ❄️",
    80: "ливень 🌧️", 81: "ливень 🌧️", 82: "сильный ливень 🌧️",
    95: "гроза ⛈️", 96: "гроза с градом ⛈️", 99: "гроза с градом ⛈️",
}


# FUNCTION — асинхронная функция поиска города.
# Получает название города и запрашивает его географические координаты
# у сервиса Open-Meteo Geocoding API.
async def find_city(city):

    # LOCAL VARIABLE — адрес API для поиска городов.
    url = "https://geocoding-api.open-meteo.com/v1/search"

    # LOCAL VARIABLE — параметры запроса.
    # name — название города.
    # count — максимальное количество результатов.
    # language — язык ответа.
    # format — формат возвращаемых данных.
    params = {
        "name": city,
        "count": 1,
        "language": "ru",
        "format": "json"
    }

    # ASYNC CONTEXT — создаёт HTTP-сессию для отправки запроса.
    async with aiohttp.ClientSession() as session:

        # API REQUEST — отправляет GET-запрос к сервису геокодирования.
        async with session.get(url, params=params) as response:

            # LOCAL VARIABLE — получает ответ сервера в формате JSON.
            data = await response.json()

    # IF STATEMENT — проверяет, есть ли результаты поиска города.
    if not data.get("results"):

        # RETURN — возвращает None, если город не найден.
        return None

    # RETURN — возвращает первый найденный результат,
    # содержащий название города, широту и долготу.
    return data["results"][0]


# FUNCTION — асинхронная функция получения текущей погоды.
# Принимает широту и долготу выбранного города.

# FUNCTION — получает текущую погоду через Open-Meteo API.
async def get_weather(lat, lon):

    # LOCAL VARIABLE — адрес API прогноза погоды.
    url = "https://api.open-meteo.com/v1/forecast"

    # LOCAL VARIABLE — параметры запроса погоды.
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,apparent_temperature,weather_code,wind_speed_10m",
        "wind_speed_unit": "ms",
        "timezone": "auto",
    }

    # ASYNC CONTEXT — создаёт HTTP-сессию.
    async with aiohttp.ClientSession() as session:

        # API REQUEST — отправляет запрос к Open-Meteo.
        async with session.get(url, params=params) as response:

            # LOCAL VARIABLE — получает ответ API в формате JSON.
            data = await response.json()

            # IF STATEMENT — проверяет HTTP-статус и наличие ошибки API.
            if response.status != 200 or data.get("error"):

                # LOCAL VARIABLE — получает описание ошибки API.
                reason = data.get("reason", "Причина не указана")

                # ERROR — выводит понятную ошибку с причиной.
                raise RuntimeError(
                    f"Ошибка Open-Meteo API: {reason}"
                )

    # IF STATEMENT — проверяет наличие блока текущей погоды.
    if "current" not in data:

        # ERROR — сообщает, что API не вернул ожидаемые данные.
        raise RuntimeError(
            f"В ответе Open-Meteo отсутствует current: {data}"
        )

    # RETURN — возвращает данные текущей погоды.
    return data["current"]


# FUNCTION — асинхронная функция получения прогноза на несколько дней.
# lat — широта города.
# lon — долгота города.
# days — количество дней прогноза.
async def get_daily(lat, lon, days):

    # LOCAL VARIABLE — адрес API прогноза погоды.
    url = "https://api.open-meteo.com/v1/forecast"

    # LOCAL VARIABLE — параметры запроса ежедневного прогноза.
    params = {
        "latitude": lat,
        "longitude": lon,

        # REQUEST PARAMETERS — максимальная температура,
        # минимальная температура и погодный код на каждый день.
        "daily": "temperature_2m_max,temperature_2m_min,weather_code",

        # PROPERTY — задаёт количество дней прогноза.
        "forecast_days": days,

        # PROPERTY — автоматически определяет часовой пояс города.
        "timezone": "auto",
    }

    # ASYNC CONTEXT — открывает HTTP-сессию.
    async with aiohttp.ClientSession() as session:

        # API REQUEST — отправляет запрос ежедневного прогноза.
        async with session.get(url, params=params) as response:

            # LOCAL VARIABLE — получает ответ API в формате JSON.
            data = await response.json()

    # RETURN — возвращает блок с ежедневными данными.
    return data["daily"]


# FUNCTION — формирует и отправляет пользователю прогноз погоды.
# message — объект входящего сообщения Telegram.
# days — количество дней, на которое требуется прогноз.
async def send_forecast(message: Message, days: int):

    # LOCAL VARIABLE — получает ранее выбранный пользователем город.
    # message.from_user.id используется как уникальный идентификатор пользователя.
    city = USER_CITY.get(message.from_user.id)

    # IF STATEMENT — проверяет, выбрал ли пользователь город.
    if city is None:

        # METHOD CALL — отправляет просьбу сначала выбрать город.
        await message.answer(
            "Сначала выбери город! 👇",
            reply_markup=city_kb
        )

        # RETURN — прекращает выполнение функции,
        # поскольку для прогноза ещё нет выбранного города.
        return

    # METHOD CALL — получает координаты выбранного города.
    place = await find_city(city)

    # METHOD CALL — получает прогноз погоды на заданное количество дней.
    daily = await get_daily(
        place["latitude"],
        place["longitude"],
        days
    )

    # LOCAL VARIABLE — создаёт список строк будущего сообщения.
    # Первые элементы содержат заголовок и декоративный разделитель.
    lines = [
        f"📅 <b>{h(city)} · ближайшие {days} дн.</b>",
        "━━━━━━━━━━━━━━━━━━",
    ]

    # LOOP — перебирает все дни, полученные от сервиса прогноза.
    for i in range(len(daily["time"])):

        # LOCAL VARIABLE — получает дату конкретного дня.
        day = daily["time"][i]

        # LOCAL VARIABLE — преобразует дату из формата ГГГГ-ММ-ДД
        # в более короткий формат ДД.ММ.
        nice_day = f"{day[8:10]}.{day[5:7]}"

        # LOCAL VARIABLE — получает максимальную температуру за день.
        # round() округляет значение до целого числа.
        t_max = round(daily["temperature_2m_max"][i])

        # LOCAL VARIABLE — получает минимальную температуру за день.
        t_min = round(daily["temperature_2m_min"][i])

        # LOCAL VARIABLE — преобразует погодный код в текстовое описание.
        # Если код отсутствует в словаре, используется значение "🤷".
        desc = WEATHER_CODES.get(
            daily["weather_code"][i],
            "🤷"
        )

        # METHOD CALL — добавляет информацию о дне в список строк.
        # +d позволяет отображать знак плюса у положительной температуры.
        lines.append(
            f"{nice_day}  {desc}  <b>{t_max:+d}°</b> / {t_min:+d}°"
        )

    # METHOD CALL — объединяет строки через перенос строки
    # и отправляет готовый прогноз пользователю.
    # parse_mode="HTML" разрешает использовать HTML-разметку.
    await message.answer(
        "\n".join(lines),
        parse_mode="HTML"
    )


# FUNCTION — получает и отправляет пользователю текущую погоду.
# message — сообщение пользователя Telegram.
# city — название города, для которого требуется узнать погоду.
async def show_current(message: Message, city: str):

    # METHOD CALL — ищет город и получает его координаты.
    place = await find_city(city)

    # IF STATEMENT — проверяет, удалось ли найти указанный город.
    if place is None:

        # METHOD CALL — сообщает пользователю, что город не найден.
        await message.answer(
            f"Не нашёл город «{city}» 😕\n"
            "Нажми кнопку или напиши другой город:"
        )

        # RETURN — завершает функцию, если город не найден.
        return

    # DICTIONARY UPDATE — сохраняет выбранный город пользователя.
    # Это позволяет использовать его при последующем запросе прогноза.
    USER_CITY[message.from_user.id] = city

    # METHOD CALL — получает текущую погоду по координатам города.
    current = await get_weather(
        place["latitude"],
        place["longitude"]
    )

    # LOCAL VARIABLE — преобразует погодный код в текстовое описание.
    desc = WEATHER_CODES.get(
        current["weather_code"],
        "🤷"
    )

    # DICTIONARY UPDATE — сохраняет текущий этап диалога.
    # Значение period означает, что пользователь должен выбрать
    # период прогноза погоды.
    USER_STEP[message.from_user.id] = "period"

    # METHOD CALL — отправляет пользователю текущую погоду.
    await message.answer(
        f"🌦 <b>Погода · {h(place['name'])}</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🌡 Сейчас: <b>{current['temperature_2m']}°C</b>\n"
        f"🤗 Ощущается: {current['apparent_temperature']}°C\n"
        f"☁️ Небо: {desc}\n"
        f"💨 Ветер: {current['wind_speed_10m']} м/с\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"<i>Выбери период прогноза 👇</i>",

        # PROPERTY — включает HTML-форматирование сообщения.
        parse_mode="HTML",

        # PROPERTY — показывает клавиатуру выбора периода прогноза.
        reply_markup=period_kb
    )


# HANDLER — регистрирует обработчик команды /start.
# Декоратор dp.message связывает функцию с входящими сообщениями.
# CommandStart() фильтрует сообщения, содержащие команду /start.
@dp.message(CommandStart())
async def start_handler(message: Message):

    # DICTIONARY UPDATE — устанавливает этап диалога пользователя "start".
    USER_STEP[message.from_user.id] = "start"

    # METHOD CALL — отправляет приветственное сообщение.
    await message.answer(
        f"Привет, <b>{h(message.from_user.first_name)}</b>! "
        f"Я бот-погода 🌦\n"
        f"Нажми кнопку «Старт» внизу 👇",

        # PROPERTY — включает HTML-разметку сообщения.
        parse_mode="HTML",

        # PROPERTY — показывает стартовую клавиатуру.
        reply_markup=start_kb
    )


# HANDLER — регистрирует обработчик всех обычных сообщений.
# Если сообщение не обработано более конкретным фильтром,
# оно передаётся в эту функцию.
@dp.message()
async def main_handler(message: Message):

    # LOCAL VARIABLE — сохраняет текст сообщения пользователя.
    text = message.text

    # IF STATEMENT — проверяет, нажал ли пользователь кнопку "Старт".
    if text == "🚀 Старт":

        # METHOD CALL — предлагает выбрать город.
        await message.answer(
            "Выбери город:",
            reply_markup=city_kb
        )

        # DICTIONARY UPDATE — сохраняет этап выбора города.
        USER_STEP[message.from_user.id] = "cities"

    # ELSE IF — проверяет, выбрал ли пользователь прогноз на 3 дня.
    elif text == "📅 3 дня":

        # METHOD CALL — вызывает функцию отправки прогноза на 3 дня.
        await send_forecast(message, days=3)

    # ELSE IF — проверяет выбор прогноза на 7 дней.
    elif text == "📅 7 дней":

        # METHOD CALL — вызывает функцию отправки прогноза на 7 дней.
        await send_forecast(message, days=7)

    # ELSE IF — проверяет выбор прогноза на 14 дней.
    elif text == "📅 14 дней":

        # METHOD CALL — вызывает функцию отправки прогноза на 14 дней.
        await send_forecast(message, days=14)

    # ELSE IF — проверяет нажатие кнопки возврата назад.
    elif text == "🔙 Назад":

        # LOCAL VARIABLE — получает текущий этап диалога пользователя.
        step = USER_STEP.get(message.from_user.id)

        # IF STATEMENT — проверяет, находится ли пользователь
        # на этапе выбора периода прогноза.
        if step == "period":

            # METHOD CALL — возвращает пользователя к выбору города.
            await message.answer(
                "Выбери город или напиши вручную:",
                reply_markup=city_kb
            )

            # DICTIONARY UPDATE — меняет этап диалога на выбор города.
            USER_STEP[message.from_user.id] = "cities"

        # ELSE — если пользователь находится на другом этапе,
        # возвращает его к начальному экрану бота.
        else:
            await start_handler(message)

    # ELSE — если текст не совпадает ни с одной кнопкой,
    # программа воспринимает его как название города.
    else:

        # METHOD CALL — получает текущую погоду для введённого города.
        await show_current(message, text)


# FUNCTION — обрабатывает входящие Webhook-запросы от Telegram.
# request — объект HTTP-запроса, полученный веб-сервером.
async def handle_webhook(request):

    # IF STATEMENT — проверяет секретный токен из заголовка запроса.
    # Это позволяет отклонять запросы, которые не прошли проверку.
    if request.headers.get("X-Telegram-Bot-Api-Secret-Token") != SECRET_TOKEN:

        # RETURN — возвращает HTTP-код 403 (доступ запрещён).
        # Запрос не передаётся обработчикам бота.
        return web.Response(status=403)

    # LOCAL VARIABLE — получает содержимое входящего запроса в JSON.
    data = await request.json()

    # METHOD CALL — передаёт обновление Telegram диспетчеру aiogram.
    # Dispatcher определяет нужный обработчик и запускает его.
    await dp.feed_webhook_update(bot, data)

    # RETURN — отправляет серверу Telegram подтверждение успешной обработки.
    return web.Response(text="OK")


# FUNCTION — главная асинхронная функция запуска приложения.
async def main():

    # IF STATEMENT — проверяет, задан ли адрес Webhook.
    # Если адрес существует, программа запускается в режиме сервера.
    if WEBHOOK_URL:

        # METHOD CALL — регистрирует Webhook в Telegram.
        # Telegram будет отправлять обновления на указанный адрес.
        await bot.set_webhook(
            f"{WEBHOOK_URL}{WEBHOOK_PATH}",
            secret_token=SECRET_TOKEN,
        )

        # LOCAL VARIABLE — создаёт веб-приложение aiohttp.
        app = web.Application()

        # ROUTE REGISTRATION — регистрирует POST-маршрут.
        # Все POST-запросы по адресу /webhook передаются в handle_webhook.
        app.router.add_post(WEBHOOK_PATH, handle_webhook)

        # LOCAL VARIABLE — создаёт управляющий объект веб-сервера.
        runner = web.AppRunner(app)

        # METHOD CALL — подготавливает веб-приложение к запуску.
        await runner.setup()

        # LOCAL VARIABLE — создаёт TCP-сервер.
        # PORT берётся из переменных окружения.
        # Если PORT не задан, используется порт 8080.
        site = web.TCPSite(
            runner,
            host="0.0.0.0",
            port=int(os.getenv("PORT", 8080))
        )

        # METHOD CALL — запускает веб-сервер.
        await site.start()

        # ASYNC WAIT — создаёт событие, ожидание которого не завершается.
        # Благодаря этому сервер продолжает работать,
        # принимая входящие запросы Telegram.
        await asyncio.Event().wait()

    # ELSE — если WEBHOOK_URL не задан,
    # программа запускается в локальном режиме.
    else:

        # METHOD CALL — запускает Long Polling.
        # Бот самостоятельно обращается к Telegram и получает новые сообщения.
        await dp.start_polling(bot)


# PROGRAM ENTRY POINT — запускает главную асинхронную функцию.
# asyncio.run() создаёт цикл событий, выполняет main()
# и завершает работу цикла после выхода из функции.
asyncio.run(main())
