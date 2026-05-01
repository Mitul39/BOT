#!/usr/bin/env python3
"""
CLI Entry Point
~~~~~~~~~~~~~~~
Provides two modes of interaction:

1. **Direct command mode** – single order via CLI flags::

       python cli.py order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

2. **Interactive mode** – guided, menu-driven session::

       python cli.py interactive

Uses Typer for argument parsing and Rich for beautiful terminal output.
"""

import os
import sys
from typing import Optional

# ---------------------------------------------------------------------------
# Fix Windows legacy console encoding (cp1252 → UTF-8)
# ---------------------------------------------------------------------------
if sys.platform == "win32":
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError):
        pass  # Non-standard stream (e.g. piped / redirected)

import typer
from dotenv import load_dotenv
from rich import print as rprint
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, FloatPrompt, Confirm
from rich.table import Table

from bot.client import BinanceFuturesClient, BinanceAPIError
from bot.logging_config import setup_logging
from bot.orders import place_market_order, place_limit_order, place_stop_limit_order
from bot.validators import validate_all, VALID_SIDES, VALID_ORDER_TYPES

# ---------------------------------------------------------------------------
# Setup
# ---------------------------------------------------------------------------
load_dotenv()  # Load .env from project root

app = typer.Typer(
    name="trading-bot",
    help="🤖 Binance Futures Testnet Trading Bot — place MARKET, LIMIT & STOP-LIMIT orders.",
    add_completion=False,
)
console = Console()


def _get_client() -> BinanceFuturesClient:
    """Instantiate the Binance client from environment variables."""
    api_key = os.getenv("BINANCE_TESTNET_API_KEY", "")
    api_secret = os.getenv("BINANCE_TESTNET_API_SECRET", "")
    if not api_key or not api_secret:
        console.print(
            Panel(
                "[bold red]API credentials not found![/]\n\n"
                "Please set the following environment variables\n"
                "(or create a [cyan].env[/] file from [cyan].env.example[/]):\n\n"
                "  • BINANCE_TESTNET_API_KEY\n"
                "  • BINANCE_TESTNET_API_SECRET",
                title="⚠️  Configuration Error",
                border_style="red",
            )
        )
        raise typer.Exit(code=1)
    return BinanceFuturesClient(api_key, api_secret)


# ---------------------------------------------------------------------------
# Display helpers
# ---------------------------------------------------------------------------
def _show_request_summary(params: dict) -> None:
    """Print a Rich panel summarising the order request."""
    table = Table(show_header=False, box=None, padding=(0, 2))
    table.add_column(style="bold cyan", width=14)
    table.add_column()

    table.add_row("Symbol", params["symbol"])
    table.add_row("Side", f"[green]{params['side']}[/]" if params["side"] == "BUY" else f"[red]{params['side']}[/]")
    table.add_row("Type", params["order_type"])
    table.add_row("Quantity", str(params["quantity"]))
    if params.get("price") is not None:
        table.add_row("Price", str(params["price"]))
    if params.get("stop_price") is not None:
        table.add_row("Stop Price", str(params["stop_price"]))

    console.print(Panel(table, title="📋 Order Request", border_style="cyan"))


def _show_response(result: dict, success: bool = True) -> None:
    """Print a Rich panel with the order response details."""
    if success:
        table = Table(show_header=False, box=None, padding=(0, 2))
        table.add_column(style="bold green", width=14)
        table.add_column()

        table.add_row("Order ID", str(result.get("orderId", "—")))
        table.add_row("Status", str(result.get("status", "—")))
        table.add_row("Symbol", str(result.get("symbol", "—")))
        table.add_row("Side", str(result.get("side", "—")))
        table.add_row("Type", str(result.get("type", "—")))
        table.add_row("Orig Qty", str(result.get("origQty", "—")))
        table.add_row("Executed Qty", str(result.get("executedQty", "—")))
        table.add_row("Avg Price", str(result.get("avgPrice", "—")))
        if result.get("price") and result["price"] != "0":
            table.add_row("Limit Price", str(result["price"]))
        if result.get("stopPrice") and result["stopPrice"] != "0":
            table.add_row("Stop Price", str(result["stopPrice"]))

        console.print()
        console.print(Panel(table, title="✅ Order Placed Successfully", border_style="green"))
    else:
        console.print()
        console.print(Panel(
            f"[bold red]{result}[/]",
            title="❌ Order Failed",
            border_style="red",
        ))


