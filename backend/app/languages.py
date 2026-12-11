"""Kontent tillari: yaratiladigan matn, ovoz va subtitrlar shu tillardan birida bo'ladi.

Ro'yxat ochiq: API istalgan BCP-47 kodini qabul qiladi, bu yerda faqat
interfeysda ko'rsatiladigan tayyor variantlar.
"""

CONTENT_LANGUAGES: dict[str, str] = {
    "uz": "O'zbekcha",
    "ru": "Русский",
    "en": "English",
    "tr": "Türkçe",
    "kk": "Қазақша",
    "ky": "Кыргызча",
    "tg": "Тоҷикӣ",
    "ar": "العربية",
    "de": "Deutsch",
    "fr": "Français",
    "es": "Español",
    "hi": "हिन्दी",
    "zh": "中文",
    "ja": "日本語",
    "ko": "한국어",
}


def language_name(code: str) -> str:
    return CONTENT_LANGUAGES.get(code, code)
