from dotenv import load_dotenv
import os

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Локально - так:
DATABASE_URL = "sqlite:///data/assistant.db"

TIMEZONE = "Europe/Kyiv"