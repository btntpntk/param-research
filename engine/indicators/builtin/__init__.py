from engine.indicators.api import IndicatorRegistry
from engine.indicators.builtin import momentum, moving_average, volatility, volume


def register_all_builtins(reg: IndicatorRegistry) -> None:
    moving_average.register_all(reg)
    momentum.register_all(reg)
    volatility.register_all(reg)
    volume.register_all(reg)
