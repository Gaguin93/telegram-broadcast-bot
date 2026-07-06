# Telegram-бот: розсилки + платний контент (aiogram 3)

Бот з безкоштовним і платним контентом, розсилкою та статистикою для адміна.
SQLite для зберігання користувачів і підписок.

## Можливості

- `/start` — підписка на бота, реєстрація користувача в БД
- Безкоштовний контент — доступний усім
- Платний контент — тільки для підписників (перевірка в БД)
- Кнопка «Оформити підписку» — заглушка LiqPay з інструкцією
- `/broadcast` — розсилка всім активним користувачам (адмін)
- `/stats` — статистика: всього / активних / платних (адмін)

## Структура

```
main.py          — точка входу, запуск polling
config.py        — читання .env (BOT_TOKEN, ADMIN_ID, DB_PATH)
database.py      — шар SQLite (aiosqlite)
content.py       — тексти уроків/постів
keyboards.py     — inline-клавіатури
handlers/
  user.py        — меню, контент, підписка
  admin.py       — розсилка + статистика
```

## Запуск

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# відредагуйте .env: вкажіть BOT_TOKEN і ADMIN_ID

python main.py
```

`BOT_TOKEN` — від [@BotFather](https://t.me/BotFather).
`ADMIN_ID` — ваш Telegram ID (дізнатись у [@userinfobot](https://t.me/userinfobot)),
можна кілька через кому: `ADMIN_ID=111,222`.

## Про оплату (важливо)

Кнопка оплати — **заглушка**. Кнопка «✅ Я оплатив(ла)» активує підписку
на 30 днів одразу, лише для демонстрації доступу до платного контенту.

⚠️ У бойовому боті активацію підписки треба робити **тільки** з перевіреного
server-callback від LiqPay (з перевіркою підпису `signature`), а не по
натисканню кнопки — інакше будь-хто відкриє платний контент без оплати.
Для інтеграції: генеруйте `data`/`signature` за
[документацією LiqPay](https://www.liqpay.ua/documentation/api) і викликайте
`database.set_paid(user_id, days)` у callback-обробнику оплати.
