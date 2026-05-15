import httpx
from bs4 import BeautifulSoup
import json
from datetime import datetime

def scrape_history(url: str, source: str) -> list[dict]:
    """
    Tenta extrair o histórico de preços reais de 6 meses diretamente 
    da página de produto do Zoom ou Buscapé.
    """
    if source not in ("buscape", "zoom"):
        return []
        
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        }
        resp = httpx.get(url, headers=headers, timeout=10, follow_redirects=True)
        resp.raise_for_status()
        
        soup = BeautifulSoup(resp.text, "html.parser")
        data_script = soup.find("script", id="__NEXT_DATA__")
        
        if not data_script:
            return []
            
        data = json.loads(data_script.string)
        
        def find_price_history(d):
            if isinstance(d, dict):
                if "priceHistory" in d and isinstance(d["priceHistory"], dict):
                    # Usually has "months6", "days40"
                    return d["priceHistory"]
                for k, v in d.items():
                    res = find_price_history(v)
                    if res: return res
            elif isinstance(d, list):
                for item in d:
                    res = find_price_history(item)
                    if res: return res
            return None
            
        history_data = find_price_history(data)
        if not history_data:
            return []
            
        # Tenta pegar o histórico de 6 meses
        six_months = history_data.get("months6", {}).get("series", [])
        if not six_months:
            # Fallback for another format
            keys = list(history_data.keys())
            for k in keys:
                if isinstance(history_data[k], dict) and "series" in history_data[k]:
                    six_months = history_data[k]["series"]
                    break
        
        formatted_history = []
        for point in six_months:
            # point typically is {"date": "2023-01-15T00:00:00Z", "price": 1299.9}
            if "date" in point and "value" in point:
                formatted_history.append({
                    "date": point["date"],
                    "price": point["value"]
                })
            elif "timestamp" in point and "price" in point:
                dt = datetime.fromtimestamp(point["timestamp"]/1000)
                formatted_history.append({
                    "date": dt.isoformat(),
                    "price": point["price"]
                })
                
        return formatted_history
        
    except Exception as e:
        print(f"Erro ao extrair histórico de {url}: {e}")
        return []
