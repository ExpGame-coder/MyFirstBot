
# IMPORT — подключает модуль asyncio.
# Нужен для асинхронной работы программы и выполнения нескольких
# операций ввода-вывода без блокировки основного потока.
import asyncio

# IMPORT — подключает модуль os.
# Используется для получения переменных окружения,
# например токена бота, адреса сервера и номера порта.
import os

# IMPORT — подключает функцию загрузки переменных из файла .env.
from dotenv import load_dotenv

# IMPORT — импортирует веб-сервер web из библиотеки aiohttp.
# Он необходим для приёма входящих запросов Telegram через Webhook.
from aiohttp import web

# IMPORT — подключает библиотеку aiohttp.
# Используется для отправки HTTP-запросов к Open-Meteo (поиск городов)
# и Visual Crossing (получение текущей погоды и прогноза).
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

# METHOD CALL — загружает переменные окружения из локального файла .env.
load_dotenv()

# GLOBAL VARIABLE — создаёт объект Telegram-бота.
# В качестве параметра передаётся токен доступа к Telegram Bot API.
bot = Bot(token=BOT_TOKEN)

# GLOBAL VARIABLE — создаёт диспетчер сообщений.
# Через него регистрируются обработчики команд и обычных сообщений.
dp = Dispatcher()

# GLOBAL VARIABLE — получает адрес сервера из переменных окружения.
# На сервере здесь должен находиться адрес размещённого приложения.
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

# GLOBAL VARIABLE — получает API-ключ Visual Crossing из переменных окружения.
# Ключ используется для авторизации запросов к погодному сервису.
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY", "")

# GLOBAL CONSTANT — основной адрес Visual Crossing Timeline Weather API.
WEATHER_API_URL = (
    "https://weather.visualcrossing.com/"
    "VisualCrossingWebServices/rest/services/timeline"
)

# GLOBAL CONSTANT — задаёт путь, по которому сервер принимает Webhook.
WEBHOOK_PATH = "/webhook"

# GLOBAL CONSTANT — получает секретный токен из переменных окружения Render.
# Telegram использует его для проверки подлинности входящих запросов.
SECRET_TOKEN = os.getenv("TELEGRAM_WEBHOOK_SECRET", "")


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