# ---------------------------------------------------------------------------
# CLI commands
# ---------------------------------------------------------------------------
@app.command()
def order(
    symbol: str = typer.Option(..., "--symbol", "-s", help="Trading pair, e.g. BTCUSDT"),
    side: str = typer.Option(..., "--side", "-S", help="BUY or SELL"),
    order_type: str = typer.Option(..., "--type", "-t", help="MARKET, LIMIT, or STOP_LIMIT"),
    quantity: float = typer.Option(..., "--quantity", "-q", help="Order quantity"),
    price: Optional[float] = typer.Option(None, "--price", "-p", help="Limit price (required for LIMIT/STOP_LIMIT)"),
    stop_price: Optional[float] = typer.Option(None, "--stop-price", "-sp", help="Stop/trigger price (required for STOP_LIMIT)"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable DEBUG output on console"),
):
    """Place a single order on Binance Futures Testnet."""
    setup_logging(verbose=verbose)

    # --- Validate ---
    try:
        params = validate_all(symbol, side, order_type, quantity, price, stop_price)
    except ValueError as e:
        console.print(f"[bold red]Validation error:[/] {e}")
        raise typer.Exit(code=1)

    _show_request_summary(params)

    # --- Place order ---
    client = _get_client()
    try:
        if params["order_type"] == "MARKET":
            result = place_market_order(client, params["symbol"], params["side"], params["quantity"])
        elif params["order_type"] == "LIMIT":
            result = place_limit_order(client, params["symbol"], params["side"], params["quantity"], params["price"])
        elif params["order_type"] == "STOP_LIMIT":
            result = place_stop_limit_order(
                client, params["symbol"], params["side"],
                params["quantity"], params["price"], params["stop_price"],
            )
        else:
            console.print(f"[bold red]Unsupported order type: {params['order_type']}[/]")
            raise typer.Exit(code=1)

        _show_response(result, success=True)

    except BinanceAPIError as e:
        _show_response(str(e), success=False)
        raise typer.Exit(code=1)
    except Exception as e:
        _show_response(f"Unexpected error: {e}", success=False)
        raise typer.Exit(code=1)


@app.command()
def interactive(
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable DEBUG output"),
):
    """Launch an interactive, menu-driven trading session."""
    setup_logging(verbose=verbose)
    client = _get_client()

    console.print()
    console.print(
        Panel(
            "[bold]Binance Futures Testnet Trading Bot[/]\n"
            "Place MARKET, LIMIT, and STOP-LIMIT orders interactively.\n"
            "Type [cyan]quit[/] at any prompt to exit.",
            title="🤖 Interactive Mode",
            border_style="bright_blue",
        )
    )

    while True:
        console.print()
        console.rule("[bold bright_blue]New Order[/]")

        # --- Symbol ---
        symbol = Prompt.ask("[cyan]Symbol[/] (e.g. BTCUSDT)")
        if symbol.lower() == "quit":
            break

        # --- Side ---
        side = Prompt.ask("[cyan]Side[/]", choices=["BUY", "SELL", "quit"])
        if side.lower() == "quit":
            break

        # --- Order type ---
        ot = Prompt.ask("[cyan]Order type[/]", choices=["MARKET", "LIMIT", "STOP_LIMIT", "quit"])
        if ot.lower() == "quit":
            break

        # --- Quantity ---
        try:
            quantity = FloatPrompt.ask("[cyan]Quantity[/]")
        except Exception:
            console.print("[red]Invalid quantity.[/]")
            continue

        # --- Price (for LIMIT / STOP_LIMIT) ---
        price = None
        stop_price_val = None
        if ot in ("LIMIT", "STOP_LIMIT"):
            try:
                price = FloatPrompt.ask("[cyan]Price[/] (limit price)")
            except Exception:
                console.print("[red]Invalid price.[/]")
                continue

        if ot == "STOP_LIMIT":
            try:
                stop_price_val = FloatPrompt.ask("[cyan]Stop price[/] (trigger price)")
            except Exception:
                console.print("[red]Invalid stop price.[/]")
                continue

        # --- Validate ---
        try:
            params = validate_all(symbol, side, ot, quantity, price, stop_price_val)
        except ValueError as e:
            console.print(f"[bold red]Validation error:[/] {e}")
            continue

        _show_request_summary(params)

        # --- Confirm ---
        if not Confirm.ask("Submit this order?", default=True):
            console.print("[yellow]Order cancelled.[/]")
            continue

        # --- Execute ---
        try:
            if params["order_type"] == "MARKET":
                result = place_market_order(client, params["symbol"], params["side"], params["quantity"])
            elif params["order_type"] == "LIMIT":
                result = place_limit_order(client, params["symbol"], params["side"], params["quantity"], params["price"])
            elif params["order_type"] == "STOP_LIMIT":
                result = place_stop_limit_order(
                    client, params["symbol"], params["side"],
                    params["quantity"], params["price"], params["stop_price"],
                )
            _show_response(result, success=True)
        except BinanceAPIError as e:
            _show_response(str(e), success=False)
        except Exception as e:
            _show_response(f"Unexpected error: {e}", success=False)

        # --- Another order? ---
        if not Confirm.ask("\nPlace another order?", default=True):
            break

    console.print("\n[bold bright_blue]Goodbye! 👋[/]\n")


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    app()
