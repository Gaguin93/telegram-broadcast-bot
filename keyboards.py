"""Inline-клавіатури."""
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from content import FREE_CONTENT, PAID_CONTENT


def main_menu() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="📗 Безкоштовний контент", callback_data="menu:free")
    kb.button(text="📕 Платний контент", callback_data="menu:paid")
    kb.button(text="💳 Оформити підписку", callback_data="subscribe")
    kb.button(text="ℹ️ Мій статус", callback_data="my_status")
    kb.adjust(1)
    return kb.as_markup()


def content_list(kind: str) -> InlineKeyboardMarkup:
    """Список матеріалів. kind: 'free' | 'paid'."""
    items = FREE_CONTENT if kind == "free" else PAID_CONTENT
    kb = InlineKeyboardBuilder()
    for key, item in items.items():
        kb.button(text=item["title"], callback_data=f"item:{kind}:{key}")
    kb.button(text="⬅️ Назад", callback_data="menu:main")
    kb.adjust(1)
    return kb.as_markup()


def back_to(kind: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="⬅️ Назад", callback_data=f"menu:{kind}")
    return kb.as_markup()


def subscribe_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    # Заглушка LiqPay — у реальному боті тут буде посилання на оплату
    kb.button(text="🔗 Перейти до оплати (LiqPay)", url="https://www.liqpay.ua/")
    kb.button(text="✅ Я оплатив(ла)", callback_data="paid_check")
    kb.button(text="⬅️ Назад", callback_data="menu:main")
    kb.adjust(1)
    return kb.as_markup()
