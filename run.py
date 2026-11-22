"""Convenience entry point: `python run.py` starts the server on port 4000."""

import uvicorn

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=4000, reload=True)
