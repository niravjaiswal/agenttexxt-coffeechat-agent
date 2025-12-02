"""
Simple script to run the Coffee Chat Agent API on localhost:6767
"""

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=6767,
        reload=True,
        log_level="info"
    )
