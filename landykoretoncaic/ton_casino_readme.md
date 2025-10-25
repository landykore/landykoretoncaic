# 🎰 TG TON Casino Bot - MVP

Минимально рабочий прототип Telegram-бота для TON-казино с provably fair механикой.

## 📋 Что реализовано в MVP

✅ **Основной функционал:**
- Регистрация пользователей через Telegram
- Система балансов (available/locked)
- Игра "Рулетка" с provably fair
- История ставок
- Rate limiting для защиты от спама
- Структурированное логирование

✅ **База данных:**
- Пользователи и балансы
- Ставки и транзакции
- SQLite для простоты (легко заменить на PostgreSQL)

⚠️ **Что НЕ реализовано (для production):**
- Реальная интеграция с TON blockchain
- Депозиты/выводы (заглушки)
- Смарт-контракты
- KYC/AML проверки
- Админ-панель

## 🚀 Быстрый старт

### 1. Установка зависимостей

```bash
# Клонируйте репозиторий
git clone https://github.com/landykore/landykoretoncaic.git
cd landykoretoncaic

# Создайте виртуальное окружение
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate  # Windows

# Установите зависимости
pip install -r requirements.txt
```

### 2. Настройка

```bash
# Скопируйте example конфигурации
cp .env.example .env

# Отредактируйте .env файл
nano .env
```

**Обязательно укажите:**
- `BOT_TOKEN` - получите у [@BotFather](https://t.me/BotFather)
- `ADMIN_IDS` - ваш Telegram ID (получите у [@userinfobot](https://t.me/userinfobot))

### 3. Запуск

```bash
# Запустите бота
python main.py
```

При первом запуске автоматически создастся файл `casino.db` с таблицами.

## 📁 Структура проекта

```
landykoretoncaic/
├── main.py                 # Точка входа
├── requirements.txt        # Зависимости
├── .env.example           # Пример конфигурации
├── README.md              # Документация
├── src/
│   ├── __init__.py
│   ├── config.py          # Настройки из .env
│   ├── database.py        # Модели БД (SQLAlchemy)
│   ├── handlers.py        # Обработчики команд бота
│   ├── games.py           # Игровая логика
│   ├── wallet.py          # Интеграция с TON (заглушка)
│   └── middleware.py      # Rate limiting
└── casino.db              # SQLite база (создаётся автоматически)
```

## 🎮 Команды бота

| Команда | Описание |
|---------|----------|
| `/start` | Регистрация и приветствие |
| `/help` | Справка по боту |
| `/balance` | Проверить баланс |
| `/deposit` | Инструкция по пополнению |
| `/play` | Выбрать игру |
| `/bet <тип> <сумма>` | Сделать ставку |
| `/history` | История последних 10 ставок |
| `/withdraw` | Инструкция по выводу |

## 🎲 Как играть в рулетку

1. Выберите тип ставки:
   - **Цвет:** `/bet red 1.0` или `/bet black 1.0` (выплата x2)
   - **Число:** `/bet 7 0.5` (выплата x36)

2. Результат вычисляется по формуле:
   ```
   seed = SHA256(SERVER_SEED + bet_id)
   number = seed mod 37
   ```

3. Все результаты можно проверить - seed публикуется в истории ставок.

## ⚙️ Настройка параметров

В `.env` можно изменить:

```bash
# Минимальная/максимальная ставка
MIN_BET=0.1
MAX_BET=100.0

# Комиссия казино (2% = 0.02)
HOUSE_EDGE=0.02

# Rate limiting (5 сообщений за 10 секунд)
RATE_LIMIT_MESSAGES=5
RATE_LIMIT_SECONDS=10
```

## 🗄️ Миграция на PostgreSQL

Для production рекомендуется PostgreSQL:

```bash
# Установите драйвер
pip install asyncpg

# Измените DATABASE_URL в .env
DATABASE_URL=postgresql+asyncpg://user:password@localhost/casino
```

## 🔐 Безопасность (ВАЖНО!)

⚠️ **Перед production:**

1. **Измените `SERVER_SEED`** на случайную строку:
   ```bash
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

2. **Не храните приватные ключи в коде** - используйте Vault/KMS

3. **Включите HTTPS** для всех API

4. **Настройте мониторинг** (Sentry, Prometheus)

5. **Проведите аудит** смарт-контрактов

## 📊 Мониторинг

Посмотреть статистику БД:

```bash
# Подключитесь к SQLite
sqlite3 casino.db

# Примеры запросов
SELECT COUNT(*) FROM users;
SELECT game, COUNT(*), SUM(stake) FROM bets GROUP BY game;
SELECT result, COUNT(*) FROM bets GROUP BY result;
```

## 🐛 Устранение проблем

**Бот не отвечает:**
- Проверьте `BOT_TOKEN` в `.env`
- Убедитесь, что бот запущен: `/start` в чате с ботом
- Проверьте логи: они выводятся в консоль

**Ошибка базы данных:**
- Удалите `casino.db` и перезапустите бота
- Проверьте права на запись в директорию

**Rate limit срабатывает:**
- Увеличьте `RATE_LIMIT_MESSAGES` в `.env`
- Перезапустите бота

## 📝 TODO для production версии

### Критично:
- [ ] Интеграция с TON SDK (реальные транзакции)
- [ ] Смарт-контракты для escrow
- [ ] Автоматический мониторинг депозитов
- [ ] Обработка выводов с подписью транзакций
- [ ] Хранение ключей в Vault/HSM

### Важно:
- [ ] Админ-панель (React + API)
- [ ] KYC/AML проверки
- [ ] Расширенный антифрод
- [ ] Batch withdraw для экономии газа
- [ ] Мультиподпись для крупных транзакций

### Желательно:
- [ ] Больше игр (слоты, блекджек)
- [ ] Реферальная система
- [ ] Бонусы и промокоды
- [ ] Лимиты ответственной игры
- [ ] Мобильное веб-приложение

## 🔗 Полезные ссылки

- [Документация aiogram](https://docs.aiogram.dev/)
- [TON Documentation](https://docs.ton.org/)
- [SQLAlchemy](https://docs.sqlalchemy.org/)
- [Provably Fair Guide](https://en.wikipedia.org/wiki/Provably_fair_algorithm)

## 📄 Лицензия

MIT License - используйте свободно, но на свой риск.

⚠️ **Внимание:** Азартные игры регулируются законодательством. Перед запуском проконсультируйтесь с юристом!

## 💬 Поддержка

Если нашли баг или есть предложения - создайте Issue в GitHub.

---

**Разработано на основе архитектуры из чата с опытным разработчиком Telegram/TON продуктов.**
