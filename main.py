from fastapi import FastAPI
from datetime import datetime
import socket
import os

app = FastAPI(
    title="Jenkins Docker EC2 CI/CD Project",
    description="FastAPI app deployed using Jenkins, Docker, and EC2",
    version="1.0.0"
)

@app.get("/")
def home():
    return {
        "message": "Application deployed successfully using Jenkins + Docker + EC2",
        "status": "running",
        "environment": os.getenv("APP_ENV", "development"),
        "hostname": socket.gethostname()
    }

@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "fastapi-app",
        "timestamp": datetime.utcnow().isoformat()
    }

@app.get("/api/info")
def info():
    return {
        "project": "Jenkins Docker EC2 CI/CD",
        "tools": [
            "GitHub",
            "Jenkins",
            "Docker",
            "AWS EC2",
            "FastAPI"
        ],
        "deployment": "Automated CI/CD pipeline",
        "port": 8000
    }
