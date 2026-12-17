#!/usr/bin/env python3
"""Подсказки поиска Яндекса и Google: что люди набирают. Без ключей и регистрации.

Частотность подсказки не показывают. Адреса неофициальные и могут перестать работать.

Запуск: python3 suggest.py "аудит сайта" "проверить сайт"
"""
import json
import sys
import urllib.parse
import urllib.request

SOURCES = {
    "Яндекс": "https://suggest.yandex.ru/suggest-ya.cgi?v=4&part={}",
    "Google": "https://suggestqueries.google.com/complete/search?client=firefox&hl=ru&ie=utf-8&oe=utf-8&q={}",
}


def suggestions(url, phrase):
    request = urllib.request.Request(
        url.format(urllib.parse.quote(phrase)), headers={"User-Agent": "Mozilla/5.0"}
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        data = json.loads(response.read().decode("utf-8", "replace"))
    return [item for item in data[1] if isinstance(item, str)]


def main():
    phrases = sys.argv[1:]
    if not phrases:
        print('Пример: python3 suggest.py "аудит сайта"', file=sys.stderr)
        return 2
    received = False
    for phrase in phrases:
        print(f"\n== {phrase} ==")
        for name, url in SOURCES.items():
            try:
                found = suggestions(url, phrase)
            except (OSError, ValueError, IndexError, KeyError, TypeError) as error:
                print(f"  {name}: не ответил ({error})", file=sys.stderr)
                continue
            received = received or bool(found)
            print(f"  {name}:")
            for item in found:
                print(f"    {item}")
    return 0 if received else 1


if __name__ == "__main__":
    sys.exit(main())
