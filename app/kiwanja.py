# Create and activate the virtual environment (Run these commands in your terminal)
# python -m venv kiwanja_venv
# source kiwanja_venv/bin/activate  # On Windows, use `kiwanja_venv\Scripts\activate`
# pip install fastapi uvicorn

from fastapi import FastAPI

app = FastAPI(title="Kiwanja API", description="A FastAPI application for Kiwanja.")

@app.get("/")
def read_root():
    return {"message": "Welcome to Kiwanja API"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)