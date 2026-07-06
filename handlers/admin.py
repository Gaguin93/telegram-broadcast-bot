"""Обробники для адміна: розсилка та статистика."""
import asyncio
import logging

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

import database as db
from config import is_admin

router = Router()
logger = logging.getLogger(__name__)


class Broadcast(StatesGroup):
    waiting_message = State()
    confirm = State()


def _admin_only(user_id: int) -> bool:
    return is_admin(user_id)


@router.message(Command("stats"))
async def cmd_stats(message: Message) -> None:
    if not _admin_only(message.from_user.id):
        return
    s = await db.get_stats()
    await message.answer(
        "📊 <b>Статистика</b>\n\n"
        f"👥 Всього користувачів: <b>{s['total']}</b>\n"
        f"🟢 Активних (не заблокували бота): <b>{s['active']}</b>\n"
        f"💎 Платних підписників: <b>{s['paid']}</b>"
    )


@router.message(Command("broadcast"))
async def cmd_broadcast(message: Message, state: FSMContext) -> None:
    if not _admin_only(message.from_user.id):
        return
    await state.set_state(Broadcast.waiting_message)
    await message.answer(
        "📢 Надішліть повідомлення для розсилки "
        "(текст / фото / відео тощо).\n\n"
        "Для скасування — /cancel"
    )


@router.message(Command("cancel"), StateFilter(Broadcast))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("❌ Розсилку скасовано.")


@router.message(Broadcast.waiting_message)
async def broadcast_got_message(message: Message, state: FSMContext) -> None:
    if not _admin_only(message.from_user.id):
        return
    # Зберігаємо посилання на повідомлення для подальшого копіювання
    await state.update_data(from_chat_id=message.chat.id, message_id=message.message_id)
    await state.set_state(Broadcast.confirm)

    ids = await db.get_all_active_ids()
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Надіслати", callback_data="bc:send")
    kb.button(text="❌ Скасувати", callback_data="bc:cancel")
    kb.adjust(2)
    await message.answer(
        f"Повідомлення вище буде надіслано <b>{len(ids)}</b> користувачам.\n"
        "Підтвердити розсилку?",
        reply_markup=kb.as_markup(),
    )


@router.callback_query(F.data == "bc:cancel", StateFilter(Broadcast.confirm))
async def broadcast_cancel(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await call.message.edit_text("❌ Розсилку скасовано.")
    await call.answer()


@router.callback_query(F.data == "bc:send", StateFilter(Broadcast.confirm))
async def broadcast_send(call: CallbackQuery, state: FSMContext, bot: Bot) -> None:
    if not _admin_only(call.from_user.id):
        await call.answer()
        return

    data = await state.get_data()
    await state.clear()
    from_chat_id = data["from_chat_id"]
    message_id = data["message_id"]

    await call.message.edit_text("⏳ Розсилка почалась...")
    await call.answer()

    ids = await db.get_all_active_ids()
    sent, failed = 0, 0

    for user_id in ids:
        try:
            # copy_message зберігає будь-який тип контенту без позначки «переслано»
            await bot.copy_message(
                chat_id=user_id,
                from_chat_id=from_chat_id,
                message_id=message_id,
            )
            sent += 1
        except TelegramRetryAfter as e:
            # Досягли ліміту — чекаємо і пробуємо ще раз
            await asyncio.sleep(e.retry_after)
            try:
                await bot.copy_message(user_id, from_chat_id, message_id)
                sent += 1
            except Exception:
                failed += 1
        except TelegramForbiddenError:
            # Користувач заблокував бота — позначаємо неактивним
            await db.set_active(user_id, False)
            failed += 1
        except Exception as e:  # noqa: BLE001
            logger.warning("Не вдалося надіслати %s: %s", user_id, e)
            failed += 1

        # ~20 повідомлень/сек — у межах лімітів Telegram
        await asyncio.sleep(0.05)

    await bot.send_message(
        call.from_user.id,
        f"✅ Розсилка завершена.\n"
        f"Надіслано: <b>{sent}</b>\n"
        f"Помилок: <b>{failed}</b>",
    )
