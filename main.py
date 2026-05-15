#!/usr/bin/env python3
"""
PromoFinder — Encontre as melhores promoções de qualquer produto.

Busca produtos no Mercado Livre, filtra por vendedores bem avaliados,
ordena por melhor custo-benefício e rastreia o histórico de preços.
"""

from __future__ import annotations

import sys
import os

os.environ.setdefault("PYTHONIOENCODING", "utf-8")
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from rich.console import Console
from rich.prompt import Prompt, IntPrompt
from rich.panel import Panel

from searcher import search_products
from database import save_price, get_price_history, get_price_history_by_title
from display import display_results, display_product_detail, display_price_history, format_price

console = Console(force_terminal=True)


def show_banner():
    banner = """
[bold cyan]╔═══════════════════════════════════════════════════╗
║              PROMO FINDER                         ║
║       Encontre as melhores promocoes online       ║
╚═══════════════════════════════════════════════════╝[/bold cyan]

[dim]Fontes: Zoom.com.br | Buscape | Mercado Livre
Filtra vendedores com avaliacao 4.0+
Rastreia historico de precos automaticamente[/dim]
"""
    console.print(banner)


def handle_search(query: str):
    with console.status(f"[bold cyan]Buscando promoções para '{query}'...[/bold cyan]", spinner="dots"):
        products = search_products(query, limit=50, min_rating=4.0)

    for p in products:
        save_price(p.id, p.title, p.price, p.seller_name, p.source)

    display_results(products, query)

    if not products:
        return

    while True:
        console.print("[dim]Digite o número do produto para ver detalhes, ou 0 para voltar.[/dim]")
        try:
            choice = IntPrompt.ask("Produto", default=0)
        except (KeyboardInterrupt, EOFError):
            break

        if choice == 0:
            break
        if 1 <= choice <= len(products[:20]):
            product = products[choice - 1]
            history = get_price_history(product.id, months=3)
            display_product_detail(product, history)
        else:
            console.print("[red]Número inválido.[/red]")


def main():
    show_banner()

    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
        handle_search(query)
        return

    while True:
        console.print()
        try:
            query = Prompt.ask(
                "[bold cyan]O que você procura?[/bold cyan] [dim](ou 'sair' para encerrar)[/dim]"
            )
        except (KeyboardInterrupt, EOFError):
            break

        query = query.strip()
        if not query or query.lower() in ("sair", "exit", "quit", "q"):
            console.print("[dim]Até a próxima! 👋[/dim]")
            break

        handle_search(query)


if __name__ == "__main__":
    main()
