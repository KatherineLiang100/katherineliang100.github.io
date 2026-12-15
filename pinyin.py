"""Spell reviewed Mandarin syllables in Hanyu Pinyin without changing their tones."""

from unicodedata import normalize


INITIALS = dict(zip(
    "ㄅㄆㄇㄈㄉㄊㄋㄌㄍㄎㄏㄐㄑㄒㄓㄔㄕㄖㄗㄘㄙ",
    "b p m f d t n l g k h j q x zh ch sh r z c s".split(),
))

# Finals beginning with a medial have a different spelling without an initial.
MEDIAL_FINALS = {
    "ㄧ": ("i", "yi"), "ㄧㄚ": ("ia", "ya"), "ㄧㄛ": ("io", "yo"),
    "ㄧㄝ": ("ie", "ye"), "ㄧㄞ": ("iai", "yai"), "ㄧㄠ": ("iao", "yao"),
    "ㄧㄡ": ("iu", "you"), "ㄧㄢ": ("ian", "yan"), "ㄧㄣ": ("in", "yin"),
    "ㄧㄤ": ("iang", "yang"), "ㄧㄥ": ("ing", "ying"),
    "ㄨ": ("u", "wu"), "ㄨㄚ": ("ua", "wa"), "ㄨㄛ": ("uo", "wo"),
    "ㄨㄞ": ("uai", "wai"), "ㄨㄟ": ("ui", "wei"), "ㄨㄢ": ("uan", "wan"),
    "ㄨㄣ": ("un", "wen"), "ㄨㄤ": ("uang", "wang"), "ㄨㄥ": ("ong", "weng"),
    "ㄩ": ("ü", "yu"), "ㄩㄝ": ("üe", "yue"), "ㄩㄢ": ("üan", "yuan"),
    "ㄩㄣ": ("ün", "yun"), "ㄩㄥ": ("iong", "yong"),
}
SIMPLE_FINALS = dict(zip(
    "ㄚㄛㄜㄝㄞㄟㄠㄡㄢㄣㄤㄥㄦ",
    "a o e ê ai ei ao ou an en ang eng er".split(),
))
TONES = {"": "\u0304", "ˉ": "\u0304", "ˊ": "\u0301",
         "ˇ": "\u030c", "ˋ": "\u0300", "˙": ""}


def zhuyin_to_pinyin(reading):
    """Convert one Zhuyin syllable, including its written citation tone."""
    tone = ""
    if reading.startswith("˙"):
        tone, reading = reading[0], reading[1:]
    elif reading and reading[-1] in "ˉˊˇˋ˙":
        reading, tone = reading[:-1], reading[-1]

    initial = INITIALS.get(reading[:1], "")
    final = reading[1:] if initial else reading
    if not final and initial in {"zh", "ch", "sh", "r", "z", "c", "s"}:
        ending = "i"
    elif final in MEDIAL_FINALS:
        combined, standalone = MEDIAL_FINALS[final]
        ending = combined if initial else standalone
        if initial in {"j", "q", "x"}:
            ending = ending.replace("ü", "u")
    elif final in SIMPLE_FINALS:
        ending = SIMPLE_FINALS[final]
    else:
        raise ValueError(f"Unsupported Zhuyin syllable: {reading!r} ({tone!r})")

    syllable = initial + ending
    if tone == "˙":
        return syllable
    # a and e take priority, then the o in ou, otherwise the last vowel (iu/ui).
    for vowel in ("aeo" if "ou" in syllable else "ae"):
        if vowel in syllable:
            index = syllable.index(vowel)
            break
    else:
        index = max(syllable.rfind(vowel) for vowel in "iouüê")
    return normalize("NFC", syllable[:index + 1] + TONES[tone] + syllable[index + 1:])
