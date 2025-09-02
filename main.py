import os
import asyncio
import httpx
import feedparser
import sqlite3
from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from strawberry.fastapi import GraphQLRouter
import strawberry
from dotenv import load_dotenv

# Load environment variables
# load_dotenv()

# GraphQL Types
@strawberry.type
class Weather:
    city: str
    temperature: str
    description: str
    humidity: str
    wind_speed: str
    timestamp: str

@strawberry.type
class StockMarket:
    symbol: str
    price: str
    change: str
    change_percent: str
    volume: str
    exchange: str

@strawberry.type
class DatabaseRecord:
    id: int
    name: str
    description: str
    created_at: str

@strawberry.type
class NewsArticle:
    title: str
    link: str
    published: str
    summary: str
    source: str

@strawberry.type
class Query:
    @strawberry.field
    async def weather(self) -> Weather:
        """Get current weather in Hyderabad"""
        try:
            # Using OpenWeatherMap API (free tier)
            api_key = os.getenv("OPENWEATHER_API_KEY", "demo_key")
            city = "Hyderabad"
            
            if api_key == "demo_key":
                # Return mock data if no API key
                return Weather(
                    city=city,
                    temperature="32°C",
                    description="Partly Cloudy",
                    humidity="65%",
                    wind_speed="12 km/h",
                    timestamp=datetime.now().isoformat()
                )
            
            async with httpx.AsyncClient() as client:
                url = f"http://api.openweathermap.org/data/2.5/weather"
                params = {
                    "q": city,
                    "appid": api_key,
                    "units": "metric"
                }
                response = await client.get(url, params=params)
                data = response.json()
                
                return Weather(
                    city=data["name"],
                    temperature=f"{data['main']['temp']}°C",
                    description=data['weather'][0]['description'],
                    humidity=f"{data['main']['humidity']}%",
                    wind_speed=f"{data['wind']['speed']} m/s",
                    timestamp=datetime.now().isoformat()
                )
        except Exception as e:
            print(f"Weather API error: {e}")
            return Weather(
                city="Hyderabad",
                temperature="N/A",
                description="Service unavailable",
                humidity="N/A",
                wind_speed="N/A",
                timestamp=datetime.now().isoformat()
            )

    @strawberry.field
    async def stock_market(self, symbol: str = "RELIANCE.BSE") -> StockMarket:
        """Get latest stock market details for any stock symbol"""
        try:
            # Using Alpha Vantage API for stock data
            api_key = os.getenv("ALPHA_VANTAGE_API_KEY", "demo_key")
            
            if api_key == "demo_key":
                # Return mock data if no API key
                return StockMarket(
                    symbol=symbol,
                    price="₹2,450.75" if "BSE" in symbol else "$150.25",
                    change="+45.25" if "BSE" in symbol else "+2.15",
                    change_percent="+1.88%" if "BSE" in symbol else "+1.45%",
                    volume="2,345,678" if "BSE" in symbol else "15,234,567",
                    exchange="BSE" if "BSE" in symbol else "NASDAQ"
                )
            
            async with httpx.AsyncClient() as client:
                url = "https://www.alphavantage.co/query"
                params = {
                    "function": "GLOBAL_QUOTE",
                    "symbol": symbol,
                    "apikey": api_key
                }
                response = await client.get(url, params=params)
                data = response.json()
                
                quote = data.get("Global Quote", {})
                if not quote:
                    # If no data found, return error info
                    return StockMarket(
                        symbol=symbol,
                        price="N/A",
                        change="N/A",
                        change_percent="N/A",
                        volume="N/A",
                        exchange="Unknown"
                    )
                
                return StockMarket(
                    symbol=quote.get("01. symbol", symbol),
                    price=f"${quote.get('05. price', '0')}" if not symbol.endswith('.BSE') else f"₹{quote.get('05. price', '0')}",
                    change=quote.get("09. change", "0"),
                    change_percent=quote.get("10. change percent", "0%"),
                    volume=quote.get("06. volume", "0"),
                    exchange="BSE" if symbol.endswith('.BSE') else "NASDAQ"
                )
        except Exception as e:
            print(f"Stock API error for {symbol}: {e}")
            return StockMarket(
                symbol=symbol,
                price="N/A",
                change="N/A",
                change_percent="N/A",
                volume="N/A",
                exchange="Error"
            )

    @strawberry.field
    async def database_records(self) -> List[DatabaseRecord]:
        """Get data from local SQLite database"""
        try:
            # Create a simple SQLite database with sample data
            conn = sqlite3.connect(":memory:")
            cursor = conn.cursor()
            
            # Create table and insert sample data
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sample_data (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Insert sample data if table is empty
            cursor.execute("SELECT COUNT(*) FROM sample_data")
            if cursor.fetchone()[0] == 0:
                sample_data = [
                    ("Project Alpha", "A revolutionary AI project"),
                    ("Data Pipeline", "ETL pipeline for big data"),
                    ("Web App", "Modern React application"),
                    ("API Gateway", "Microservices gateway"),
                    ("Database", "PostgreSQL with Redis cache")
                ]
                
                for name, description in sample_data:
                    cursor.execute(
                        "INSERT INTO sample_data (name, description) VALUES (?, ?)",
                        (name, description)
                    )
                conn.commit()
            
            # Fetch data
            cursor.execute("SELECT id, name, description, created_at FROM sample_data LIMIT 5")
            records = cursor.fetchall()
            
            conn.close()
            
            return [
                DatabaseRecord(
                    id=record[0],
                    name=record[1],
                    description=record[2],
                    created_at=record[3]
                )
                for record in records
            ]
        except Exception as e:
            print(f"Database error: {e}")
            return []

    @strawberry.field
    async def news_articles(self) -> List[NewsArticle]:
        """Get top 5 news articles from RSS feed"""
        try:
            # Using BBC News RSS feed
            feed_url = "https://feeds.bbci.co.uk/news/rss.xml"
            
            async with httpx.AsyncClient() as client:
                response = await client.get(feed_url)
                # print(response.content,"$$$$$$$$$$$$$$$$$$$$$$$$$$")
                feed = feedparser.parse(response.content)
                # print(feed)
                articles = []
                for entry in feed.entries[:5]:
                    print(entry)
                    articles.append(NewsArticle(
                        title=entry.title,
                        link=entry.link,
                        published=entry.published,
                        summary=entry.summary[:200] + "..." if len(entry.summary) > 200 else entry.summary,
                        source="BBC News"
                    ))
                
                return articles
        except Exception as e:
            print(f"RSS feed error: {e}")
            # Return mock data if RSS fails
            return [
                NewsArticle(
                    title="Sample News Article 1",
                    link="https://example.com/1",
                    published=datetime.now().isoformat(),
                    summary="This is a sample news article for demonstration purposes.",
                    source="Sample News"
                ),
                NewsArticle(
                    title="Sample News Article 2",
                    link="https://example.com/2",
                    published=datetime.now().isoformat(),
                    summary="Another sample news article to show the structure.",
                    source="Sample News"
                )
            ]

# Create GraphQL schema
schema = strawberry.Schema(query=Query)

# Create FastAPI app
app = FastAPI(title="GraphQL PoC Server")

# Add GraphQL route
graphql_app = GraphQLRouter(schema)
app.include_router(graphql_app, prefix="/graphql")

@app.get("/", response_class=HTMLResponse)
async def home():
    """Simple HTML page to test the GraphQL endpoint"""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>GraphQL PoC Server</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; }
            .endpoint { background: #f0f0f0; padding: 20px; margin: 20px 0; border-radius: 5px; }
            code { background: #e0e0e0; padding: 2px 5px; border-radius: 3px; }
            .dashboard-link { 
                background: #667eea; 
                color: white; 
                padding: 15px 25px; 
                text-decoration: none; 
                border-radius: 8px; 
                display: inline-block; 
                margin: 20px 0; 
                font-weight: bold;
                transition: background-color 0.2s ease;
            }
            .dashboard-link:hover { background: #5a6fd8; }
        </style>
    </head>
    <body>
        <h1>🚀 GraphQL PoC Server</h1>
        <p>This server provides GraphQL endpoints for:</p>
        <ul>
            <li>🌤️ Current weather in Hyderabad</li>
            <li>📈 Latest stock market details (BSE/NSE)</li>
            <li>🗄️ Database records from local SQLite</li>
            <li>📰 Top 5 news articles from RSS feed</li>
        </ul>
        
        <a href="/dashboard" class="dashboard-link">📊 View Interactive Dashboard</a>
        
        <div class="endpoint">
            <h3>GraphQL Playground</h3>
            <p>Visit <code>/graphql</code> to use the interactive GraphQL playground</p>
        </div>
        
        <div class="endpoint">
            <h3>Sample Query</h3>
            <pre><code>{
  weather {
    city
    temperature
    description
  }
  stockMarket {
    symbol
    price
    change
  }
  databaseRecords {
    id
    name
    description
  }
  newsArticles {
    title
    summary
    source
  }
}</code></pre>
        </div>
        
        <div class="endpoint">
            <h3>Environment Variables</h3>
            <p>For real API data, set these environment variables:</p>
            <ul>
                <li><code>OPENWEATHER_API_KEY</code> - OpenWeatherMap API key</li>
                <li><code>ALPHA_VANTAGE_API_KEY</code> - Alpha Vantage API key</li>
            </ul>
        </div>
    </body>
    </html>
    """

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard():
    """Interactive dashboard for all GraphQL data"""
    with open("templates/dashboard.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

