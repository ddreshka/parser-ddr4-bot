import os
import asyncio
import logging
import re
import time
import requests
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.enums import ParseMode

BOT_TOKEN = os.getenv("BOT_TOKEN")

url = "https://catalog.onliner.by/sdapi/catalog.api/search/dram"
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/json",
}

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

first_kb = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="🔍 Найти выгодную DDR4")]],
    resize_keyboard=True
)
second_kb = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="🔍 Найти выгодную DDR5")]],
    resize_keyboard=True
)


def get_gb(text: str) -> int | None:
    kit = re.search(r"(\d+)\s*[xх*]\s*(\d+)\s*ГБ", text, re.IGNORECASE)
    if kit:
        return int(kit.group(1)) * int(kit.group(2))
    single = re.search(r"(\d+)\s*ГБ", text, re.IGNORECASE)
    if single:
        return int(single.group(1))
    return None


def scan_ddr4_ram(pages_to_scan: int = 100) -> list[dict]:
    results = []

    for page in range(1, pages_to_scan + 1):
        params = {
            f"dramkit{chr(91)}0{chr(93)}": "ddr4dimm",
            "dramkit[operation]": "union",
            "order": "price:asc",
            "page": page,
        }
        response = requests.get(url, params=params, headers=headers, timeout=15)
        response.raise_for_status()
        products = response.json().get("products", [])

        if not products:
            break

        for item in products:
            prices = item.get("prices")
            if not prices or not prices.get("price_min"):
                continue

            desc = item.get("description", "")
            if "DDR4" not in desc:
                continue

            price = float(prices["price_min"]["amount"])
            volume = get_gb(desc)

            if volume and volume > 0:
                results.append({
                    "name": item.get("full_name"),
                    "volume_gb": volume,
                    "price_byn": price,
                    "price_per_gb": round(price / volume, 2),
                    "url": item.get("html_url"),
                })
        time.sleep(0.3)

    results.sort(key=lambda x: x["price_per_gb"])
    return results

def scan_ddr5_ram(pages_to_scan: int = 100) -> list[dict]:
    results = []

    for page in range(1, pages_to_scan + 1):
        params = {
            f"dramkit{chr(91)}0{chr(93)}": "ddr5dimm",
            "dramkit[operation]": "union",
            "order": "price:asc",
            "page": page,
        }
        response = requests.get(url, params=params, headers=headers, timeout=15)
        response.raise_for_status()
        products = response.json().get("products", [])

        if not products:
            break

        for item in products:
            prices = item.get("prices")
            if not prices or not prices.get("price_min"):
                continue

            desc = item.get("description", "")
            if "DDR5" not in desc:
                continue

            price = float(prices["price_min"]["amount"])
            volume = get_gb(desc)

            if volume and volume > 0:
                results.append({
                    "name": item.get("full_name"),
                    "volume_gb": volume,
                    "price_byn": price,
                    "price_per_gb": round(price / volume, 2),
                    "url": item.get("html_url"),
                })
        time.sleep(0.3)

    results.sort(key=lambda x: x["price_per_gb"])
    return results


def format_deals_message(deals: list[dict]) -> str:
    best = deals[0]
    
    lines = [
        "🏆 <b>САМАЯ ВЫГОДНАЯ ОЗУ DDR4 НА ONLINER.BY</b>\n",
        f"🔹 <b>Модель:</b> <a href='{best['url']}'>{best['name']}</a>",
        f"💾 <b>Объем:</b> {best['volume_gb']} ГБ",
        f"💰 <b>Цена:</b> {best['price_byn']:.2f} BYN",
        f"🔥 <b>Выгода:</b> <b>{best['price_per_gb']:.2f} BYN за 1 ГБ</b>\n",
        "📊 <b>ТОП-5 ПРЕДЛОЖЕНИЙ ПО ЦЕНЕ ЗА 1 ГБ:</b>\n"
    ]

    for idx, item in enumerate(deals[:5], start=1):
        lines.append(
            f"{idx}. <b>{item['price_per_gb']:.2f} BYN/ГБ</b> — "
            f"<a href='{item['url']}'>{item['name']}</a> "
            f"({item['volume_gb']} ГБ за {item['price_byn']:.2f} BYN)"
        )

    return "\n".join(lines)

def format_deals_message5(deals: list[dict]) -> str:
    best = deals[0]
    
    lines = [
        "🏆 <b>САМАЯ ВЫГОДНАЯ ОЗУ DDR5 НА ONLINER.BY</b>\n",
        f"🔹 <b>Модель:</b> <a href='{best['url']}'>{best['name']}</a>",
        f"💾 <b>Объем:</b> {best['volume_gb']} ГБ",
        f"💰 <b>Цена:</b> {best['price_byn']:.2f} BYN",
        f"🔥 <b>Выгода:</b> <b>{best['price_per_gb']:.2f} BYN за 1 ГБ</b>\n",
        "📊 <b>ТОП-5 ПРЕДЛОЖЕНИЙ ПО ЦЕНЕ ЗА 1 ГБ:</b>\n"
    ]

    for idx, item in enumerate(deals[:5], start=1):
        lines.append(
            f"{idx}. <b>{item['price_per_gb']:.2f} BYN/ГБ</b> — "
            f"<a href='{item['url']}'>{item['name']}</a> "
            f"({item['volume_gb']} ГБ за {item['price_byn']:.2f} BYN)"
        )

    return "\n".join(lines)


@dp.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        "Привет! Я помогу найти самую выгодную оперативную память DDR4 по цене за гигабайт в каталоге Onliner.by.\n\n"
        "Нажми на кнопку ниже, чтобы начать сканирование 👇",
        reply_markup=first_kb+second_kb
    )


@dp.message(F.text == "🔍 Найти выгодную DDR4")
async def handle_search(message: Message):
    status_msg = await message.answer("⏳ <i>Сканирую каталог Onliner.by... Это займет около 15–30 секунд.</i>", parse_mode=ParseMode.HTML)

    try:
        deals = await asyncio.to_thread(scan_ddr4_ram, 100)
    except requests.RequestException as e:
        await status_msg.edit_text(f"❌ Ошибка сети при обращении к Onliner:\n<code>{e}</code>", parse_mode=ParseMode.HTML)
        return
    except Exception as e:
        await status_msg.edit_text(f"❌ Произошла непредвиденная ошибка:\n<code>{e}</code>", parse_mode=ParseMode.HTML)
        return

    if not deals:
        await status_msg.edit_text("⚠️ Не удалось найти подходящие предложения DDR4.")
        return

    response_text = format_deals_message(deals)
    await status_msg.edit_text(
        response_text,
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True
    )


@dp.message(F.text == "🔍 Найти выгодную DDR5")
async def handle_search(message: Message):
    status_msg = await message.answer("⏳ <i>Сканирую каталог Onliner.by... Это займет около 15–30 секунд.</i>", parse_mode=ParseMode.HTML)

    try:
        deals = await asyncio.to_thread(scan_ddr5_ram, 100)
    except requests.RequestException as e:
        await status_msg.edit_text(f"❌ Ошибка сети при обращении к Onliner:\n<code>{e}</code>", parse_mode=ParseMode.HTML)
        return
    except Exception as e:
        await status_msg.edit_text(f"❌ Произошла непредвиденная ошибка:\n<code>{e}</code>", parse_mode=ParseMode.HTML)
        return

    if not deals:
        await status_msg.edit_text("⚠️ Не удалось найти подходящие предложения DDR5.")
        return

    response_text = format_deals_message5(deals)
    await status_msg.edit_text(
        response_text,
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True
    )


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

