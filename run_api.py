"""
Run the EmailCrawler FastAPI server
"""

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "emailcrawler.api:app",
        host="0.0.0.0",
        port=8035,
        log_level="info",
        reload=True
    ) 