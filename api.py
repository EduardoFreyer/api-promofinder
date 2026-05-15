from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
from pydantic import BaseModel
import uvicorn

from searcher import search_products
from database import save_price, get_price_history, get_latest_price

app = FastAPI(title="PromoFinder API")

# Allow CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ProductResponse(BaseModel):
    id: str
    title: str
    price: float
    previous_price: Optional[float] = None
    original_price: Optional[float] = None
    discount_pct: Optional[float] = None
    seller_name: str
    seller_rating: float
    review_count: int
    condition: str
    url: str
    thumbnail: str
    installments: str
    shipping_free: bool
    source: str

@app.get("/api/search", response_model=List[ProductResponse])
def search(q: str = Query(..., description="Termo de busca")):
    # Busca os produtos nos sites (MercadoLivre, Buscape, Zoom)
    products = search_products(q, limit=50, min_rating=4.0)
    
    response_products = []
    
    for p in products:
        # Busca o preço anterior antes de salvar o novo
        prev_price = get_latest_price(p.id)
        
        # Salva o novo preço no banco
        save_price(p.id, p.title, p.price, p.seller_name, p.source)
        
        # Monta a resposta incluindo o preço anterior
        response_products.append(ProductResponse(
            id=p.id,
            title=p.title,
            price=p.price,
            previous_price=prev_price,
            original_price=p.original_price,
            discount_pct=p.discount_pct,
            seller_name=p.seller_name,
            seller_rating=p.seller_rating,
            review_count=p.review_count,
            condition=p.condition,
            url=p.url,
            thumbnail=p.thumbnail,
            installments=p.installments,
            shipping_free=p.shipping_free,
            source=p.source
        ))
        
    return response_products


from history_scraper import scrape_history

@app.get("/api/history/{product_id}")
def get_history(product_id: str, months: int = 3, url: Optional[str] = None, source: Optional[str] = None):
    local_history = get_price_history(product_id, months=months)
    
    if url and source in ["buscape", "zoom"]:
        scraped_history = scrape_history(url, source)
        if scraped_history and len(scraped_history) > len(local_history):
            return scraped_history
            
    return local_history

if __name__ == "__main__":
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)
