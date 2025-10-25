"""
Bot command and message handlers
"""

from aiogram import Router, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import select

from src.database import async_session_maker, User, Balance
from src.games import play_roulette
from src.wallet import format_balance
from decimal import Decimal

router = Router()


async def ensure_user(user_id: int, username: str = None) -> None:
    """Ensure user exists in database"""
    async with async_session_maker() as session:
        result = await session.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        
        if not user:
            user = User(id=user_id, username=username)
            session.add(user)
            
            balance = Balance(user_id=user_id, available=Decimal("0"), locked=Decimal("0"))
            session.add(balance)
            
            await session.commit()


@router.message(CommandStart())
async def cmd_start(message: Message):
    """Handle /start command"""
    await ensure_user(message.from_user.id, message.from_user.username)
    
    await message.answer(
        f"🎰 <b>Добро пожаловать в TON Casino!</b>\n\n"
        f"Я помогу вам играть в казино на блокчейне TON.\n\n"
        f"<b>Доступные команды:</b>\n"
        f"/balance - Проверить баланс\n"
        f"/deposit - Пополнить счёт\n"
        f"/play - Играть\n"
        f"/withdraw - Вывести средства\n"
        f"/history - История ставок\n"
        f"/help - Справка\n\n"
        f"⚠️ <i>Это тестовая версия (testnet)</i>"
    )


@router.message(Command("help"))
async def cmd_help(message: Message):
    """Handle /help command"""
    await message.answer(
        "<b>📚 Справка</b>\n\n"
        "<b>Игры:</b>\n"
        "🎲 Рулетка - ставьте на число (0-36) или цвет (красный/чёрный)\n\n"
        "<b>Как играть:</b>\n"
        "1. Пополните баланс через /deposit\n"
        "2. Выберите игру через /play\n"
        "3. Сделайте ставку\n"
        "4. Получите выигрыш!\n\n"
        "<b>Безопасность:</b>\n"
        "✅ Provably Fair - все результаты можно проверить\n"
        "✅ Средства в смарт-контракте\n"
        "✅ Прозрачные правила"
    )


@router.message(Command("balance"))
async def cmd_balance(message: Message):
    """Handle /balance command"""
    await ensure_user(message.from_user.id, message.from_user.username)
    
    async with async_session_maker() as session:
        result = await session.execute(
            select(Balance).where(Balance.user_id == message.from_user.id)
        )
        balance = result.scalar_one_or_none()
        
        if not balance:
            balance = Balance(user_id=message.from_user.id)
            session.add(balance)
            await session.commit()
        
        await message.answer(
            f"💰 <b>Ваш баланс:</b>\n\n"
            f"Доступно: <code>{format_balance(balance.available)} TON</code>\n"
            f"Заблокировано: <code>{format_balance(balance.locked)} TON</code>\n"
            f"Всего: <code>{format_balance(balance.available + balance.locked)} TON</code>"
        )


@router.message(Command("deposit"))
async def cmd_deposit(message: Message):
    """Handle /deposit command"""
    await ensure_user(message.from_user.id, message.from_user.username)
    
    # TODO: Generate unique deposit address or show QR code
    deposit_address = "EQD... (your deposit address)"
    
    await message.answer(
        f"💳 <b>Пополнение баланса</b>\n\n"
        f"Отправьте TON на адрес:\n"
        f"<code>{deposit_address}</code>\n\n"
        f"⚠️ Минимальная сумма: 0.1 TON\n"
        f"⏱ Зачисление: ~1 минута\n\n"
        f"<i>Для testnet используйте тестовые TON из крана</i>"
    )


@router.message(Command("play"))
async def cmd_play(message: Message):
    """Handle /play command - show game menu"""
    await ensure_user(message.from_user.id, message.from_user.username)
    
    builder = InlineKeyboardBuilder()
    builder.button(text="🎲 Рулетка", callback_data="game:roulette")
    builder.button(text="🎰 Слоты (скоро)", callback_data="game:slots")
    builder.adjust(1)
    
    await message.answer(
        "<b>🎮 Выберите игру:</b>",
        reply_markup=builder.as_markup()
    )


