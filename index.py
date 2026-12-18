"""Serverless entry point (Vercel): exposes the Flask app as `app`."""
from app import create_app

app = create_app()
