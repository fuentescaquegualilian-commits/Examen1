from app.core.config import settings


def calculate_commission(amount: float) -> tuple[float, float]:
    commission = round(amount * (settings.PLATFORM_COMMISSION_PERCENT / 100), 2)
    net = round(amount - commission, 2)
    return commission, net
