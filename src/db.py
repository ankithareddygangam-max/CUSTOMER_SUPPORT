import os
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()
_client = None

def get_db():
    global _client
    if _client is None:
        uri = os.getenv("MONGODB_URI")
        if not uri:
            raise RuntimeError("MONGODB_URI is missing. Add it to .env")
        _client = MongoClient(uri, serverSelectionTimeoutMS=10000)
        _client.admin.command("ping")
    return _client["customer_support"]
