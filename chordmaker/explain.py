"""What the jazz version says about each chord it proposes, in words a person without much theory can follow."""
from .harmony import QUALITIES, chord_name, in_key, sung_name
from .translate import joined, language, tr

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
    "13": ("Le añade la séptima y la trecena.", "Crea tensión con un color más dulce que la séptima sola.", "Deja fuera la novena, que en un dominante puede sonar rara."),
    "7#9": ("Dominante alterado con #9.", "Suena áspero y bluesero.", "Junta la tercera mayor con la menor: es un choque buscado, no para un momento delicado."),
    "7#5b9": ("Dominante alterado con b13 y b9.", "Es la tensión más oscura, y la resolución se siente como un alivio.", "Casi todo en él pide moverse: no lo alargues."),
    "7#11": ("Dominante con #11.", "Suena brillante y un poco flotante, menos terco que la séptima sola.", None),
    "min11": ("Le añade la séptima y la oncena al acorde menor.", "Suena abierto y moderno.", "Son varias notas: con muchos instrumentos puede sonar cargado."),
    "maj7#11": ("Le añade la séptima mayor y la oncena aumentada.", "Suena luminoso, como de película.", "Si la voz canta la quinta justo ahí, las dos notas rozan."),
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
    "tritone": ("El bajo baja por semitono hasta el acorde que sigue: es uno de los giros más reconocibles del jazz.", "Cambia el bajo de la canción: si tocas con un bajista, tiene que saberlo."),
    "leading": ("Empuja medio tono hacia arriba hasta el acorde que sigue, con más drama que un dominante.", "Es corto a propósito: si se alarga, suena a tensión sin resolver."),
    "diminished-down": ("El bajo baja por semitonos y une los dos acordes.", "Es corto a propósito: si se alarga, suena a tensión sin resolver."),
    "common": ("El acorde se oscurece un momento y vuelve, como una sombra que pasa.", "Se nota mucho si la voz está en una nota larga."),
    "walk": ("Se oye una línea de bajo que baja paso a paso.", "Necesita que el bajo se oiga; sin él no se nota."),
    "smooth": ("Los acordes se enlazan con más suavidad y el bajo canta su propia línea.", "Pesa menos que con la raíz abajo: no conviene donde la canción descansa."),
    "diminished": ("El bajo sube por semitonos y une los dos acordes.", "Es corto a propósito: si se alarga, suena a tensión sin resolver."),
    "inversion": ("El bajo camina hacia el acorde que sigue, casi sin cambiar la armonía.", "Necesita que el bajo se oiga; sin él no se nota."),
}


def why(quality: str, c: dict) -> str:
    """Why a chord of the song takes this quality."""
    if quality == "min6" and c["key"]["mode"] == "major":
        return tr("Subdominante menor con sexta: el color prestado del modo menor.")
    if quality == "7sus4" and c["quality"] != "sus4":
        return tr("Suspende el dominante: la cuarta ocupa el lugar de la tercera.")
    if quality == "maj9" and c["quality"] == "add9":
        return tr("Ya tenía la novena; la séptima mayor le da color de jazz.")
    return tr(COLOURS[quality][0])


def unanswered(quality: str, c: dict, following: dict | None) -> str | None:
    """A dominant leans on the chord a fourth above. If another one comes, the person should know."""
    if quality not in ("7", "9") or following is None or following["root"] is None or following["acts"] in ((c["root"] + 5) % 12, c["root"]):
        return None
    awaited = chord_name({"root": (c["root"] + 5) % 12, "quality": "maj"}, c["key"])
    return tr("Esta tensión espera un {awaited} y llega {comes}, así que queda en el aire.", awaited=awaited, comes=chord_name(following, c["key"]))


TENSIONS = {2: "la novena", 5: "la oncena", 6: "la oncena aumentada", 9: "la sexta o trecena", 10: "la séptima", 11: "la séptima mayor"}
NUMERALS = {"major": {0: "I", 2: "II", 4: "III", 5: "IV", 7: "V", 9: "VI", 11: "VII"}, "minor": {0: "I", 2: "II", 3: "III", 5: "IV", 7: "V", 8: "VI", 10: "VII"}}


def degree_of(root: int, minor: bool, key: dict) -> str:
    """The chord by its name and, in the key, by its numeral: Dm (ii)."""
    name = chord_name({"root": root, "quality": "min" if minor else "maj"}, key)
    numeral = NUMERALS[key["mode"]].get((root - key["tonic"]) % 12)
    return f"{name} ({numeral.lower() if minor else numeral})" if numeral else name


def numeral_of(c: dict, following: dict) -> str | None:
    """V7/ii: a dominant named by the chord it leads to."""
    numeral = NUMERALS[following["key"]["mode"]].get((following["acts"] - following["key"]["tonic"]) % 12)
    return f"V7/{numeral.lower() if following['quality'].startswith('min') or following['quality'] == 'hdim7' else numeral}" if numeral else None


