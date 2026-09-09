import asyncio
import os
from aiohttp import web
import aiohttp
from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import (Message, ReplyKeyboardMarkup,
                           KeyboardButton)

try:
    from config import BOT_TOKEN
except ImportError:
    BOT_TOKEN = os.getenv("BOT_TOKEN")

from html import escape as h


bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
WEBHOOK_URL = os.getenv("WEBHOOK_URL")     # на сервере: https://...onrender.com
WEBHOOK_PATH = "/webhook"
SECRET_TOKEN = "super-secret-evgeny-2026"  # пароль для входящих запросов

USER_CITY = {}
USER_STEP = {}

start_kb: ReplyKeyboardMarkup = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🚀 Старт")],
    ],
    resize_keyboard=True,
)

city_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="Краснодар"), KeyboardButton(text="Москва")],
        [KeyboardButton(text="Санкт-Петербург")],
        [KeyboardButton(text="🔙 Назад")],
    ],
    resize_keyboard=True,
)

period_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📅 3 дня"),
         KeyboardButton(text="📅 7 дней"),
         KeyboardButton(text="📅 14 дней")],
        [KeyboardButton(text="🔙 Назад")],
    ],
    resize_keyboard=True,
)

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

async def find_city(city):
    url = "https://geocoding-api.open-meteo.com/v1/search"
    params = {"name": city, "count": 1, "language": "ru", "format": "json"}
    async with aiohttp.ClientSession() as session:
        async with session.get(url, params=params) as response:
            data = await response.json()
    if not data.get("results"):
        return None
    return data["results"][0]

async def get_weather(lat, lon):
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,apparent_temperature,weather_code,wind_speed_10m",
        "wind_speed_unit": "ms",
        "timezone": "auto",
    }
    async with aiohttp.ClientSession() as session:
        async with session.get(url, params=params) as response:
            data = await response.json()
    return data["current"]

async def get_daily(lat, lon, days):
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": "temperature_2m_max,temperature_2m_min,weather_code",
        "forecast_days": days,
        "timezone": "auto",
    }
    async with aiohttp.ClientSession() as session:
        async with session.get(url, params=params) as response:
            data = await response.json()
    return data["daily"]

async def send_forecast(message: Message, days: int):
    city = USER_CITY.get(message.from_user.id)
    if city is None:
        await message.answer("Сначала выбери город! 👇", reply_markup=city_kb)
        return
    place = await find_city(city)
    daily = await get_daily(place["latitude"], place["longitude"], days)
    lines = [
        f"📅 <b>{h(city)} · ближайшие {days} дн.</b>",
        "━━━━━━━━━━━━━━━━━━",
    ]
    for i in range(len(daily["time"])):
        day = daily["time"][i]
        nice_day = f"{day[8:10]}.{day[5:7]}"
        t_max = round(daily["temperature_2m_max"][i])
        t_min = round(daily["temperature_2m_min"][i])
        desc = WEATHER_CODES.get(daily["weather_code"][i], "🤷")
        lines.append(f"{nice_day}  {desc}  <b>{t_max:+d}°</b> / {t_min:+d}°")
    await message.answer("\n".join(lines), parse_mode="HTML")

async def show_current(message: Message, city: str):
    place = await find_city(city)
    if place is None:
        await message.answer(
            f"Не нашёл город «{city}» 😕\n"
            "Нажми кнопку или напиши другой город:"
        )
        return
    USER_CITY[message.from_user.id] = city
    current = await get_weather(place["latitude"], place["longitude"])
    desc = WEATHER_CODES.get(current["weather_code"], "🤷")
    USER_STEP[message.from_user.id] = "period"
    await message.answer(
        f"🌦 <b>Погода · {h(place['name'])}</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🌡 Сейчас: <b>{current['temperature_2m']}°C</b>\n"
        f"🤗 Ощущается: {current['apparent_temperature']}°C\n"
        f"☁️ Небо: {desc}\n"
        f"💨 Ветер: {current['wind_speed_10m']} м/с\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"<i>Выбери период прогноза 👇</i>",
        parse_mode="HTML",
        reply_markup=period_kb
    )

@dp.message(CommandStart())
async def start_handler(message: Message):
    USER_STEP[message.from_user.id] = "start"
    await message.answer(
        f"Привет, <b>{h(message.from_user.first_name)}</b>! "
        f"Я бот-погода 🌦\n"
        f"Нажми кнопку «Старт» внизу 👇",
        parse_mode="HTML",
        reply_markup=start_kb
    )

@dp.message()
async def main_handler(message: Message):
    text = message.text

    if text == "🚀 Старт":
        await message.answer("Выбери город:", reply_markup=city_kb)
        USER_STEP[message.from_user.id] = "cities"
    elif text == "📅 3 дня":
        await send_forecast(message, days=3)
    elif text == "📅 7 дней":
        await send_forecast(message, days=7)
    elif text == "📅 14 дней":
        await send_forecast(message, days=14)
    elif text == "🔙 Назад":
        step = USER_STEP.get(message.from_user.id)
        if step == "period":
            await message.answer("Выбери город или напиши вручную:", reply_markup=city_kb)
            USER_STEP[message.from_user.id] = "cities"
        else:
            await start_handler(message)
    else:
        await show_current(message, text)

async def handle_webhook(request):
    if request.headers.get("X-Telegram-Bot-Api-Secret-Token") != SECRET_TOKEN:
        return web.Response(status=403)    # чужим вход воспрещён!
    data = await request.json()
    await dp.feed_webhook_update(bot, data)
    return web.Response(text="OK")


async def main():
    if WEBHOOK_URL:    # режим сервера
        await bot.set_webhook(
            f"{WEBHOOK_URL}{WEBHOOK_PATH}",
            secret_token=SECRET_TOKEN,
        )
        app = web.Application()
        app.router.add_post(WEBHOOK_PATH, handle_webhook)
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, host="0.0.0.0",
                           port=int(os.getenv("PORT", 8080)))
        await site.start()
        await asyncio.Event().wait()       # работать вечно
    else:              # режим дома
        await dp.start_polling(bot)

asyncio.run(main())