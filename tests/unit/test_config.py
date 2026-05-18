from engine.config import Settings


def test_settings_defaults_have_sane_values():
    s = Settings()
    assert s.commission_pct == 0.15
    assert s.slippage_bps == 5
    assert s.initial_capital == 1_000_000
    assert s.risk_free_rate == 0.0
    assert s.annualization_days == 252
    assert s.max_grid_combos == 50_000
    assert s.max_strategy_parameters == 4
