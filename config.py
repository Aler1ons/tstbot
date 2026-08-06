from dotenv import load_dotenv
import os

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

DATABASE_URL = "sqlite:////tmp/assistant.db"

TIMEZONE = "Europe/Kyiv"