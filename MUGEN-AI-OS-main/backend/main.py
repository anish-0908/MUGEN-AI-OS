# Compatibility wrapper for MUGEN AI desktop launcher subprocess
from backend.app.main import socket_app, app

if __name__ == "__main__":
    import uvicorn
    from backend.app.core.config import settings
    uvicorn.run("backend.main:socket_app", host=settings.HOST, port=settings.PORT, reload=False)
