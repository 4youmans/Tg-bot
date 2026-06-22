from datetime import datetime
import telebot
from telebot.types import Message
import os
import requests

# Токен бота и ID владельца
BOT_TOKEN = "8828051974:AAElDq5OrPj2EenZWIj_Po9BETun9sd7QUs"
OWNER_ID = 8438875346

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")

# Словарь для хранения всех сообщений
MESSAGES = {}

# Папка для сохранения медиафайлов
MEDIA_DIR = "saved_media"
if not os.path.exists(MEDIA_DIR):
    os.makedirs(MEDIA_DIR)


def chat_name(chat):
    """Возвращает полное имя чата."""
    return chat.title or f"{chat.first_name or ''} {chat.last_name or ''}".strip()


def is_view_once(msg):
    """Проверяет, является ли сообщение одноразовым (просмотр один раз)."""
    # Telegram использует media_group_id для одноразовых фото/видео
    if hasattr(msg, "media_group_id") and msg.media_group_id:
        return True
    # Также проверяем наличие has_media_spoiler (может быть для одноразовых)
    if hasattr(msg, "has_media_spoiler") and msg.has_media_spoiler:
        return True
    return False


def download_file(file_id, file_name=None):
    """Скачивает файл из Telegram и сохраняет в папку saved_media."""
    try:
        file_info = bot.get_file(file_id)
        downloaded_file = bot.download_file(file_info.file_path)
        
        if not file_name:
            # Генерируем имя файла с расширением
            ext = os.path.splitext(file_info.file_path)[1] or ".bin"
            file_name = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file_id[:10]}{ext}"
        
        file_path = os.path.join(MEDIA_DIR, file_name)
        with open(file_path, 'wb') as f:
            f.write(downloaded_file)
        return file_path
    except Exception as e:
        print(f"Ошибка скачивания: {e}")
        return None


def base_record(msg):
    """Создает базовую запись для сохранения сообщений."""
    return {
        "from_user": msg.from_user.first_name,
        "from_user_id": msg.from_user.id,
        "type": msg.content_type,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    }


