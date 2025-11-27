import sys
import os

# Add the backend directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Now import and run main
if __name__ == "__main__":
    import uvicorn
    from main import app
    from config import get_settings

    settings = get_settings()
    uvicorn.run(app, host="0.0.0.0", port=settings.port)