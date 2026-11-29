"""Resolve language fields only. Never compose editable prose into built-in rules."""
import re

from kb import KBError

LEGACY_NAMES = {
    'english': 'en', '英文': 'en', '英语': 'en', '简体中文': 'zh-Hans',
    '中文': 'zh-Hans', 'simplified chinese': 'zh-Hans', 'japanese': 'ja',
    '日本語': 'ja', '日语': 'ja', 'french': 'fr', '法语': 'fr',
}


def tag(value):
    if not isinstance(value, str) or len(value) > 63 or not re.fullmatch(
            r'[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*', value):
        raise KBError('INVALID_LANGUAGE', '请提供简短语言标签，例如 zh-Hans、en 或 ja')
    return value


def resolve(prefs, requested=None, confirmed=None, comments=None):
    saved = {}
    legacy: dict[str, set[str]] = {'course': set(), 'comment': set()}
    unresolved = set()
    for line in prefs.get('text', '').splitlines():
        # Unambiguous standalone declarations only. Never classify arbitrary prose.
        old = re.fullmatch(r'[-*]?\s*(Teaching language|授课语言|Comment language|注释语言)\s*[:：]\s*(.*?)[.。]?',
                           line.strip(), re.I)
        if old:
            key = 'course' if old[1].lower() in ('teaching language', '授课语言') else 'comment'
            value = LEGACY_NAMES.get(old[2].strip().lower())
            if value:
                legacy[key].add(value)
            elif old[2].strip().lower() not in (
                    'simplified chinese, consistent with the built-in course rules',
                    'same as the selected teaching language unless explicitly specified'):
                unresolved.add(key)
        marker = re.fullmatch(r'<!-- (course|comment)-language:\s*(.*?)\s*-->', line.strip())
        if marker:
            key, value = marker.groups()
            if key in saved:
                raise KBError('INVALID_LANGUAGE', '同类语言标记只能出现一次')
            saved[key] = tag(value)
    for key, values in legacy.items():
        override = requested or confirmed if key == 'course' else comments
        if key in saved or override:
            continue
        if len(values) > 1:
            raise KBError('LANGUAGE_CONFLICT', f'{key} 语言声明冲突，请确认语言')
        if len(values) == 1:
            saved.setdefault(key, next(iter(values)))
        elif key in unresolved:
            raise KBError('UNRESOLVED_LANGUAGE', f'{key} 语言声明无法解析，请确认语言')
    for value in (requested, confirmed, comments):
        if value is not None:
            tag(value)
    prose, source = next((v, k) for v, k in (
        (requested, 'request'), (confirmed, 'confirmed'), (saved.get('course'), 'file'),
        ('zh-Hans', 'default')) if v is not None)
    return {'prose_language': prose, 'comment_language': comments or saved.get('comment') or prose,
            'source': source}
