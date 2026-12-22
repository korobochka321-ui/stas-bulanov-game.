
import os
import logging
from aiohttp import web

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    Message,
    CallbackQuery,
    PreCheckoutQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    WebAppInfo,
    MenuButtonWebApp,
    BotCommand,
    LabeledPrice,
)
from aiogram.webhook.aiohttp_server import (
    SimpleRequestHandler,
    setup_application,
)

logging.basicConfig(level=logging.INFO)

# Настройки
BOT_TOKEN = os.getenv("BOT_TOKEN")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")
RENDER_EXTERNAL_URL = os.getenv("RENDER_EXTERNAL_URL")

PORT = int(os.getenv("PORT", "10000"))

GAME_URL = "https://korobochka321-ui.github.io/stas-bulanov-game./"

if not BOT_TOKEN:
    raise RuntimeError("Не задана переменная BOT_TOKEN")

if not WEBHOOK_SECRET:
    raise RuntimeError("Не задана переменная WEBHOOK_SECRET")

if not RENDER_EXTERNAL_URL:
    raise RuntimeError("Не найдена переменная RENDER_EXTERNAL_URL")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Суммы пожертвований
DONATION_AMOUNTS = [25, 50, 100, 250, 500]


# Главное меню
def main_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🎮 Играть",
                    web_app=WebAppInfo(url=GAME_URL)
                )
            ],
            [
                InlineKeyboardButton(
                    text="❤️ Помочь развитию игры",
                    callback_data="donate"
                )
            ]
        ]
    )


# Меню пожертвований
def donation_keyboard():
    buttons = []

    for amount in DONATION_AMOUNTS:
        buttons.append([
            InlineKeyboardButton(
                text=f"⭐ {amount} Stars",
                callback_data=f"donate:{amount}"
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            text="⬅️ Назад",
            callback_data="back"
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


# Старт
@dp.message(CommandStart())
async def start_handler(message: Message):
    await message.answer(
        "🚗 Добро пожаловать в игру «Стас Буланов — Зима»!\n\n"
        "Нажми «Играть», чтобы начать приключение.\n\n"
        "❤️ Хочешь помочь развитию игры?\n"
        "Поддержи разработку добровольным пожертвованием!",
        reply_markup=main_keyboard()
    )


# Запуск игры
@dp.message(Command("game"))
async def game_handler(message: Message):
    await message.answer(
        "🚗 Запускай игру!",
        reply_markup=main_keyboard()
    )


# Команда доната
@dp.message(Command("donate"))
async def donate_command(message: Message):
    await message.answer(
        "❤️ Спасибо за желание поддержать игру!\n\n"
        "Выбери сумму пожертвования:",
        reply_markup=donation_keyboard()
    )


# Открытие меню доната
@dp.callback_query(F.data == "donate")
async def donate_handler(callback: CallbackQuery):
    await callback.message.answer(
        "❤️ Поддержать развитие игры «Стас Буланов — Зима»\n\n"
        "Твои пожертвования помогут улучшать игру, "
        "добавлять автомобили и новые локации.\n\n"
        "Выбери сумму:",
        reply_markup=donation_keyboard()
    )

    await callback.answer()


# Создание счёта Telegram Stars
@dp.callback_query(F.data.startswith("donate:"))
async def donation_payment(callback: CallbackQuery):
    try:
        amount = int(callback.data.split(":")[1])
    except (ValueError, IndexError):
        await callback.answer("Ошибка суммы", show_alert=True)
        return

    if amount not in DONATION_AMOUNTS:
        await callback.answer(
            "Недопустимая сумма",
            show_alert=True
        )
        return

    await callback.answer("Готовим счёт...")

    await bot.send_invoice(
        chat_id=callback.from_user.id,
        title="Поддержка игры",
        description=(
            "Добровольная поддержка разработки "
            "игры «Стас Буланов — Зима»."
        ),
        payload=f"donation:{amount}",
        provider_token="",
        currency="XTR",
        prices=[
            LabeledPrice(
                label="Поддержка разработки игры",
                amount=amount
            )
        ]
    )


# Кнопка назад
@dp.callback_query(F.data == "back")
async def back_handler(callback: CallbackQuery):
    await callback.message.answer(
        "🚗 Главное меню:",
        reply_markup=main_keyboard()
    )

    await callback.answer()


# Проверка оплаты перед подтверждением
@dp.pre_checkout_query()
async def pre_checkout_handler(query: PreCheckoutQuery):
    valid = query.currency == "XTR"

    try:
        amount = int(query.invoice_payload.split(":")[1])
        valid = (
            valid
            and query.invoice_payload.startswith("donation:")
            and amount in DONATION_AMOUNTS
            and query.total_amount == amount
        )
    except (ValueError, IndexError):
        valid = False

    if valid:
        await query.answer(ok=True)
    else:
        await query.answer(
            ok=False,
            error_message="Не удалось проверить платёж. Попробуй ещё раз."
        )


# Успешная оплата
@dp.message(F.successful_payment)
async def successful_payment_handler(message: Message):
    payment = message.successful_payment

    await message.answer(
        "❤️ Огромное спасибо за поддержку!\n\n"
        f"Ты пожертвовал ⭐ {payment.total_amount} Stars.\n\n"
        "Твоя помощь позволит развивать "
        "«Стас Буланов — Зима»!\n\n"
        "Спасибо, что ты с нами! 🚗"
    )

    logging.info(
        "Получен донат: %s Stars, пользователь: %s",
        payment.total_amount,
        message.from_user.id
    )


# Помощь
@dp.message(Command("help"))
async def help_handler(message: Message):
    await message.answer(
        "📋 Команды бота:\n\n"
        "/start — главное меню\n"
        "/game — запустить игру\n"
        "/donate — поддержать разработку\n"
        "/help — помощь",
        reply_markup=main_keyboard()
    )


# Запуск приложения
async def on_startup(bot: Bot):
    webhook_url = (
        f"{RENDER_EXTERNAL_URL.rstrip('/')}"
        f"/webhook/{WEBHOOK_SECRET}"
    )

    await bot.set_webhook(
        url=webhook_url,
        secret_token=WEBHOOK_SECRET,
        drop_pending_updates=True,
    )

    await bot.set_chat_menu_button(
        menu_button=MenuButtonWebApp(
            text="Играть",
            web_app=WebAppInfo(url=GAME_URL),
        )
    )

    await bot.set_my_commands([
        BotCommand(
            command="start",
            description="Главное меню"
        ),
        BotCommand(
            command="game",
            description="Запустить игру"
        ),
        BotCommand(
            command="donate",
            description="Помочь развитию игры"
        ),
        BotCommand(
            command="help",
            description="Помощь"
        ),
    ])

    logging.info("Webhook успешно установлен")


async def on_shutdown(bot: Bot):
    await bot.delete_webhook()
    await bot.session.close()


dp.startup.register(on_startup)
dp.shutdown.register(on_shutdown)

# HTTP-приложение
app = web.Application()

app.router.add_get(
    "/",
    lambda request: web.json_response({
        "status": "ok",
        "service": "Stas Bulanov Telegram Bot"
    })
)

SimpleRequestHandler(
    dispatcher=dp,
    bot=bot,
    secret_token=WEBHOOK_SECRET,
).register(
    app,
    path=f"/webhook/{WEBHOOK_SECRET}"
)

setup_application(app, dp, bot=bot)


if __name__ == "__main__":
    web.run_app(
        app,
        host="0.0.0.0",
        port=PORT
    )
