import os
import time
import psutil
from config import ADMIN_IDS

BOT_START_TIME = time.time()


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


def format_file_size(size_bytes: int) -> str:
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 ** 2:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 ** 3:
        return f"{size_bytes / 1024 ** 2:.1f} MB"
    else:
        return f"{size_bytes / 1024 ** 3:.2f} GB"


def get_system_stats() -> dict:
    cpu = psutil.cpu_percent(interval=0.5)
    ram = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    uptime_seconds = int(time.time() - BOT_START_TIME)
    hours, remainder = divmod(uptime_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)

    return {
        "cpu": cpu,
        "ram_used": ram.used // (1024 ** 2),
        "ram_total": ram.total // (1024 ** 2),
        "ram_percent": ram.percent,
        "disk_used": disk.used // (1024 ** 3),
        "disk_total": disk.total // (1024 ** 3),
        "disk_percent": disk.percent,
        "uptime": f"{hours}h {minutes}m {seconds}s",
    }


def get_error_logs(max_lines: int = 20) -> str:
    log_file = "bot.log"
    if not os.path.exists(log_file):
        return ""
    with open(log_file, "r", encoding="utf-8") as f:
        lines = f.readlines()
    error_lines = [l.strip() for l in lines if "ERROR" in l]
    return "\n".join(error_lines[-max_lines:]) if error_lines else ""
