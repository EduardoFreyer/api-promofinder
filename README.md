# API PromoFinder

API REST que agrega ofertas do **Mercado Livre**, **Buscape** e **Zoom**, com rastreamento automatico de historico de precos.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688?logo=fastapi&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

## Funcionalidades

- **Scraping de 3 marketplaces** — Mercado Livre, Buscape e Zoom em uma unica chamada
- **Ranking inteligente** — ordena resultados por melhor custo-beneficio (preco, avaliacao, frete gratis, desconto)
- **Deduplicacao** — remove produtos duplicados entre fontes diferentes
- **Historico de precos** — armazena precos em SQLite e acompanha variacao ao longo do tempo
- **Scraping de historico** — extrai historico de precos de 6 meses diretamente do Zoom e Buscape
- **Filtro de reputacao** — exibe apenas vendedores com avaliacao >= 4.0
- **CLI interativa** — interface de terminal com Rich para buscas rapidas

## Tech Stack

| Camada | Tecnologia |
|--------|-----------|
| API | FastAPI + Uvicorn |
| HTTP Client | httpx |
| Scraping | BeautifulSoup4 |
| Banco de Dados | SQLite (WAL mode) |
| CLI | Rich |

## Pre-requisitos

- [Python](https://www.python.org/) >= 3.11

## Instalacao

```bash
git clone https://github.com/EduardoFreyer/api-promofinder.git
cd api-promofinder
pip install -r requirements.txt
```

## Uso

### API (para o frontend)

```bash
python api.py
```

O servidor inicia em `http://localhost:8000`. A documentacao interativa fica disponivel em `http://localhost:8000/docs`.

### CLI (terminal)

```bash
python main.py
```

Ou passando o termo direto:

```bash
python main.py "iphone 15"
```

## Endpoints

| Metodo | Endpoint | Descricao |
|--------|----------|----------|
| GET | `/api/search?q={termo}` | Busca produtos nos tres marketplaces |
| GET | `/api/history/{product_id}?months=3&url={url}&source={source}` | Retorna historico de precos |

### Exemplo de resposta — `/api/search`

```json
[
  {
    "id": "MLB-12345",
    "title": "iPhone 15 128GB",
    "price": 4299.00,
    "previous_price": 4499.00,
    "original_price": 5199.00,
    "discount_pct": 17.3,
    "seller_name": "Loja Oficial Apple",
    "seller_rating": 4.8,
    "review_count": 1250,
    "condition": "",
    "url": "https://...",
    "thumbnail": "https://...",
    "installments": "12x R$ 358,25",
    "shipping_free": true,
    "source": "mercadolivre"
  }
]
```

## Estrutura do Projeto

```
├── api.py              # Servidor FastAPI com endpoints REST
├── searcher.py         # Scrapers do Mercado Livre, Buscape e Zoom
├── database.py         # Camada de persistencia SQLite
├── history_scraper.py  # Extrator de historico de precos (Zoom/Buscape)
├── display.py          # Formatacao de saida para o terminal (Rich)
├── main.py             # CLI interativa
├── requirements.txt    # Dependencias Python
├── test_history.py     # Testes do historico
└── test_scrapers.py    # Testes dos scrapers
```

## Frontend

O frontend React que consome esta API esta em um repositorio separado: [promofinder](https://github.com/EduardoFreyer/promofinder).

## License

MIT