def altered(quality: str, target: int, minor: bool) -> str:
    """Where the altered notes of a dominant go when it resolves."""
    goes = {"b9": "La b9 baja medio tono a la quinta del acorde que sigue.", "#9": "La #9 baja hasta la quinta del acorde que sigue.",
            "b13": "La b13 se queda como tercera del acorde que sigue." if minor else "La #5, o b13, sube medio tono a la tercera del acorde que sigue.",
            "#11": "La #11 baja medio tono a la raíz del acorde que sigue."}
    notes = {"7b9": ("b9",), "7#9": ("#9",), "7#5": ("b13",), "7#11": ("#11",), "7#5b9": ("b13", "b9")}[quality]
    return joined(*(tr(goes[n]) for n in notes))


def link(c: dict, following: dict, key: dict) -> str | None:
    """How the notes of a chord reach the next one: which stay and which move by semitone. Leading notes go up and the rest go down, if both ways are open."""
    if c["root"] is None or following["root"] is None:
        return None
    ours, theirs = ([(x["root"] + step) % 12 for step in QUALITIES[x["quality"]][1]] for x in (c, following))
    name = lambda note, x: sung_name(60 + note, x, key)[:-1]
    stay = [name(n, c) for n in ours if n in theirs]
    moves = {}
    for n in ours:
        ways = (1, -1) if (n - c["root"]) % 12 in (4, 8, 11) else (-1, 1)
        way = next((w for w in ways if n not in theirs and (n + w) % 12 in theirs and (n + w) % 12 not in moves), None)
        if way:
            moves[(n + way) % 12] = tr("{note} sube a {goal}" if way == 1 else "{note} baja a {goal}", note=name(n, c), goal=name((n + way) % 12, following))
    said = [*([tr("{notes} sigue sonando" if len(stay) == 1 else "{notes} siguen sonando", notes=listed(stay))] if stay else []), *list(moves.values())[:3]]
    return tr("Hacia {chord}: {moves}.", chord=chord_name(following, key), moves=listed(said, clauses=True)) if said else None


def outside(chords: list[dict], original: dict, key: dict) -> str | None:
    """The notes the chords bring from outside the key, if the original did not have them."""
    had = [] if original["root"] is None else [(original["root"] + step) % 12 for step in QUALITIES[original["quality"]][1]]
    names = [sung_name(60 + note, c, key)[:-1] for c in chords for note in sorted((c["root"] + step) % 12 for step in QUALITIES[c["quality"]][1])
             if note not in had and not in_key(note, key)]
    names = list(dict.fromkeys(names))
    return tr("{notes} no es de la tonalidad." if len(names) == 1 else "{notes} no son de la tonalidad.", notes=listed(names)) if names else None


def degree(note: int, c: dict) -> str:
    """What a note is to a chord."""
    step, quality = (note - c["root"]) % 12, c["quality"]
    has = QUALITIES[quality][1]
    if step == 3:
        return tr("la #9" if 4 in has else "la tercera")
    if step == 5:
        return tr("la cuarta" if 4 not in has and 3 not in has else "la oncena")
    if step == 6:
        return tr("la quinta" if 6 in has and 7 not in has else "la #11")
    if step == 8:
        return tr("la quinta" if 8 in has and 10 not in has else "la b13")
    if step == 9:
        return tr("la séptima" if quality == "dim7" else "la sexta")
    return tr({0: "la raíz", 1: "la b9", 2: "la segunda" if quality == "sus2" else "la novena", 4: "la tercera", 7: "la quinta", 10: "la séptima", 11: "la séptima mayor"}[step])


def beside(sung: list[tuple[int, dict]], several: bool, already: bool, key: dict) -> str:
    """How the held notes of the voice sit on the proposed chords."""
    if not sung:
        return tr("La voz no sostiene ninguna nota aquí.")
    parts = list(dict.fromkeys(tr("{note} ({degree} de {chord})" if several else "{note} ({degree})", note=sung_name(note, c, key), degree=degree(note, c), chord=chord_name(c, key))
                               for note, c in sung))
    held = listed(parts) if len(parts) <= 3 else tr("{notes} y otras notas", notes=tr(", ").join(parts[:3]))
    return joined(tr("La voz sostiene {notes}.", notes=held), already and tr("Alguna ya rozaba con el acorde original."))


def listed(names: list[str], clauses: bool = False) -> str:
    """As many names as there are, or whole clauses, which Chinese does not join in the same way."""
    if clauses and language.get() == "zh":
        return "，".join(names)
    return names[0] if len(names) == 1 else tr("{names} y {last}", names=tr(", ").join(names[:-1]), last=names[-1])
