"""Which language a song is in, from the letters that sound in it."""
import re
import unicodedata
from collections import Counter

# The ones Qwen3-ASR knows, by the name it gives them, and how the person sees them.
NAMES = {
    "es": ("Spanish", "Español"), "en": ("English", "Inglés"), "ko": ("Korean", "Coreano"), "zh": ("Chinese", "Chino"), "ja": ("Japanese", "Japonés"),
    "pt": ("Portuguese", "Portugués"), "fr": ("French", "Francés"), "it": ("Italian", "Italiano"), "de": ("German", "Alemán"), "yue": ("Cantonese", "Cantonés"),
    "ar": ("Arabic", "Árabe"), "cs": ("Czech", "Checo"), "da": ("Danish", "Danés"), "el": ("Greek", "Griego"), "fa": ("Persian", "Persa"), "fi": ("Finnish", "Finés"),
    "fil": ("Filipino", "Filipino"), "hi": ("Hindi", "Hindi"), "hu": ("Hungarian", "Húngaro"), "id": ("Indonesian", "Indonesio"), "mk": ("Macedonian", "Macedonio"),
    "ms": ("Malay", "Malayo"), "nl": ("Dutch", "Neerlandés"), "pl": ("Polish", "Polaco"), "ro": ("Romanian", "Rumano"), "ru": ("Russian", "Ruso"),
    "sv": ("Swedish", "Sueco"), "th": ("Thai", "Tailandés"), "tr": ("Turkish", "Turco"), "vi": ("Vietnamese", "Vietnamita"),
}
# How much of the song has to be in a writing for its language to win. Songs often have some English in between.
WRITINGS = (("HIRAGANA", "ja", 0.1), ("KATAKANA", "ja", 0.1), ("HANGUL", "ko", 0.2), ("CJK", "zh", 0.2), ("CYRILLIC", "ru", 0.3), ("GREEK", "el", 0.3),
            ("ARABIC", "ar", 0.3), ("THAI", "th", 0.3), ("DEVANAGARI", "hi", 0.3))
# Short words that are everywhere in one language and hardly in the others.
COMMON = {
    "es": "que de la el y no en los te mi un una por con se me tu es lo si las yo pero como para más ya sé del sin quiero cuando",
    "en": "the and you i to a it my me of in that is on your for be so but with this what when can't don't i'm just all love we",
    "pt": "que não de o a e você eu em um uma meu é pra por com se te mais do da no na os as minha seu mas quando",
    "fr": "je de la le et les pas que tu un une est dans pour mon moi des ce qui sur ma ne en toi mais plus nous vous",
    "it": "che di non la il e un una per mi ti sono con è io tu se ma più del della come lo questo amore gli nel ho",
    "de": "ich und die der du nicht das ist es ein mir mich wir in zu so auf mit dich wenn war sie den was für",
    "nl": "ik de het een en je niet van dat is in mijn met voor maar op wat zo jij als me er aan",
    "sv": "jag och att det är en du i som på inte för med har mig dig så vi av den om när",
    "pl": "nie i w na się to że jest z jak do ja mnie ty co mi tak ale już cię",
    "tr": "bir ve ben sen bu ne de da için gibi beni seni çok var yok aşk o ama daha",
    "id": "aku kau yang di dan ini itu tak ku cinta dengan untuk tidak dari kamu akan ada hati",
    "ro": "și nu să că în de la mă te o eu e mai un pe cu ce dar sunt din",
    "fil": "ang ng sa ako na ko mo ka ikaw at hindi ay kung pa lang mga akin",
    "vi": "anh em không là và có một yêu tôi người đã những cho trong này",
}
SHARED = Counter(word for words in COMMON.values() for word in words.split())


def guess(sounds: str) -> str | None:
    """The code of the likeliest language, or None if there is hardly anything to go by."""
    letters = [c for c in sounds if unicodedata.category(c)[0] == "L"]
    if len(letters) < 12:
        return None
    kinds = Counter(unicodedata.name(c, "?").split(" ")[0] for c in letters)
    for writing, code, share in WRITINGS:
        if kinds[writing] >= share * len(letters):
            return code
    words = Counter(re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)?", sounds.lower()))
    # A word that several languages use says less about each.
    scores = {code: sum(words[word] / SHARED[word] for word in common.split()) for code, common in COMMON.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] >= 2 else None
