import time
import tkinter as tk
from tkinter import filedialog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .api.chat import router as chat_router
from .api.ingest import router as ingest_router
from codesense.constants.constants import API_NAME

app = FastAPI(title=API_NAME)

# Allow the React Vite dev server to communicate with this backend locally
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router, prefix="/api")
app.include_router(ingest_router, prefix="/api")

@app.get("/health")
def health_check():
    return {"status":"alive","timestamp":time.time()}

@app.get("/browse")
def browse_directories():
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    folder_path = filedialog.askdirectory(title="Select Codebase to Ingest")
    
    # Destroy the tkinter instance to free memory
    root.destroy()
    
    if folder_path:
        return {"path": folder_path}
    return {"path": ""}

if __name__ == "__main__":
    import uvicorn
    # Run the server on port 8000
    uvicorn.run("codesense.server.main:app", host="127.0.0.1", port=8000, reload=True)