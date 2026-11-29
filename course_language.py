"""Resolve language fields only. Never compose editable prose into built-in rules."""
import re

from kb import KBError


def tag(value):
    if not isinstance(value, str) or len(value) > 63 or not re.fullmatch(
            r'[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*', value):
        raise KBError('INVALID_LANGUAGE', '请提供简短语言标签，例如 zh-Hans、en 或 ja')
    return value


def resolve(prefs, requested=None, confirmed=None, comments=None):
    saved = {}
    legacy = set()
    for line in prefs.get('text', '').splitlines():
        # Unambiguous standalone declarations only. Never classify arbitrary prose.
        old = re.fullmatch(r'[-*]?\s*(?:Teaching language|授课语言)\s*[:：]\s*(English|英文|英语|简体中文|中文|Japanese|日本語|日语|French|法语)\s*[.。]?',
                           line.strip(), re.I)
        if old:
            value = old[1].lower()
            legacy.add('en' if value in ('english','英文','英语') else
                       'ja' if value in ('japanese','日本語','日语') else
                       'fr' if value in ('french','法语') else 'zh-Hans')
        marker = re.fullmatch(r'<!-- (course|comment)-language:\s*(.*?)\s*-->', line.strip())
        if marker:
            key, value = marker.groups()
            if key in saved:
                raise KBError('INVALID_LANGUAGE', '同类语言标记只能出现一次')
            saved[key] = tag(value)
    if 'course' not in saved and len(legacy) == 1:
        saved['course'] = legacy.pop()
    for value in (requested, confirmed, comments):
        if value is not None:
            tag(value)
    prose, source = next((v, k) for v, k in (
        (requested, 'request'), (confirmed, 'confirmed'), (saved.get('course'), 'file'),
        ('zh-Hans', 'default')) if v is not None)
    return {'prose_language': prose, 'comment_language': comments or saved.get('comment') or prose,
            'source': source}