# GLOBAL CONSTANT — словарь погодных значков Visual Crossing.
# Ключ — идентификатор погодного условия, который возвращает API.
# Значение — эмодзи для отображения в Telegram.
WEATHER_ICONS = {
    "clear-day": "☀️",
    "clear-night": "🌙",
    "partly-cloudy-day": "🌤️",
    "partly-cloudy-night": "☁️",
    "cloudy": "☁️",
    "fog": "🌫️",
    "rain": "🌧️",
    "showers-day": "🌦️",
    "showers-night": "🌧️",
    "snow": "❄️",
    "snow-showers-day": "🌨️",
    "snow-showers-night": "🌨️",
    "sleet": "🌨️",
    "hail": "🌨️",
    "thunder-rain": "⛈️",
    "thunder-showers-day": "⛈️",
    "thunder-showers-night": "⛈️",
    "wind": "💨",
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
async def get_weather(lat, lon):

    # IF STATEMENT — проверяет наличие API-ключа.
    if not WEATHER_API_KEY:
        raise RuntimeError("Не найден WEATHER_API_KEY в переменных окружения.")

    # LOCAL VARIABLE — формирует адрес запроса с координатами города.
    url = f"{WEATHER_API_URL}/{lat},{lon}"

    # LOCAL VARIABLE — задаёт параметры запроса к Visual Crossing.
    params = {
        "key": WEATHER_API_KEY,
        "unitGroup": "metric",
        "include": "current",
        "lang": "ru",
        "contentType": "json",
    }

    # LOCAL VARIABLE — устанавливает максимальное время ожидания HTTP-запроса: 20 секунд.
    timeout = aiohttp.ClientTimeout(total=20)
    # ASYNC CONTEXT — создаёт HTTP-сессию с ограничением времени ожидания.
    async with aiohttp.ClientSession(timeout=timeout) as session:

        # API REQUEST — отправляет запрос текущей погоды.
        async with session.get(url, params=params) as response:

            # IF STATEMENT — проверяет успешность HTTP-запроса.
            if response.status != 200:

                # LOCAL VARIABLE — получает текст ошибки сервера.
                reason = await response.text()

                # ERROR — сообщает о проблеме получения погоды.
                raise RuntimeError(
                    f"Ошибка Visual Crossing API ({response.status}): {reason}"
                )

            # LOCAL VARIABLE — получает ответ API в формате JSON.
            data = await response.json()

    # IF STATEMENT — проверяет наличие текущих погодных условий.
    if "currentConditions" not in data:

        # ERROR — сообщает об отсутствии необходимых данных.
        raise RuntimeError("Visual Crossing не вернул текущую погоду.")

    # RETURN — возвращает данные текущей погоды.
    return data["currentConditions"]




# FUNCTION — асинхронная функция получения прогноза на несколько дней.
# lat — широта города.
# lon — долгота города.
# days — количество дней прогноза.
async def get_daily(lat, lon, days):

    # IF STATEMENT — проверяет наличие API-ключа.
    if not WEATHER_API_KEY:
        raise RuntimeError("Не найден WEATHER_API_KEY в переменных окружения.")

    # LOCAL VARIABLE — формирует адрес запроса с координатами города.
    url = f"{WEATHER_API_URL}/{lat},{lon}"

    # LOCAL VARIABLE — задаёт параметры запроса прогноза.
    params = {
        "key": WEATHER_API_KEY,
        "unitGroup": "metric",
        "include": "days",
        "lang": "ru",
        "contentType": "json",
    }

    # LOCAL VARIABLE — устанавливает ограничения времени ожидания HTTP-запроса.
    timeout = aiohttp.ClientTimeout(total=20)

    # ASYNC CONTEXT — создаёт HTTP-сессию с тайм-аутом 20 секунд.
    async with aiohttp.ClientSession(timeout=timeout) as session:

        # API REQUEST — отправляет запрос ежедневного прогноза.
        async with session.get(url, params=params) as response:

            # IF STATEMENT — проверяет успешность HTTP-запроса.
            if response.status != 200:

                # LOCAL VARIABLE — получает описание ошибки API.
                reason = await response.text()

                # ERROR — сообщает о проблеме получения прогноза.
                raise RuntimeError(
                    f"Ошибка Visual Crossing API ({response.status}): {reason}"
                )

            # LOCAL VARIABLE — получает ответ сервера в формате JSON.
            data = await response.json()

    # IF STATEMENT — проверяет наличие ежедневного прогноза.
    if "days" not in data:

        # ERROR — сообщает об отсутствии данных прогноза.
        raise RuntimeError("Visual Crossing не вернул ежедневный прогноз.")

    # LOCAL VARIABLE — оставляет только необходимое количество дней.
    daily = data["days"][:days]

    # RETURN — возвращает список погодных данных по дням.
    return daily



# FUNCTION — обрабатывает ошибки погодного сервиса.
# message — сообщение пользователя Telegram.
# error — объект возникшей ошибки.
# action — название операции, во время которой произошёл сбой.
async def report_weather_error(message: Message, error: Exception, action: str):

    # LOCAL VARIABLE — преобразует ошибку в текст для записи в лог.
    error_text = str(error)

    # OUTPUT — записывает подробности ошибки в журнал Render.
    # Это поможет определить причину сбоя при диагностике.
    print(
        f"[WEATHER ERROR] {action}: "
        f"{type(error).__name__}: {error_text}"
    )

    # IF STATEMENT — проверяет, не превышен ли лимит API.
    if "429" in error_text:

        # LOCAL VARIABLE — формирует сообщение о превышении лимита.
        user_message = (
            "⚠️ Сервис погоды временно ограничил количество запросов.\n"
            "Попробуй немного позже."
        )

    # ELSE IF — проверяет проблему авторизации.
    elif "401" in error_text:

        # LOCAL VARIABLE — сообщает о проблеме с API-ключом.
        user_message = (
            "⚠️ Не удалось авторизоваться в погодном сервисе.\n"
            "Попробуй позже."
        )

    # ELSE — обрабатывает остальные ошибки.
    else:

        # LOCAL VARIABLE — формирует универсальное сообщение.
        user_message = (
            "😕 Не удалось получить данные о погоде.\n"
            "Проверь соединение или попробуй немного позже."
        )

    # METHOD CALL — отправляет пользователю сообщение об ошибке.
    await message.answer(user_message)



# FUNCTION — формирует и отправляет пользователю прогноз погоды.
# message — объект входящего сообщения Telegram.
# days — количество дней, на которое требуется прогноз.
async def send_forecast(message: Message, days: int):

    # LOCAL VARIABLE — получает ранее выбранный город пользователя.
    city = USER_CITY.get(message.from_user.id)

    # IF STATEMENT — проверяет, выбран ли город.
    if city is None:
        await message.answer(
            "Сначала выбери город! 👇",
            reply_markup=city_kb
        )
        return

    # TRY — начинает блок обработки возможных ошибок API.
    try:

        # METHOD CALL — получает координаты выбранного города.
        place = await find_city(city)

        # IF STATEMENT — проверяет результат поиска города.
        if place is None:
            await message.answer("Не удалось найти выбранный город.")
            return

        # METHOD CALL — получает прогноз через Visual Crossing.
        daily = await get_daily(
            place["latitude"],
            place["longitude"],
            days
        )

    # EXCEPT — перехватывает ошибки поиска города и получения прогноза.
    except Exception as error:

        # METHOD CALL — сообщает пользователю о проблеме.
        await report_weather_error(
            message,
            error,
            "получение прогноза"
        )
        return

    # IF STATEMENT — проверяет, получен ли прогноз.
    if not daily:
        await message.answer("Для этого города пока нет данных прогноза.")
        return

    # LOCAL VARIABLE — создаёт список строк будущего сообщения.
    lines = [
        f"📅 <b>{h(city)} · ближайшие {days} дн.</b>",
        "━━━━━━━━━━━━━━━━━━",
    ]

    # LOOP — перебирает каждый день прогноза.
    for day in daily:

        # LOCAL VARIABLE — получает дату прогноза.
        date = day.get("datetime", "")

        # LOCAL VARIABLE — преобразует дату в формат ДД.ММ.
        nice_day = (
            f"{date[8:10]}.{date[5:7]}"
            if len(date) >= 10
            else "—"
        )

        # LOCAL VARIABLE — получает максимальную температуру.
        t_max = day.get("tempmax")

        # LOCAL VARIABLE — получает минимальную температуру.
        t_min = day.get("tempmin")

        # LOCAL VARIABLE — проверяет наличие максимальной температуры.
        t_max_text = (
            f"{round(t_max):+d}°"
            if isinstance(t_max, (int, float))
            else "—"
        )

        # LOCAL VARIABLE — проверяет наличие минимальной температуры.
        t_min_text = (
            f"{round(t_min):+d}°"
            if isinstance(t_min, (int, float))
            else "—"
        )

        # LOCAL VARIABLE — получает описание погодных условий.
        desc = h(str(day.get("conditions") or "Нет данных"))

        # LOCAL VARIABLE — получает идентификатор погодного значка.
        icon = WEATHER_ICONS.get(day.get("icon"), "🌤️")

        # METHOD CALL — добавляет информацию о дне в список.
        lines.append(
            f"{nice_day}  {icon} {desc}  "
            f"<b>{t_max_text}</b> / {t_min_text}"
        )

    # METHOD CALL — объединяет строки и отправляет прогноз пользователю.
    await message.answer(
        "\n".join(lines),
        parse_mode="HTML"
    )



# FUNCTION — получает и отправляет пользователю текущую погоду.
# message — сообщение пользователя Telegram.
# city — название города, для которого требуется узнать погоду.
async def show_current(message: Message, city: str):

    # TRY — начинает обработку возможных ошибок API.
    try:

        # METHOD CALL — ищет город и получает его координаты.
        place = await find_city(city)

        # IF STATEMENT — проверяет, удалось ли найти город.
        if place is None:
            await message.answer(
                f"Не нашёл город «{h(city)}» 😕\n"
                "Нажми кнопку или напиши другой город:"
            )
            return

        # METHOD CALL — получает текущую погоду через Visual Crossing.
        current = await get_weather(
            place["latitude"],
            place["longitude"]
        )

    # EXCEPT — перехватывает ошибки поиска и получения погоды.
    except Exception as error:

        # METHOD CALL — сообщает пользователю о проблеме.
        await report_weather_error(
            message,
            error,
            "получение текущей погоды"
        )
        return

    # DICTIONARY UPDATE — сохраняет выбранный город пользователя.
    USER_CITY[message.from_user.id] = city

    # LOCAL VARIABLE — получает текстовое описание погоды.
    desc = h(str(current.get("conditions") or "Нет данных"))

    # LOCAL VARIABLE — получает подходящий погодный значок.
    icon = WEATHER_ICONS.get(current.get("icon"), "🌤️")

    # LOCAL VARIABLE — получает текущую температуру.
    temperature = current.get("temp")

    # LOCAL VARIABLE — получает ощущаемую температуру.
    feels_like = current.get("feelslike")

    # LOCAL VARIABLE — получает скорость ветра.
    wind_speed = current.get("windspeed")

    # IF STATEMENT — проверяет наличие текущей температуры.
    temperature_text = (
        f"{temperature:.1f}°C"
        if isinstance(temperature, (int, float))
        else "Нет данных"
    )

    # IF STATEMENT — проверяет наличие ощущаемой температуры.
    feels_like_text = (
        f"{feels_like:.1f}°C"
        if isinstance(feels_like, (int, float))
        else "Нет данных"
    )

    # IF STATEMENT — проверяет наличие скорости ветра.
    wind_speed_text = (
        f"{wind_speed:.1f} км/ч"
        if isinstance(wind_speed, (int, float))
        else "Нет данных"
    )

    # DICTIONARY UPDATE — сохраняет этап выбора периода прогноза.
    USER_STEP[message.from_user.id] = "period"

    # METHOD CALL — отправляет пользователю текущую погоду.
    await message.answer(
        f"🌦 <b>Погода · {h(place['name'])}</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🌡 Сейчас: <b>{temperature_text}</b>\n"
        f"🤗 Ощущается: {feels_like_text}\n"
        f"☁️ Небо: {icon} {desc}\n"
        f"💨 Ветер: {wind_speed_text}\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"<i>Выбери период прогноза 👇</i>",
        parse_mode="HTML",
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

        # IF STATEMENT — проверяет наличие секретного токена Webhook.
        # Если токен отсутствует, запуск сервера прекращается.
        if not SECRET_TOKEN:
            raise RuntimeError(
                "Не задан TELEGRAM_WEBHOOK_SECRET в переменных окружения."
            )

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

        # ASYNC WAIT — ожидает входящие запросы Telegram.
        await asyncio.Event().wait()

    # ELSE — если WEBHOOK_URL не задан,
    # программа запускается в локальном режиме.
    else:

        # METHOD CALL — удаляет активный Webhook перед локальным запуском.
        # Это необходимо, чтобы Telegram разрешил использовать Long Polling.
        await bot.delete_webhook(drop_pending_updates=True)

        # METHOD CALL — запускает Long Polling.
        # Бот самостоятельно получает новые сообщения от Telegram.
        await dp.start_polling(bot)


# PROGRAM ENTRY POINT — запускает главную асинхронную функцию.
# asyncio.run() создаёт цикл событий и выполняет main().
asyncio.run(main())
