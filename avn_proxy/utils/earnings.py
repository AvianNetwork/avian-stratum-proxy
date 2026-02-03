"""Mining earnings and revenue calculations for Avian (AVN)"""

import logging
from typing import Any, Dict, Optional

logger = logging.getLogger("EarningsCalc")

# Default block reward (in coins) - will be overridden by daemon values
# Avian block reward
AVN_BLOCK_REWARD = 25000.0  # Current block reward


class EarningsCalculator:
    """Calculate mining earnings and expected revenue for Avian"""

    @staticmethod
    def calculate_expected_blocks_per_day(
        hashrate_hs: float, network_difficulty: float
    ) -> float:
        """
        Calculate expected blocks per day.

        The formula is based on:
        - Average time between blocks = (difficulty * 2^32) / hashrate_hs
        - Blocks per second = hashrate_hs / (difficulty * 2^32)
        - Blocks per day = (blocks per second) * 86400

        Args:
            hashrate_hs: Your hashrate in H/s
            network_difficulty: Current network difficulty

        Returns:
            Expected number of blocks per day (float)
        """
        if hashrate_hs <= 0 or network_difficulty <= 0:
            return 0.0

        # 2^32 = 4294967296
        TWO_POW_32 = 4294967296

        # Blocks per second = hashrate / (difficulty * 2^32)
        blocks_per_second = hashrate_hs / (network_difficulty * TWO_POW_32)

        # Blocks per day
        blocks_per_day = blocks_per_second * 86400

        return blocks_per_day

    @staticmethod
    def calculate_daily_earnings(
        hashrate_hs: float,
        avn_difficulty: float,
        avn_price_btc: Optional[float] = None,
        avn_price_usd: Optional[float] = None,
        avn_block_reward: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Calculate estimated daily earnings for Avian mining.

        Args:
            hashrate_hs: Your total hashrate in H/s
            avn_difficulty: Current AVN network difficulty
            avn_price_btc: AVN price in BTC (optional)
            avn_price_usd: AVN price in USD (optional)
            avn_block_reward: AVN block reward in coins (fetched from daemon)

        Returns:
            Dictionary with earnings estimates
        """
        # Use provided block reward or default
        avn_reward = avn_block_reward if avn_block_reward else AVN_BLOCK_REWARD
        
        # Calculate expected blocks per day
        avn_blocks_per_day = EarningsCalculator.calculate_expected_blocks_per_day(
            hashrate_hs, avn_difficulty
        )

        # Total coins expected per day
        avn_coins_per_day = avn_blocks_per_day * avn_reward

        result = {
            "hashrate_hs": hashrate_hs,
            "avn_difficulty": avn_difficulty,
            "avn_block_reward": round(avn_reward, 8),
            "avn_blocks_per_day": round(avn_blocks_per_day, 6),
            "avn_coins_per_day": round(avn_coins_per_day, 8),
        }

        # Add BTC/USD values if prices available
        if avn_price_btc:
            avn_btc_per_day = avn_coins_per_day * avn_price_btc
            result["avn_btc_per_day"] = round(avn_btc_per_day, 8)

        if avn_price_usd:
            avn_usd_per_day = avn_coins_per_day * avn_price_usd
            result["avn_usd_per_day"] = round(avn_usd_per_day, 2)

        # Calculate weekly/monthly estimates
        result["avn_coins_per_week"] = round(avn_coins_per_day * 7, 8)
        result["avn_coins_per_month"] = round(avn_coins_per_day * 30, 8)

        if avn_price_usd:
            result["avn_usd_per_week"] = round(avn_coins_per_day * avn_price_usd * 7, 2)
            result["avn_usd_per_month"] = round(avn_coins_per_day * avn_price_usd * 30, 2)

        return result

    @staticmethod
    def format_earnings_display(earnings_data: Dict[str, Any]) -> str:
        """
        Format earnings data for display.

        Args:
            earnings_data: Dictionary from calculate_daily_earnings()

        Returns:
            Formatted string for display
        """
        lines = ["Mining: Avian (AVN) - Dual Algorithm"]
        lines.append(f"Hashrate: {earnings_data['hashrate_hs']:.2f} H/s")
        lines.append("")
        lines.append("Expected Daily Earnings:")
        lines.append(f"  AVN: {earnings_data['avn_coins_per_day']:.8f} coins")
        
        if "avn_usd_per_day" in earnings_data:
            lines.append(f"  Value: ${earnings_data['avn_usd_per_day']:.2f} USD")

        return "\n".join(lines)
