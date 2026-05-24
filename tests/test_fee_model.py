import pytest
from decimal import Decimal

from src.fee_model import FeeModel


class TestFeeModel:
    """Test FeeModel class."""
    
    def test_fee_model_creation(self):
        """Test creating a fee model."""
        fee_model = FeeModel()
        
        assert fee_model.maker_fee == Decimal('-0.0001')
        assert fee_model.taker_fee == Decimal('0.0003')
    
    def test_custom_fees(self):
        """Test creating fee model with custom fees."""
        fee_model = FeeModel(
            maker_fee=Decimal('-0.0002'),
            taker_fee=Decimal('0.0005')
        )
        
        assert fee_model.maker_fee == Decimal('-0.0002')
        assert fee_model.taker_fee == Decimal('0.0005')
    
    def test_maker_fee_calculation(self):
        """Test calculating maker fee (rebate)."""
        fee_model = FeeModel(maker_fee=Decimal('-0.0001'))
        
        trade_value = Decimal('50000')  # $50,000
        fee = fee_model.calculate_maker_fee(trade_value)
        
        # -0.01% of 50,000 = -5.0 (rebate)
        assert fee == Decimal('-5.0')
    
    def test_taker_fee_calculation(self):
        """Test calculating taker fee."""
        fee_model = FeeModel(taker_fee=Decimal('0.0003'))
        
        trade_value = Decimal('50000')  # $50,000
        fee = fee_model.calculate_taker_fee(trade_value)
        
        # 0.03% of 50,000 = 15.0
        assert fee == Decimal('15.0')
    
    def test_calculate_fees(self):
        """Test comprehensive fee calculation."""
        fee_model = FeeModel()
        
        price = Decimal('50000')
        quantity = Decimal('1.5')
        
        fees = fee_model.calculate_fees(price, quantity)
        
        assert fees['trade_value'] == Decimal('75000')
        assert fees['maker_fee'] == Decimal('-7.5')
        assert fees['taker_fee'] == Decimal('22.5')
    
    def test_get_net_value_maker(self):
        """Test calculating net value for maker."""
        fee_model = FeeModel()
        
        price = Decimal('50000')
        quantity = Decimal('1.0')
        
        gross, net = fee_model.get_net_value(price, quantity, is_maker=True)
        
        # Maker gets rebate, so net > gross
        assert net > gross
        assert net == gross - fee_model.calculate_maker_fee(gross)
    
    def test_get_net_value_taker(self):
        """Test calculating net value for taker."""
        fee_model = FeeModel()
        
        price = Decimal('50000')
        quantity = Decimal('1.0')
        
        gross, net = fee_model.get_net_value(price, quantity, is_maker=False)
        
        # Taker pays fee, so net < gross
        assert net < gross
        assert net == gross - fee_model.calculate_taker_fee(gross)