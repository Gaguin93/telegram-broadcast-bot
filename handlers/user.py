"""Обробники для звичайних користувачів."""
from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, Message

import database as db
import keyboards as kb
from content import FREE_CONTENT, PAID_CONTENT

router = Router()

WELCOME = (
    "👋 Привіт, {name}!\n\n"
    "Це бот з уроками та постами.\n"
    "• 📗 Частина контенту — безкоштовна.\n"
    "• 📕 Частина — тільки для платних підписників.\n\n"
    "Обери розділ нижче 👇"
)


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    user = message.from_user
    await db.add_user(user.id, user.username, user.full_name)
    await message.answer(
        WELCOME.format(name=user.first_name),
        reply_markup=kb.main_menu(),
    )


@router.message(Command("menu"))
async def cmd_menu(message: Message) -> None:
    await message.answer("Головне меню 👇", reply_markup=kb.main_menu())


@router.callback_query(F.data == "menu:main")
async def cb_main(call: CallbackQuery) -> None:
    await call.message.edit_text("Головне меню 👇", reply_markup=kb.main_menu())
    await call.answer()


@router.callback_query(F.data == "menu:free")
async def cb_free_list(call: CallbackQuery) -> None:
    await call.message.edit_text(
        "📗 Безкоштовний контент:", reply_markup=kb.content_list("free")
    )
    await call.answer()


@router.callback_query(F.data == "menu:paid")
async def cb_paid_list(call: CallbackQuery) -> None:
    await call.message.edit_text(
        "📕 Платний контент (потрібна підписка):",
        reply_markup=kb.content_list("paid"),
    )
    await call.answer()


@router.callback_query(F.data.startswith("item:"))
async def cb_open_item(call: CallbackQuery) -> None:
    # формат: item:<kind>:<key>
    _, kind, key = call.data.split(":", 2)

    if kind == "free":
        item = FREE_CONTENT.get(key)
        if not item:
            await call.answer("Контент не знайдено", show_alert=True)
            return
        await call.message.edit_text(item["text"], reply_markup=kb.back_to("free"))
        await call.answer()
        return

    # Платний контент — перевіряємо підписку в БД
    item = PAID_CONTENT.get(key)
    if not item:
        await call.answer("Контент не знайдено", show_alert=True)
        return

    if await db.is_subscribed(call.from_user.id):
        await call.message.edit_text(item["text"], reply_markup=kb.back_to("paid"))
        await call.answer()
    else:
        await call.answer("🔒 Тільки для підписників", show_alert=True)
        await call.message.edit_text(
            "🔒 Цей матеріал доступний тільки за <b>активною підпискою</b>.\n\n"
            "Оформіть підписку, щоб відкрити всі платні уроки 👇",
            reply_markup=kb.subscribe_kb(),
        )


@router.callback_query(F.data == "subscribe")
async def cb_subscribe(call: CallbackQuery) -> None:
    await call.message.edit_text(SUBSCRIBE_TEXT, reply_markup=kb.subscribe_kb())
    await call.answer()


SUBSCRIBE_TEXT = (
    "💳 <b>Оформлення підписки</b>\n\n"
    "Вартість: <b>199 грн / місяць</b>\n\n"
    "📌 <b>Інструкція (заглушка LiqPay):</b>\n"
    "1. Натисніть «🔗 Перейти до оплати (LiqPay)».\n"
    "2. Оплатіть підписку зручним способом.\n"
    "3. Поверніться в бота і натисніть «✅ Я оплатив(ла)».\n\n"
    "<i>Це демо-заглушка. У реальному боті тут буде згенероване платіжне "
    "посилання LiqPay, а активація підписки відбудеться автоматично через "
    "callback від платіжної системи.</i>"
)


@router.callback_query(F.data == "paid_check")
async def cb_paid_check(call: CallbackQuery) -> None:
    """Демо-активація підписки після «оплати».

    ⚠️ У бойовому боті НЕ можна активувати підписку просто по натисканню —
    активація має йти тільки з перевіреного callback від LiqPay (перевірка
    підпису). Тут — для демонстрації доступу до платного контенту.
    """
    await db.set_paid(call.from_user.id, days=30)
    await call.answer("✅ Підписку активовано на 30 днів!", show_alert=True)
    await call.message.edit_text(
        "🎉 Дякуємо! Підписка активна 30 днів.\n"
        "Тепер вам доступний увесь платний контент.",
        reply_markup=kb.main_menu(),
    )


@router.callback_query(F.data == "my_status")
async def cb_my_status(call: CallbackQuery) -> None:
    import time

    user = await db.get_user(call.from_user.id)
    if user and await db.is_subscribed(call.from_user.id):
        until = user["paid_until"]
        if until:
            days_left = max(0, (until - int(time.time())) // 86400)
            status = f"✅ Активна підписка (залишилось ~{days_left} дн.)"
        else:
            status = "✅ Активна підписка (безстрокова)"
    else:
        status = "❌ Підписки немає (доступний тільки безкоштовний контент)"

    await call.answer(status, show_alert=True)
