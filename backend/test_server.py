from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

app = FastAPI(title="Smotly.ai Test Server")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {"message": "Smotly.ai API is running"}

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.get("/api/v1/auth/register")
def register(email: str, password: str, full_name: str = None):
    return {
        "user": {
            "id": "123",
            "email": email,
            "full_name": full_name,
            "tier": "free",
            "is_active": True
        },
        "access_token": "test-token-abc123",
        "refresh_token": "test-refresh-xyz789",
        "token_type": "bearer"
    }

# Handle both GET and POST for login
@app.post("/api/v1/auth/login")
@app.get("/api/v1/auth/login")
async def login(email: str = None, password: str = None):
    return {
        "user": {
            "id": "123",
            "email": email or "test@smotly.ai",
            "full_name": "Test User",
            "tier": "free",
            "is_active": True
        },
        "access_token": "test-token-abc123",
        "refresh_token": "test-refresh-xyz789",
        "token_type": "bearer"
    }

@app.get("/api/v1/users/me")
def get_current_user():
    return {
        "id": "123",
        "email": "test@smotly.ai",
        "full_name": "Test User",
        "tier": "free",
        "is_active": True
    }

if __name__ == "__main__":
    uvicorn.run("test_server:app", host="0.0.0.0", port=8000, reload=True)