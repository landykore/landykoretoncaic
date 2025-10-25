"""
Game logic module - implements provably fair games
"""

import hashlib
import secrets
from decimal import Decimal
from datetime import datetime
from sqlalchemy import select, update

from src.database import async_session_maker, Balance, Bet, BetResult
from src.config import settings


def generate_game_seed(bet_id: int, server_seed: str) -> str:
    """Generate deterministic game seed"""
    combined = f"{server_seed}:{bet_id}"
    return hashlib.sha256(combined.encode()).hexdigest()


def roulette_result(seed: str) -> dict:
    """Generate roulette result from seed"""
    # Convert seed to number 0-36
    number = int(seed[:8], 16) % 37
    
    # Determine color
    red_numbers = {1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36}
    
    if number == 0:
        color = "🟢"
        color_name = "green"
    elif number in red_numbers:
        color = "🔴"
        color_name = "red"
    else:
        color = "⚫"
        color_name = "black"
    
    return {
        "number": number,
        "color": color,
        "color_name": color_name,
        "seed": seed
    }


async def check_bet_win(choice: str, outcome: dict) -> tuple[bool, Decimal]:
    """Check if bet wins and calculate payout multiplier"""
    choice = choice.lower()
    
    # Color bets
    if choice in ["red", "black"]:
        if outcome["color_name"] == choice:
            return True, Decimal("2.0")
        return False, Decimal("0")
    
    # Number bet
    try:
        bet_number = int(choice)
        if 0 <= bet_number <= 36:
            if outcome["number"] == bet_number:
                return True, Decimal("36.0")
            return False, Decimal("0")
    except ValueError:
        pass
    
    return False, Decimal("0")


async def play_roulette(user_id: int, choice: str, stake: Decimal) -> dict:
    """
    Play roulette game
    Returns dict with result
    """
    
    # Validate stake
    if stake < Decimal(str(settings.MIN_BET)):
        return {"success": False, "error": f"Минимальная ставка: {settings.MIN_BET} TON"}
    
    if stake > Decimal(str(settings.MAX_BET)):
        return {"success": False, "error": f"Максимальная ставка: {settings.MAX_BET} TON"}
    
    async with async_session_maker() as session:
        # Get balance
        result = await session.execute(
            select(Balance).where(Balance.user_id == user_id)
        )
        balance = result.scalar_one_or_none()
        
        if not balance or balance.available < stake:
            return {"success": False, "error": "Недостаточно средств"}
        
        # Create bet record
        bet = Bet(
            user_id=user_id,
            game="roulette",
            params={"choice": choice},
            stake=stake,
            result=BetResult.PENDING
        )
        session.add(bet)
        await session.flush()
        
        # Generate result
        seed = generate_game_seed(bet.id, settings.SERVER_SEED)
        outcome = roulette_result(seed)
        
        # Check win
        is_win, multiplier = await check_bet_win(choice, outcome)
        
        # Calculate payout (apply house edge)
        if is_win:
            gross_payout = stake * multiplier
            house_fee = gross_payout * Decimal(str(settings.HOUSE_EDGE))
            net_payout = gross_payout - house_fee
            bet.result = BetResult.WIN
            bet.payout = net_payout
        else:
            net_payout = Decimal("0")
            bet.result = BetResult.LOSE
            bet.payout = Decimal("0")
        
        bet.outcome = outcome
        bet.resolved_at = datetime.utcnow()
        
        # Update balance
        balance.available -= stake
        if is_win:
            balance.available += net_payout
        
        await session.commit()
        
        return {
            "success": True,
            "result": bet.result.value,
            "outcome": outcome,
            "payout": net_payout,
            "new_balance": balance.available,
            "seed": seed
        }


async def get_user_stats(user_id: int) -> dict:
    """Get user game statistics"""
    async with async_session_maker() as session:
        result = await session.execute(
            select(Bet).where(Bet.user_id == user_id)
        )
        bets = result.scalars().all()
        
        total_bets = len(bets)
        total_wagered = sum(bet.stake for bet in bets)
        total_won = sum(bet.payout or 0 for bet in bets if bet.result == BetResult.WIN)
        wins = len([b for b in bets if b.result == BetResult.WIN])
        
        return {
            "total_bets": total_bets,
            "total_wagered": total_wagered,
            "total_won": total_won,
            "wins": wins,
            "win_rate": (wins / total_bets * 100) if total_bets > 0 else 0
        }
