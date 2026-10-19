"""Lógica de optimización Markowitz (Monte Carlo).

Es la misma lógica del notebook `markowitz_monte_carlo.ipynb`, pero vectorizada
con NumPy para que corra rápido dentro de la app web:
- precios escalados a 1 en la fecha inicial
- retorno esperado anual = media de rendimientos diarios * 252
- volatilidad anual = sqrt(w' * Cov * 252 * w)
- Sharpe = (retorno - rf) / volatilidad
- valor final = inversión * sum(w_i * precio_final_i / precio_inicial_i)
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

TRADING_DAYS = 252


@dataclass
class SimulationResult:
    tickers: list[str]
    weights: np.ndarray          # (sims, n)
    returns: np.ndarray          # retorno anual esperado por simulación
    volatility: np.ndarray       # volatilidad anual por simulación
    sharpe: np.ndarray           # Sharpe por simulación
    final_value: np.ndarray      # valor final en dólares por simulación
    roi: np.ndarray              # retorno sobre la inversión (%) por simulación
    initial_investment: float
    start_date: pd.Timestamp
    end_date: pd.Timestamp

    @property
    def best(self) -> int:
        return int(np.argmax(self.sharpe))

    def summary_frame(self) -> pd.DataFrame:
        return pd.DataFrame(
            {
                "Volatilidad": self.volatility,
                "Retorno": self.returns,
                "Sharpe": self.sharpe,
            }
        )

    def best_weights_frame(self) -> pd.DataFrame:
        w = self.weights[self.best]
        return pd.DataFrame(
            {
                "Activo": self.tickers,
                "Peso": w,
                "Monto ($)": w * self.initial_investment,
            }
        ).sort_values("Peso", ascending=False, ignore_index=True)


def clean_prices(prices: pd.DataFrame) -> pd.DataFrame:
    """Quita columnas vacías y filas incompletas para que todos los activos
    arranquen y terminen en la misma fecha."""
    prices = prices.dropna(axis=1, how="all").dropna(axis=0, how="any")
    prices = prices.loc[:, (prices > 0).all()]
    return prices.sort_index()


def run_monte_carlo(
    prices: pd.DataFrame,
    initial_investment: float = 10_000,
    sims: int = 5_000,
    risk_free: float = 0.03,
    seed: int | None = 42,
) -> SimulationResult:
    prices = clean_prices(prices)
    if prices.shape[1] < 2:
        raise ValueError("Se necesitan al menos 2 activos con datos.")
    if len(prices) < 30:
        raise ValueError("Muy pocos días de datos para el periodo elegido.")

    tickers = list(prices.columns)
    n = len(tickers)

    daily = prices.pct_change().dropna()
    mu = daily.mean().to_numpy() * TRADING_DAYS
    cov = daily.cov().to_numpy() * TRADING_DAYS
    growth = (prices.iloc[-1] / prices.iloc[0]).to_numpy()

    rng = np.random.default_rng(seed)
    w = rng.random((sims, n))
    w = w / w.sum(axis=1, keepdims=True)

    exp_ret = w @ mu
    vol = np.sqrt(np.einsum("ij,jk,ik->i", w, cov, w))
    sharpe = (exp_ret - risk_free) / vol
    final_value = initial_investment * (w @ growth)
    roi = (final_value / initial_investment - 1) * 100

    return SimulationResult(
        tickers=tickers,
        weights=w,
        returns=exp_ret,
        volatility=vol,
        sharpe=sharpe,
        final_value=final_value,
        roi=roi,
        initial_investment=initial_investment,
        start_date=prices.index[0],
        end_date=prices.index[-1],
    )


def portfolio_path(prices: pd.DataFrame, weights: np.ndarray, initial_investment: float) -> pd.Series:
    """Valor diario del portafolio (igual que `asset_allocation` del notebook)."""
    prices = clean_prices(prices)
    scaled = prices / prices.iloc[0]
    return (scaled * weights * initial_investment).sum(axis=1)