@router.callback_query(F.data == "game:roulette")
async def game_roulette_menu(callback: CallbackQuery):
    """Show roulette betting menu"""
    builder = InlineKeyboardBuilder()
    builder.button(text="🔴 Красное (x2)", callback_data="roulette:red")
    builder.button(text="⚫ Чёрное (x2)", callback_data="roulette:black")
    builder.button(text="🔢 Число 0-36 (x36)", callback_data="roulette:number")
    builder.adjust(1)
    
    await callback.message.edit_text(
        "<b>🎲 Рулетка</b>\n\n"
        "Выберите тип ставки:\n"
        "• Цвет (красное/чёрное) - x2\n"
        "• Число (0-36) - x36\n\n"
        "Минимальная ставка: 0.1 TON",
        reply_markup=builder.as_markup()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("roulette:"))
async def roulette_bet(callback: CallbackQuery):
    """Handle roulette bet"""
    bet_type = callback.data.split(":")[1]
    
    if bet_type == "number":
        await callback.message.edit_text(
            "Введите команду в формате:\n"
            "<code>/bet число ставка</code>\n\n"
            "Например: <code>/bet 7 0.5</code>"
        )
    else:
        await callback.message.edit_text(
            f"Введите команду:\n"
            f"<code>/bet {bet_type} ставка</code>\n\n"
            f"Например: <code>/bet {bet_type} 1.0</code>"
        )
    await callback.answer()


@router.message(Command("bet"))
async def cmd_bet(message: Message):
    """Handle /bet command"""
    await ensure_user(message.from_user.id, message.from_user.username)
    
    try:
        args = message.text.split()[1:]
        if len(args) < 2:
            await message.answer("❌ Используйте: /bet <тип> <сумма>")
            return
        
        choice = args[0]
        stake = Decimal(args[1])
        
        result = await play_roulette(message.from_user.id, choice, stake)
        
        if result["success"]:
            outcome = result["outcome"]
            profit = result["payout"] - stake if result["payout"] else -stake
            
            await message.answer(
                f"🎲 <b>Результат рулетки:</b>\n\n"
                f"Выпало: <b>{outcome['number']}</b> {outcome['color']}\n"
                f"Ваша ставка: {choice} - {format_balance(stake)} TON\n"
                f"Результат: <b>{result['result']}</b>\n"
                f"{'Выигрыш' if profit > 0 else 'Проигрыш'}: "
                f"<code>{format_balance(abs(profit))} TON</code>\n\n"
                f"Новый баланс: {format_balance(result['new_balance'])} TON"
            )
        else:
            await message.answer(f"❌ {result['error']}")
    
    except (ValueError, IndexError):
        await message.answer("❌ Неверный формат. Используйте: /bet <тип> <сумма>")


@router.message(Command("history"))
async def cmd_history(message: Message):
    """Handle /history command"""
    await ensure_user(message.from_user.id, message.from_user.username)
    
    async with async_session_maker() as session:
        from src.database import Bet
        result = await session.execute(
            select(Bet)
            .where(Bet.user_id == message.from_user.id)
            .order_by(Bet.created_at.desc())
            .limit(10)
        )
        bets = result.scalars().all()
        
        if not bets:
            await message.answer("📊 История ставок пуста")
            return
        
        text = "<b>📊 Последние 10 ставок:</b>\n\n"
        for bet in bets:
            emoji = "✅" if bet.result == "win" else "❌"
            text += (
                f"{emoji} {bet.game} - {format_balance(bet.stake)} TON\n"
                f"   Результат: {bet.result}\n"
                f"   {bet.created_at.strftime('%Y-%m-%d %H:%M')}\n\n"
            )
        
        await message.answer(text)


@router.message(Command("withdraw"))
async def cmd_withdraw(message: Message):
    """Handle /withdraw command"""
    await message.answer(
        "💸 <b>Вывод средств</b>\n\n"
        "Используйте формат:\n"
        "<code>/withdraw адрес сумма</code>\n\n"
        "Например:\n"
        "<code>/withdraw EQD... 5.0</code>\n\n"
        "⚠️ Минимальная сумма: 0.5 TON\n"
        "⏱ Обработка: до 5 минут"
    )


def register_handlers(dp):
    """Register all handlers"""
    dp.include_router(router)
