"""What the jazz version says about each chord it proposes, in words a person without much theory can follow."""
from .harmony import QUALITIES, chord_name, in_key, sung_name

LEVELS = {1: "conservador", 2: "jazz", 3: "atrevido"}

# quality: (why it fits, what it does to the song, what to watch out for)
COLOURS = {
    "maj7": ("Le añade la séptima mayor: color de jazz sin cambiar su función.", "Suena más suave y abierto, sin añadir tensión.",
             "La séptima mayor roza con la raíz si alguien la canta o la toca arriba."),
    "maj9": ("Le añade la séptima mayor y la novena, porque dura lo suficiente para que se oigan.", "Suena amplio y brillante, sin añadir tensión.",
             "Son cinco notas: con muchos instrumentos puede sonar cargado."),
    "maj6": ("Le añade la sexta: da color sin rozar con la raíz.", "Suena cálido, a jazz clásico, y descansa bien.",
             "Tiene las mismas notas que un menor con séptima, así que el bajo debe dejar clara la raíz."),
    "min7": ("Le añade la séptima al acorde menor.", "Suena menos triste y más suelto.", None),
    "min9": ("Le añade la séptima y la novena al acorde menor, que aquí dura bastante.", "Suena más profundo, como suspendido en el aire.",
             "Son cinco notas: con muchos instrumentos puede sonar cargado."),
    "min6": ("Le añade la sexta al acorde menor.", "Suena nostálgico, con algo más de tensión que la séptima.",
             "Su sexta y su tercera tiran una de la otra, así que descansa menos."),
    "7": ("Le añade la séptima menor para que pida resolver.", "Crea tensión, con ganas de resolver.", None),
    "9": ("Ya tenía la novena; la séptima menor hace que pida resolver.", "Crea tensión con ganas de resolver, con un color más lleno que la séptima sola.", None),
    "7b9": ("Dominante con b9, porque resuelve a un acorde menor.", "Crea una tensión oscura, y el acorde menor llega con más fuerza.",
            "La b9 es áspera: si te suena dura, prueba la séptima sola."),
    "7sus4": ("Le añade la séptima al suspendido.", "Deja la tensión flotando, sin decidirse.", "No tiene tercera, así que empuja menos que la séptima sola."),
    "7#5": ("Le añade la séptima al aumentado, que resuelve una cuarta arriba.", "Crea una tensión brillante que tira hacia arriba.", None),
    "hdim7": ("Le añade la séptima al disminuido, como pide la tonalidad.", "Suena inestable, pero más suave que el disminuido solo.", None),
    "dim7": ("Disminuido completo, como acorde de paso.", "Suena inestable y pide moverse enseguida.", "Si dura mucho pierde el sentido de paso."),
}

# move: (what it does to the song, what to watch out for)
MOVES = {
    "suspended": ("La espera se alarga y la llegada se nota más.", "Mientras está suspendido no se oye si el acorde es mayor o menor."),
    "opened": ("Un acorde quieto respira a la mitad.", "Mientras está abierto no se oye si el acorde es mayor o menor."),
    "line": ("Se oye una voz que baja por dentro de un acorde que no se mueve.", "Si la canción ya tiene una línea en esa zona, pueden estorbarse."),
    "colour": ("Una nota sube medio tono y el acorde se vuelve más tenso y cinematográfico.", "Es un color fuerte: puede distraer si la voz está en su momento más delicado."),
    "ii-V": ("La llegada a la tónica se prepara en dos pasos.", "Los acordes cambian el doble de rápido en ese compás."),
    "minor-iv": ("La llegada suena más nostálgica.", None),
    "diminished": ("El bajo sube por semitonos y une los dos acordes.", "Es corto a propósito: si se alarga, suena a tensión sin resolver."),
    "inversion": ("El bajo camina hacia el acorde que sigue, casi sin cambiar la armonía.", "Necesita que el bajo se oiga; sin él no se nota."),
}


def why(quality: str, c: dict) -> str:
    """Why a chord of the song takes this quality."""
    if quality == "min6" and c["key"]["mode"] == "major":
        return "Subdominante menor con sexta: el color prestado del modo menor."
    if quality == "7sus4" and c["quality"] != "sus4":
        return "Suspende el dominante: la cuarta ocupa el lugar de la tercera."
    if quality == "maj9" and c["quality"] == "add9":
        return "Ya tenía la novena; la séptima mayor le da color de jazz."
    return COLOURS[quality][0]


def unanswered(quality: str, c: dict, following: dict | None) -> str | None:
    """A dominant leans on the chord a fourth above. If another one comes, the person should know."""
    if quality not in ("7", "9") or following is None or following["root"] is None or following["acts"] in ((c["root"] + 5) % 12, c["root"]):
        return None
    awaited = chord_name({"root": (c["root"] + 5) % 12, "quality": "maj"}, c["key"])
    return f"Esta tensión espera un {awaited} y llega {chord_name(following, c['key'])}, así que queda en el aire."


def outside(chords: list[dict], original: dict, key: dict) -> str | None:
    """The notes the chords bring from outside the key, if the original did not have them."""
    had = [] if original["root"] is None else [(original["root"] + step) % 12 for step in QUALITIES[original["quality"]][1]]
    names = [sung_name(60 + note, c, key)[:-1] for c in chords for note in sorted((c["root"] + step) % 12 for step in QUALITIES[c["quality"]][1])
             if note not in had and not in_key(note, key)]
    names = list(dict.fromkeys(names))
    return f"{listed(names)} no {'es' if len(names) == 1 else 'son'} de la tonalidad." if names else None


def degree(note: int, c: dict) -> str:
    """What a note is to a chord."""
    step, quality = (note - c["root"]) % 12, c["quality"]
    has = QUALITIES[quality][1]
    if step == 3:
        return "la #9" if 4 in has else "la tercera"
    if step == 5:
        return "la cuarta" if 5 in has or 4 not in has and 3 not in has else "la oncena"
    if step == 6:
        return "la quinta" if 6 in has and 7 not in has else "la #11"
    if step == 8:
        return "la quinta" if 8 in has else "la b13"
    if step == 9:
        return "la séptima" if quality == "dim7" else "la sexta"
    return {0: "la raíz", 1: "la b9", 2: "la segunda" if quality == "sus2" else "la novena", 4: "la tercera", 7: "la quinta", 10: "la séptima", 11: "la séptima mayor"}[step]


def beside(sung: list[tuple[int, dict]], several: bool, already: bool, key: dict) -> str:
    """How the held notes of the voice sit on the proposed chords."""
    if not sung:
        return "La voz no sostiene ninguna nota aquí."
    parts = list(dict.fromkeys(f"{sung_name(note, c, key)} ({degree(note, c)}{f' de {chord_name(c, key)}' if several else ''})" for note, c in sung))
    more = " y otras notas" if len(parts) > 3 else ""
    return (f"La voz sostiene {', '.join(parts[:3]) + more if more else listed(parts)}."
            + (" Alguna ya rozaba con el acorde original." if already else ""))


def listed(names: list[str]) -> str:
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} y {names[-1]}"
