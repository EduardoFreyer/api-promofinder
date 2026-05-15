from __future__ import annotations

import sys
import os

os.environ.setdefault("PYTHONIOENCODING", "utf-8")
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

from searcher import Product

console = Console(force_terminal=True)


def rating_stars(rating: float) -> str:
    full = int(rating)
    half = 1 if rating - full >= 0.5 else 0
    empty = 5 - full - half
    return "★" * full + "☆" * empty


def rating_color(rating: float) -> str:
    if rating >= 4.5:
        return "green"
    if rating >= 4.0:
        return "yellow"
    if rating >= 3.0:
        return "dark_orange"
    return "red"


def format_price(value: float) -> str:
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def display_results(products: list[Product], query: str):
    if not products:
        console.print(
            Panel(
                f"[yellow]Nenhuma promoção encontrada para '[bold]{query}[/bold]' "
                "com vendedores bem avaliados.[/yellow]\n"
                "Tente buscar com termos diferentes.",
                title="Sem resultados",
                border_style="yellow",
            )
        )
        return

    console.print()
    console.print(
        Panel(
            f"[bold green]Encontradas {len(products)} ofertas[/bold green] para "
            f"'[bold cyan]{query}[/bold cyan]' de vendedores bem avaliados",
            title="🔍 Resultado da Busca",
            border_style="cyan",
        )
    )
    console.print()

    table = Table(
        box=box.SIMPLE_HEAVY,
        title=f"Melhores Promocoes -- {query}",
        title_style="bold magenta",
        show_lines=True,
        padding=(0, 1),
    )

    table.add_column("#", style="dim", width=3, justify="center")
    table.add_column("Produto", style="bold white", min_width=30, no_wrap=False)
    table.add_column("Preco", justify="right", style="bold green", min_width=12)
    table.add_column("Desconto", justify="center", width=10)
    table.add_column("Vendedor", min_width=16)
    table.add_column("Nota", justify="center", width=14)
    table.add_column("Fonte", justify="center", width=8)

    for i, p in enumerate(products[:20], 1):
        discount_str = ""
        if p.discount_pct:
            discount_str = f"[bold red]-{p.discount_pct:.0f}%[/bold red]"
        elif p.original_price and p.original_price > p.price:
            pct = round((1 - p.price / p.original_price) * 100, 1)
            discount_str = f"[bold red]-{pct:.0f}%[/bold red]"

        color = rating_color(p.seller_rating)
        reviews = f" ({p.review_count})" if p.review_count else ""
        rating_str = f"[{color}]{p.seller_rating:.1f}/5.0{reviews}[/{color}]"

        source_map = {
            "zoom": "[cyan]Zoom[/cyan]",
            "buscape": "[yellow]Buscape[/yellow]",
            "mercadolivre": "[blue]ML[/blue]",
        }
        source_str = source_map.get(p.source, p.source)

        price_str = format_price(p.price)
        if p.original_price and p.original_price > p.price:
            price_str += f"\n[dim][strikethrough]{format_price(p.original_price)}[/strikethrough][/dim]"
        if p.installments:
            price_str += f"\n[dim]{p.installments}[/dim]"

        extras = []
        if p.shipping_free:
            extras.append("[green]Frete gratis[/green]")

        title_str = p.title
        if extras:
            title_str += "\n" + " | ".join(extras)

        table.add_row(
            str(i),
            title_str,
            price_str,
            discount_str,
            p.seller_name[:20],
            rating_str,
            source_str,
        )

    console.print(table)
    console.print()


def display_price_history(history: list[dict], product_title: str = ""):
    if not history:
        console.print(
            Panel(
                "[yellow]Nenhum histórico de preço encontrado nos últimos 3 meses.[/yellow]\n"
                "[dim]O histórico é construído automaticamente a cada busca.\n"
                "Execute buscas regularmente para acompanhar a variação de preços.[/dim]",
                title="📊 Histórico de Preços",
                border_style="yellow",
            )
        )
        return

    table = Table(
        box=box.SIMPLE_HEAVY,
        title=f"Histórico de Preços (últimos 3 meses){f' — {product_title}' if product_title else ''}",
        title_style="bold blue",
    )
    table.add_column("Data", style="cyan")
    table.add_column("Preço", justify="right", style="green")
    table.add_column("Variação", justify="center")

    prev_price = None
    for record in history:
        price = record["price"]
        date_str = record["date"][:10]
        variation = ""
        if prev_price is not None:
            diff = price - prev_price
            if diff < 0:
                variation = f"[green]▼ {format_price(abs(diff))}[/green]"
            elif diff > 0:
                variation = f"[red]▲ {format_price(diff)}[/red]"
            else:
                variation = "[dim]=[/dim]"
        table.add_row(date_str, format_price(price), variation)
        prev_price = price

    console.print(table)

    prices = [r["price"] for r in history]
    if prices:
        console.print(
            Panel(
                f"[green]Menor preço:[/green] {format_price(min(prices))}  |  "
                f"[red]Maior preço:[/red] {format_price(max(prices))}  |  "
                f"[cyan]Média:[/cyan] {format_price(sum(prices) / len(prices))}",
                title="Resumo",
                border_style="blue",
            )
        )


def display_product_detail(product: Product, history: list[dict]):
    info_parts = [
        f"[bold]{product.title}[/bold]",
        "",
        f"💰 Preço atual: [bold green]{format_price(product.price)}[/bold green]",
    ]
    if product.original_price:
        info_parts.append(f"💸 Preço original: [strikethrough]{format_price(product.original_price)}[/strikethrough]")
    if product.discount_pct:
        info_parts.append(f"🔥 Desconto: [bold red]{product.discount_pct:.0f}% OFF[/bold red]")
    if product.installments:
        info_parts.append(f"💳 Parcelas: {product.installments}")

    stars = rating_stars(product.seller_rating)
    color = rating_color(product.seller_rating)
    info_parts.extend([
        "",
        f"🏪 Vendedor: [bold]{product.seller_name}[/bold]",
        f"⭐ Avaliação: [{color}]{stars} ({product.seller_rating:.1f}/5.0)[/{color}]",
        f"📝 Avaliações: {product.review_count:,}" if product.review_count else "",
        f"🚚 Frete grátis: {'[green]Sim[/green]' if product.shipping_free else '[dim]Não[/dim]'}",
        f"📦 Fonte: {product.source}",
    ])

    if product.url:
        info_parts.extend(["", f"🔗 [link={product.url}]{product.url}[/link]"])

    console.print(
        Panel(
            "\n".join(info_parts),
            title="Detalhes do Produto",
            border_style="cyan",
            padding=(1, 2),
        )
    )

    if history:
        display_price_history(history, product.title)
        current = product.price
        lowest = min(r["price"] for r in history)
        if current <= lowest:
            console.print("[bold green]✅ Este é o menor preço registrado![/bold green]")
        else:
            diff = current - lowest
            console.print(
                f"[yellow]⚠ Preço {format_price(diff)} acima do menor já registrado "
                f"({format_price(lowest)})[/yellow]"
            )
    else:
        console.print(
            "[dim]Histórico será construído ao longo das buscas. "
            "Execute periodicamente para acompanhar preços.[/dim]"
        )
