from fastapi import FastAPI, Request, BackgroundTasks, Form
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
import uvicorn
from automation import SeekingAlphaAutomation
import asyncio
import csv
from pydantic import BaseModel
from datetime import date

app = FastAPI()
templates = Jinja2Templates(directory="templates")

# Global instance
automation = SeekingAlphaAutomation()

class StockEntry(BaseModel):
    ticker: str
    quantity: int
    purchase_date: date

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/add-stock")
async def add_stock(ticker: str = Form(...), quantity: int = Form(...), purchase_date: str = Form(...)): # using str for date to handle easier
    """Adds a stock entry to the CSV file."""
    with open("stocks.csv", "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([ticker, quantity, purchase_date])
    return JSONResponse(content={"message": f"Added {ticker} ({quantity}) bought on {purchase_date}"})

@app.post("/run-copy-portfolio")
async def run_copy_portfolio(background_tasks: BackgroundTasks):
    """Triggers the portfolio copy process."""
    background_tasks.add_task(execute_copy_portfolio)
    return {"message": "Portfolio copy started"}

async def execute_copy_portfolio():
    print("Starting portfolio copy...")
    await automation.start_browser(headless=False)
    await automation.login_google()
    # await automation.copy_portfolio() 
    # await automation.close() # Keep open for now to debug
    print("Portfolio copy logic finished (browser open).")

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
