# notification.py
from datetime import datetime

def init_notifier(bot_instance, owner_id):
    """Инициализация модуля уведомлений."""
    global bot, OWNER_ID
    bot = bot_instance
    OWNER_ID = owner_id
    print(f"[NOTIFICATION] Модуль уведомлений инициализирован")

def send_notification(message_text, parse_mode="HTML"):
    """Отправляет уведомление владельцу."""
    try:
        bot.send_message(OWNER_ID, message_text, parse_mode=parse_mode)
        return True
    except Exception as e:
        print(f"[ERROR] {e}")
        return False

def notify_edited_message(chat_name, old_content, new_content):
    """Уведомление о редактировании."""
    message = f"""<b>✏️ Сообщение отредактировано</b>
<b>Чат:</b> {chat_name}

<b>Было:</b>
{old_content}

<b>Стало:</b>
{new_content}"""
    send_notification(message)