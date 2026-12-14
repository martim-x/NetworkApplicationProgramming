"""Отправить себе расписание ЛР8 через Яндекс Почту."""

import argparse
import smtplib
import ssl
from datetime import datetime, timedelta
from email.message import EmailMessage
from pathlib import Path


def schedule(now, switch=None):
    start = now.strftime("%H:%M")
    if switch:
        switch = datetime.strptime(switch, "%H:%M").strftime("%H:%M")
    else:
        switch = (now + timedelta(minutes=3)).strftime("%H:%M")
    if switch == start:
        raise ValueError("Укажи время, отличное от текущей минуты.")
    return f"RAND {start}-{switch}\nTIME {switch}-{start}"


def main():
    parser = argparse.ArgumentParser(description="Сейчас RAND, с указанной минуты TIME.")
    parser.add_argument("time", nargs="?", help="ЧЧ:ММ, по умолчанию через 3 минуты")
    args = parser.parse_args()
    try:
        body = schedule(datetime.now(), args.time)
    except ValueError:
        parser.error("Нужно время ЧЧ:ММ от 00:00 до 23:59, отличное от текущей минуты.")

    path = Path(__file__).with_name(".env")
    if not path.is_file():
        parser.error("Положи .env рядом с send_schedule.py.")
    settings = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        key, _, value = line.partition("=")
        settings[key.strip()] = value.strip()
    user = settings.get("LAB8_IMAP_USER", "")
    password = settings.get("LAB8_IMAP_PASSWORD")
    if not user or not password or not user.lower().endswith(("@yandex.by", "@yandex.ru", "@ya.ru", "@yandex.com")):
        parser.error("Нужны адрес Яндекс Почты и пароль приложения в .env.")
    if user.casefold() != settings.get("LAB8_SCHEDULE_SENDER", "").casefold():
        parser.error("Для отправки себе адрес администратора должен совпадать с ящиком сервера.")

    message = EmailMessage()
    message["From"] = message["To"] = user
    message["Subject"] = "LAB8 SCHEDULE"
    message.set_content(body)
    try:
        with smtplib.SMTP_SSL("smtp.yandex.ru", 465, context=ssl.create_default_context(), timeout=15) as smtp:
            smtp.login(user, password)
            smtp.send_message(message)
    except smtplib.SMTPAuthenticationError:
        parser.exit(1, "Яндекс отклонил вход. Проверь пароль приложения.\n")
    except OSError as error:
        parser.exit(1, f"Ошибка SMTP: {type(error).__name__}. Проверь связь и папку «Отправленные».\n")
    print("Почта приняла письмо LAB8 SCHEDULE:")
    print(body)
    print("Дождись обновления на сервере и запускай новые подключения.")


if __name__ == "__main__":
    main()
