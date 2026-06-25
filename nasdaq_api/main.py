from fastapi import FastAPI, WebSocket
import requests
import yfinance as yf
import pandas as pd
import asyncio
from datetime import datetime
from typing import Any, Dict
from io import StringIO
from fastapi.responses import FileResponse

app = FastAPI()

def nasdaq100_tickers() -> list[str]:
    url = "https://en.wikipedia.org/wiki/NASDAQ-100"

    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    response = requests.get(url, headers=headers)

    tables = pd.read_html(StringIO(response.text))

    for table in tables:
        if "Ticker" in table.columns:
            return table["Ticker"].tolist()

    return []


STOCKS = nasdaq100_tickers()
print(f"Loaded {len(STOCKS)} stocks")

@app.get("/nasdaq")
def home():
    return FileResponse("index.html")

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()

    while True:

        data = yf.download( # type: ignore
            STOCKS,
            period="1d",
            interval="1m",
            progress=False,
            group_by="ticker"
        )
        if data is not None:
            print(data.columns)
        else:
            print("No data downloaded")

        result: Dict[str, Any] = {
            "time": str(datetime.now().isoformat()),
            "stocks": {}
        }


        for stock in STOCKS:
            try:
                price = data[stock]["Close"].dropna().iloc[-1] # type: ignore
                result["stocks"][stock] = float(price) # type: ignore

            except Exception as e:
                print(f"{stock}: {e}")
                result["stocks"][stock] = "N/A"

        print(result)

        await websocket.send_json(result)
        await asyncio.sleep(60)