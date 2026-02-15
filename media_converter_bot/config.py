import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_IDS = [int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()]
MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE", "50"))
RATE_LIMIT_SECONDS = int(os.getenv("RATE_LIMIT", "5"))
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "uzdigitall")
DOWNLOADS_DIR = BASE_DIR / os.getenv("DOWNLOADS_DIR", "downloads")
OUTPUTS_DIR = BASE_DIR / os.getenv("OUTPUTS_DIR", "outputs")
DB_PATH = BASE_DIR / os.getenv("DB_PATH", "bot_database.db")

SUPPORTED_VIDEO_FORMATS = ["mp4", "avi", "mkv", "mov"]
SUPPORTED_AUDIO_FORMATS = ["mp3", "wav", "aac", "ogg"]
SUPPORTED_IMAGE_FORMATS = ["jpg", "png", "webp"]
