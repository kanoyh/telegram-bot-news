import re

HIGH_KEYWORDS = [
    "авария", "пожар", "происшествие", "смерт", "убийств", "катастроф",
    "наводнен", "землетрясен", "взрыв", "теракт", "нападени",
    "задержа", "арест", "уголов", "полиц", "ФСБ", "следств",
    "митинг", "протест", "эвакуац", "карантин", "эпидем",
    "авари", "столкновен", "пострада", "жертв", "погиб",
    "шторм", "ураган", "град", "сильн", "рекорд",
]

MEDIUM_KEYWORDS = [
    "открыти", "запуск", "старт", "завершен", "побед",
    "наград", "преми", "фестивал", "концерт", "спорт",
    "выбор", "голосован", "решени", "закон", "указ",
    "инвест", "проект", "развити", "ремонт", "строя",
    "проблем", "кризис", "нехватк", "рост", "снижен",
]

LOW_KEYWORDS = [
    "погод", "прогноз", "реклам", "объявлен", "анонс",
    "совет", "рекомендац", "обзор", "интервью", "мнени",
]

def calculate_importance(title: str, summary: str = "", has_image: bool = False) -> int:
    text = f"{title} {summary}".lower()

    score = 50

    for kw in HIGH_KEYWORDS:
        if kw in text:
            score += 15
            break

    for kw in MEDIUM_KEYWORDS:
        if kw in text:
            score += 8
            break

    for kw in LOW_KEYWORDS:
        if kw in text:
            score -= 10
            break

    if has_image:
        score += 10

    exclamation_count = title.count("!") + title.count("«")
    if exclamation_count >= 2:
        score += 5

    caps_words = len(re.findall(r'\b[А-ЯЁA-Z]{3,}\b', title))
    score += caps_words * 2

    all_caps = title.isupper() and len(title) > 10
    if all_caps:
        score += 10

    score = max(0, min(100, score))

    return score

def get_importance_label(score: int) -> str:
    if score >= 75:
        return "🔴 Важно"
    elif score >= 50:
        return "🟡 Обычная"
    else:
        return "⚪ Спокойная"

def should_publish(score: int, threshold: int = 40) -> bool:
    return score >= threshold