# Обработчик обычных сообщений
@bot.message_handler(func=lambda message: True)
def handle_all_messages(message: Message):
    global MESSAGES

    key = (message.chat.id, message.message_id)
    record = base_record(message)

    # --- ТЕКСТОВЫЕ СООБЩЕНИЯ ---
    if message.content_type == "text":
        record["content"] = message.text
        MESSAGES[key] = record
        return

    # --- ЛОКАЦИЯ ---
    elif message.content_type == "location":
        record["content"] = f"[location] lat={message.location.latitude}, lon={message.location.longitude}"
        MESSAGES[key] = record
        return

    # --- КОНТАКТ ---
    elif message.content_type == "contact":
        record["content"] = f"[contact] {message.contact.first_name} {message.contact.last_name or ''}, tel={message.contact.phone_number}"
        MESSAGES[key] = record
        return

    # --- ФОТО ---
    elif message.content_type == "photo":
        # Берем самое качественное фото (последнее в списке)
        photo = message.photo[-1]
        file_id = photo.file_id
        
        # Скачиваем файл
        saved_path = download_file(file_id, f"photo_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg")
        
        record["file_id"] = file_id
        record["file_path"] = saved_path
        record["content"] = f"[photo] {saved_path if saved_path else 'не сохранено'}"
        MESSAGES[key] = record
        
        # Если это одноразовое фото — сразу отправляем владельцу
        if is_view_once(message):
            if saved_path:
                with open(saved_path, 'rb') as f:
                    bot.send_photo(OWNER_ID, f, caption=f"📷 Одноразовое фото от {record['from_user']}")
            else:
                bot.send_message(OWNER_ID, f"⚠️ Не удалось сохранить одноразовое фото от {record['from_user']}")
        return

    # --- ВИДЕО ---
    elif message.content_type == "video":
        file_id = message.video.file_id
        
        # Скачиваем видео
        ext = os.path.splitext(message.video.file_name or "video.mp4")[1] or ".mp4"
        saved_path = download_file(file_id, f"video_{datetime.now().strftime('%Y%m%d_%H%M%S')}{ext}")
        
        record["file_id"] = file_id
        record["file_path"] = saved_path
        record["content"] = f"[video] {saved_path if saved_path else 'не сохранено'}"
        MESSAGES[key] = record
        
        # Если это одноразовое видео — сразу отправляем владельцу
        if is_view_once(message):
            if saved_path:
                with open(saved_path, 'rb') as f:
                    bot.send_video(OWNER_ID, f, caption=f"🎥 Одноразовое видео от {record['from_user']}")
            else:
                bot.send_message(OWNER_ID, f"⚠️ Не удалось сохранить одноразовое видео от {record['from_user']}")
        return

    # --- ВИДЕОСООБЩЕНИЕ (кружок) ---
    elif message.content_type == "video_note":
        file_id = message.video_note.file_id
        saved_path = download_file(file_id, f"video_note_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp4")
        record["file_id"] = file_id
        record["file_path"] = saved_path
        record["content"] = f"[video_note] {saved_path if saved_path else 'не сохранено'}"
        MESSAGES[key] = record
        return

    # --- ГОЛОСОВОЕ ---
    elif message.content_type == "voice":
        file_id = message.voice.file_id
        saved_path = download_file(file_id, f"voice_{datetime.now().strftime('%Y%m%d_%H%M%S')}.ogg")
        record["file_id"] = file_id
        record["file_path"] = saved_path
        record["content"] = f"[voice] {saved_path if saved_path else 'не сохранено'}"
        MESSAGES[key] = record
        return

    # --- АУДИО ---
    elif message.content_type == "audio":
        file_id = message.audio.file_id
        ext = os.path.splitext(message.audio.file_name or "audio.mp3")[1] or ".mp3"
        saved_path = download_file(file_id, f"audio_{datetime.now().strftime('%Y%m%d_%H%M%S')}{ext}")
        record["file_id"] = file_id
        record["file_path"] = saved_path
        record["content"] = f"[audio] {saved_path if saved_path else 'не сохранено'}"
        MESSAGES[key] = record
        return

    # --- АНИМАЦИЯ (GIF) ---
    elif message.content_type == "animation":
        file_id = message.animation.file_id
        ext = os.path.splitext(message.animation.file_name or "animation.gif")[1] or ".gif"
        saved_path = download_file(file_id, f"anim_{datetime.now().strftime('%Y%m%d_%H%M%S')}{ext}")
        record["file_id"] = file_id
        record["file_path"] = saved_path
        record["content"] = f"[animation] {saved_path if saved_path else 'не сохранено'}"
        MESSAGES[key] = record
        return

    # --- ДОКУМЕНТ ---
    elif message.content_type == "document":
        file_id = message.document.file_id
        ext = os.path.splitext(message.document.file_name or "document.bin")[1] or ".bin"
        saved_path = download_file(file_id, f"doc_{datetime.now().strftime('%Y%m%d_%H%M%S')}{ext}")
        record["file_id"] = file_id
        record["file_path"] = saved_path
        record["content"] = f"[document] {message.document.file_name} -> {saved_path if saved_path else 'не сохранено'}"
        MESSAGES[key] = record
        return

    # --- СТИКЕР ---
    elif message.content_type == "sticker":
        file_id = message.sticker.file_id
        ext = ".webp"  # или .png для статичных
        saved_path = download_file(file_id, f"sticker_{datetime.now().strftime('%Y%m%d_%H%M%S')}{ext}")
        record["file_id"] = file_id
        record["file_path"] = saved_path
        record["content"] = f"[sticker] {saved_path if saved_path else 'не сохранено'}"
        MESSAGES[key] = record
        return


# Обработчик редактирования сообщений
@bot.edited_message_handler(func=lambda message: True)
def handle_edited_message(message: Message):
    key = (message.chat.id, message.message_id)
    old = MESSAGES.get(key)
    new_content = message.text if message.content_type == "text" else ""
    
    if old:
        MESSAGES[key]["content"] = new_content
        bot.send_message(
            OWNER_ID,
            f"<b>Сообщение отредактировано</b>\n"
            f"Чат: {chat_name(message.chat)}\n\n"
            f"<b>Было:</b>\n{old.get('content', '')}\n\n"
            f"<b>Стало:</b>\n{new_content}",
        )


# Обработчик удаления сообщений (обходной путь)
@bot.channel_post_handler(content_types=['any'])
def handle_deleted_message(message: Message):
    pass  # Обычные каналы и группы автоматически удаляют уведомления об удалении


if __name__ == "__main__":
    print("🚀 Бот запущен!")
    print(f"📁 Сохранение медиа в папку: {MEDIA_DIR}")
    bot.polling(non_stop=True)