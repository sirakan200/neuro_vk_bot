import os
import json
import time
import requests
from dotenv import load_dotenv

# ──────────────────────────────
#  Загрузка токенов из .env
# ──────────────────────────────
load_dotenv()

VK_TOKEN = os.getenv("VK_ACCESS_TOKEN")
TG_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TG_CHAT_ID = os.getenv("TELEGRAM_CHANNEL_ID")
VK_API_VERSION = "5.131"

# ──────────────────────────────
#  Поисковые запросы
# ──────────────────────────────
SEARCH_QUERIES = [
    "нейрокаллиграфия",
    "нейродиагностика",
    "нейротренинг",
    "развитие мозга",
    "когнитивные способности",
    "психология развития",
    "арт терапия",
]

FOUND_FILE = "found.json"

# ──────────────────────────────
#  Работа с файлом найденных пабликов
# ──────────────────────────────
def load_found():
    """Загружает список уже найденных пабликов"""
    if os.path.exists(FOUND_FILE):
        with open(FOUND_FILE, "r", encoding="utf-8") as f:
            try:
                return set(json.load(f))
            except json.JSONDecodeError:
                return set()
    return set()

def save_found(found):
    """Сохраняет список найденных пабликов"""
    with open(FOUND_FILE, "w", encoding="utf-8") as f:
        json.dump(list(found), f, ensure_ascii=False, indent=2)

# ──────────────────────────────
#  Поиск групп ВКонтакте
# ──────────────────────────────
def vk_search_groups(query, count=30):
    """Ищет сообщества по ключевому слову"""
    url = "https://api.vk.com/method/groups.search"
    params = {
        "q": query,
        "count": count,
        "fields": "members_count,activity",
        "access_token": VK_TOKEN,
        "v": VK_API_VERSION,
    }
    resp = requests.get(url, params=params).json()
    return resp.get("response", {}).get("items", [])

# ──────────────────────────────
#  Отправка в Telegram
# ──────────────────────────────
def send_to_telegram(text):
    """Отправляет сообщение в Telegram-канал"""
    url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"
    data = {
        "chat_id": TG_CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    response = requests.post(url, data=data)
    if response.status_code != 200:
        print("⚠️ Ошибка при отправке в Telegram:", response.text)

# ──────────────────────────────
#  Основная логика
# ──────────────────────────────
def main():
    print("🔍 Поиск новых пабликов...")
    found = load_found()
    new_groups = []

    for query in SEARCH_QUERIES:
        groups = vk_search_groups(query, count=30)
        for g in groups:
            gid = g.get("id")
            if not gid or gid in found:
                continue

            name = g.get("name", "")
            members = g.get("members_count", 0)
            if members < 300:
                continue  # отсекаем совсем маленькие паблики

            activity = g.get("activity", "")
            screen_name = g.get("screen_name")
            link = f"https://vk.com/{screen_name}" if screen_name else f"https://vk.com/public{gid}"

            new_groups.append(
                f"🏷️ <b>{name}</b>\n👥 {members} участников\n💬 {activity}\n🔗 {link}"
            )
            found.add(gid)

            # ограничиваем до 5 новых пабликов
            if len(new_groups) >= 5:
                break
        if len(new_groups) >= 5:
            break
        time.sleep(1.5)  # пауза между запросами, чтобы не словить бан

    save_found(found)

    if new_groups:
        message = "🧠 <b>5 новых пабликов по нейротематике</b>\n\n" + "\n\n".join(new_groups)
    else:
        message = "😴 Новых пабликов по нейротематике за неделю не найдено."

    send_to_telegram(message)
    print("✅ Отправлено в Telegram")

# ──────────────────────────────
#  Точка входа
# ──────────────────────────────
if __name__ == "__main__":
    main()
