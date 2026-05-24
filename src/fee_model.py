"""
Fee Model - Maker-Taker Fee Structure Implementation
"""

from decimal import Decimal
from typing import Dict, Tuple
import logging

logger = logging.getLogger(__name__)


class FeeModel:
    """
    Professional maker-taker fee model.
    
    Makers (liquidity providers) receive rebates.
    Takers (liquidity removers) pay fees.
    """
    
    def __init__(
        self,
        maker_fee: Decimal = Decimal('-0.0001'),  # -0.01% rebate
        taker_fee: Decimal = Decimal('0.0003')    # 0.03% fee
    ):
        self.maker_fee = maker_fee
        self.taker_fee = taker_fee
        
        logger.info(f"Fee model initialized: maker={maker_fee*100}%, taker={taker_fee*100}%")
    
    def calculate_maker_fee(self, trade_value: Decimal) -> Decimal:
        """Calculate maker fee (typically negative = rebate)."""
        return trade_value * self.maker_fee
    
    def calculate_taker_fee(self, trade_value: Decimal) -> Decimal:
        """Calculate taker fee (positive).""" 
        return trade_value * self.taker_fee
    
    def calculate_fees(self, price: Decimal, quantity: Decimal) -> Dict[str, Decimal]:
        """Calculate comprehensive fee breakdown."""
        trade_value = price * quantity
        
        return {
            "trade_value": trade_value,
            "maker_fee": self.calculate_maker_fee(trade_value),
            "taker_fee": self.calculate_taker_fee(trade_value),
            "maker_fee_rate": self.maker_fee,
            "taker_fee_rate": self.taker_fee
        }

    def get_net_value(self, price: Decimal, quantity: Decimal, is_maker: bool = True) -> tuple:
        """
        Calculate gross and net value after fees.
        
        Returns:
            tuple: (gross_value, net_value)
        """
        gross_value = price * quantity
        
        if is_maker:
            fee = self.calculate_maker_fee(gross_value)
        else:
            fee = self.calculate_taker_fee(gross_value)
        
        net_value = gross_value - fee
        return (gross_value, net_value)
