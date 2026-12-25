"""A first jazz version of a song, worked out from its chords alone. It never hears the melody."""
from .harmony import QUALITIES, chord_name, key_at, numbered_bars

DOMINANTS = ("7", "9", "13", "7b9", "7#9", "7#5", "7#11", "7#5b9", "7sus4")
MINORS = ("min", "min7", "min9", "min6", "minmaj7", "minmaj9")
PLAIN = ("maj", "min", "dim", "aug", "add9", "sus2", "sus4")  # no sixth and no seventh
TENSIONS = ("9", "maj9", "min9", "add9", "7b9", "7#9", "7#5", "7#11", "13", "min9b5", "7#5b9", "maj7b5", "maj9#5", "minmaj9")
SIMPLE, COMPLEX = 0.25, 0.6  # share of the time with sevenths, sixths or tensions
APART = 2  # bars between two chords added only for movement, so the song stays recognisable


def chord(beat: float, root: int, quality: str, bass: int | None = None) -> dict:
    return {"beat": int(beat) if beat == int(beat) else beat, "root": root % 12, "quality": quality, "bass": None if bass is None or bass % 12 == root % 12 else bass % 12,
            "doubtful": False}


def acting_root(c: dict) -> int:
    """Gb/Ab and Ebm7/Ab are Ab7sus4 under other names."""
    return c["bass"] if hangs(c) and c["bass"] is not None else c["root"]


def hangs(c: dict) -> bool:
    """A dominant whose third is replaced by the fourth."""
    if c["quality"] in ("sus4", "7sus4"):
        return c["bass"] is None
    if c["bass"] is None:
        return False
    above = (c["bass"] - c["root"]) % 12
    return above == 2 and c["quality"] in ("maj", "add9", "maj6", "maj7", "maj9") or above == 5 and c["quality"] in ("min", "min7", "min9")


def segments(song: dict) -> list[dict]:
    """Each chord with its end, its key and its degree. The same chord written twice counts once."""
    out = []
    for c in song["chords"]:
        same = out and all(out[-1][k] == c[k] for k in ("root", "quality", "bass"))
        if not same:
            out.append(dict(c))
    for c, end in zip(out, [c["beat"] for c in out[1:]] + [len(song["beats"])]):
        c["end"], c["key"] = end, key_at(song["keys"], c["beat"])
        if c["root"] is not None:
            c["acts"] = acting_root(c)
            c["degree"] = (c["acts"] - c["key"]["tonic"]) % 12
    return out


def bolder(c: dict, quality: str) -> str | None:
    """Another colour over the same root, where its ninth belongs to the key. After Waters and Williams, MTO 16.3 (2010)."""
    if not in_key(c["root"] + 2, c["key"]):
        return None
    return {"maj7": "maj9#5", "maj9": "maj9#5", "min7": "minmaj9", "min9": "minmaj9"}.get(quality)


def is_tonic(c: dict) -> bool:
    return c["root"] is not None and c["degree"] == 0 and not hangs(c) and c["quality"] not in DOMINANTS


def is_dominant(c: dict) -> bool:
    """The dominant of the key, or a chord that stands in for it."""
    if c["root"] is None:
        return False
    if c["degree"] == 7:
        return c["quality"] not in MINORS or hangs(c)
    return c["degree"] == 11 and c["quality"] in ("dim", "dim7", "hdim7") or c["degree"] == 1 and c["quality"] in DOMINANTS


def is_subdominant(c: dict) -> bool:
    return c["root"] is not None and not hangs(c) and (
        c["degree"] == 5 or c["degree"] == 2 and c["quality"] not in ("maj", *DOMINANTS) or c["degree"] in (8, 10) and c["quality"] not in MINORS)


def with_seventh(c: dict, following: dict | None) -> str:
    """The seventh, or the ninth on long chords, that this chord takes where it stands."""
    quality, degree, major_key = c["quality"], c["degree"], c["key"]["mode"] == "major"
    followed = following is not None and following["root"] is not None
    resolves = followed and (c["root"] + 5 - following["acts"]) % 12 == 0
    to_minor = resolves and following["quality"] in (*MINORS, "hdim7", "min9b5")
    wide = c["end"] - c["beat"] >= 4 and c["bass"] is None
    if hangs(c):
        return "7sus4" if quality == "sus4" and (degree == 7 or resolves) else quality
    if quality in ("maj", "add9"):
        above = 0 if c["bass"] is None else (c["bass"] - c["root"]) % 12
        rests = (0, 1, 3, 5, 8) if major_key else (1, 3, 8)
        dominant = above == 10 or above != 11 and (
            degree not in (*rests, 0, 10) or degree == 10 and (not major_key or followed and is_tonic(following)))
        if dominant:
            # The ninth over a plain dominant sounded odd to a musician, so it stays only where the song has it.
            return "7b9" if to_minor and c["bass"] is None else "9" if quality == "add9" else "7"
        if degree == 0 and not major_key:
            return "7" if resolves else quality
        return "maj9" if quality == "add9" or wide else "maj7"
    if quality == "min":
        if major_key and degree == 5:
            return "min6"
        return "min9" if wide and degree in ((2, 9) if major_key else (0, 5)) else "min7"
    if quality == "dim":
        return "hdim7" if degree == (11 if major_key else 2) else "dim7"
    if quality == "aug":
        return "7#5" if resolves else quality
    return quality


WHY_SEVENTH = {
    "maj7": "Le añade la séptima mayor: color de jazz sin cambiar su función.",
    "maj9": "Le añade la séptima mayor y la novena, porque dura lo suficiente para que se oigan.",
    "min7": "Le añade la séptima al acorde menor.",
    "min9": "Le añade la séptima y la novena al acorde menor, que aquí dura bastante.",
    "min6": "Subdominante menor con sexta: el color prestado del modo menor.",
    "7": "Le añade la séptima menor para que pida resolver.",
    "9": "Ya tenía la novena; la séptima menor hace que pida resolver.",
    "7b9": "Dominante con b9, porque resuelve a un acorde menor.",
    "7sus4": "Le añade la séptima al suspendido.",
    "7#5": "Le añade la séptima al aumentado, que resuelve una cuarta arriba.",
    "hdim7": "Le añade la séptima al disminuido, como pide la tonalidad.",
    "dim7": "Disminuido completo, como acorde de paso.",
}


def analyse(song: dict) -> dict:
    """What the song already has, in the order a person would ask."""
    parts = segments(song)
    sounding = [c for c in parts if c["root"] is not None]
    total = sum(c["end"] - c["beat"] for c in sounding)

    def share(found):
        return sum(c["end"] - c["beat"] for c in found) / total if total else 0

    rich = [c for c in sounding if c["quality"] not in PLAIN or c["quality"] == "add9" or hangs(c) and c["bass"] is not None]
    pairs = [(a, b) for a, b in zip(parts, parts[1:]) if a["root"] is not None and b["root"] is not None]
    arrivals = [(a, b) for a, b in pairs if is_tonic(b) and a["acts"] != b["acts"]]
    walks = 0
    low = [c["root"] if c["bass"] is None else c["bass"] for c in sounding]
    for before, here, after in zip(low, low[1:], low[2:]):
        up, on = (here - before) % 12, (after - here) % 12
        walks += up in (1, 2) and on in (1, 2) or up in (10, 11) and on in (10, 11)
    sevenths = [c for c in sounding if c["quality"] in DOMINANTS]
    return {
        "parts": parts, "rich": share(rich),
        "level": "simple" if share(rich) < SIMPLE else "complex" if share(rich) >= COMPLEX else "medium",
        "tensions": sum(c["quality"] in TENSIONS for c in sounding),
        "with_bass": sum(c["bass"] is not None for c in sounding), "walks": walks,
        "plain": sum(c["quality"] in PLAIN and not (hangs(c) and c["bass"] is not None) for c in sounding), "total": len(sounding),
        "sevenths": len(sevenths),
        "resolved": sum((a["acts"] + 5 - b["acts"]) % 12 == 0 for a, b in pairs if a["quality"] in DOMINANTS),
        "arrivals": len(arrivals), "by_dominant": sum(is_dominant(a) for a, _ in arrivals),
        "by_subdominant": sum(is_subdominant(a) for a, _ in arrivals),
        "held": [c for c in sounding if len(filled_bars(song, c)) >= 2],
    }


def filled_bars(song: dict, c: dict) -> list[tuple[int, int]]:
    """Bars that open with this chord and keep it at least halfway, with the beat where it stops."""
    bar = song["beatsPerBar"]
    return [(first, min(last, c["end"])) for _, first, last in numbered_bars(song)
            if c["beat"] <= first and last - first == bar and min(last, c["end"]) - first >= max(2, (bar + 1) // 2)]


def in_key(note: int, key: dict) -> bool:
    return (note - key["tonic"]) % 12 in ((0, 2, 4, 5, 7, 9, 11) if key["mode"] == "major" else (0, 2, 3, 5, 7, 8, 10))


def split_in_two(before: dict | None, c: dict, after: dict | None, bar: int) -> bool:
    """A dominant that fills its bar before the tonic, with no subdominant ahead, has room for a ii-V."""
    if any(x is None or x["root"] is None for x in (c, after)) or not is_tonic(after):
        return False
    here = seen_from(c, after["key"])
    prepared = before is not None and before["root"] is not None and (
        before["acts"] == c["acts"] or is_subdominant(seen_from(before, after["key"])))
    return c["end"] - c["beat"] == bar and here["degree"] == 7 and is_dominant(here) and c["bass"] is None and not hangs(c) and not prepared


def seen_from(c: dict, key: dict) -> dict:
    """A chord just before a new key belongs to the key it leads to."""
    return {**c, "key": key, "degree": (c["acts"] - key["tonic"]) % 12}


def reharmonise(song: dict) -> dict:
    """Questions about the song with their answers, and changes a person can take or leave one by one.

    Each change holds the chords it writes and the beat where they stop. Where two write on the same beat, the later one in the list wins.
    """
    found = analyse(song)
    parts, bar = found["parts"], song["beatsPerBar"]
    half = max(1, bar // 2)
    changes: dict[int, dict] = {}
    bold = []

    def propose(kind, why, end, *chords):
        changes[chords[0]["beat"]] = {"beat": chords[0]["beat"], "end": end, "kind": kind, "why": why, "chords": list(chords)}

    last_added = -APART * bar
    settled = {}  # what each part turns into, for the changes that come back to it
    for i, c in enumerate(parts):
        if c["root"] is None:
            continue
        before = parts[i - 1] if i else None
        after = parts[i + 1] if i + 1 < len(parts) else None
        goes_on = after is not None and after["root"] is not None

        quality = with_seventh(c, after)
        moves = (before is not None and before["root"] == c["root"] and c["quality"] == "maj" and quality in ("maj7", "maj9")
                 and settled.get(i - 1) in ("maj7", "maj9") and c["bass"] is None and before["bass"] is None)
        if moves:
            quality = "maj6"
        settled[i] = quality
        if quality != c["quality"]:
            why = "Pasa a la sexta para que una voz se mueva mientras el acorde sigue." if moves else WHY_SEVENTH[quality]
            propose("seventh", why, c["end"], chord(c["beat"], c["root"], quality, c["bass"]))

        # One chord over two bars: one of them moves.
        bars = filled_bars(song, c)
        acts_dominant = quality in DOMINANTS
        moved = len(bars) >= 2 and not hangs(c) and c["quality"] not in ("dim", "dim7", "hdim7", "min9b5", "aug", "sus2", "sus4")
        if moved:
            for (one, one_end), (two, two_end) in zip(bars[::2], bars[1::2]):
                if acts_dominant:
                    propose("held", "Dura dos compases: el primero queda suspendido y el segundo trae la tercera, que resuelve.", c["end"],
                            chord(one, c["root"], "7sus4", c["bass"]), chord(two, c["root"], quality, c["bass"]))
                    continue
                if c["quality"] == "min" and c["bass"] is None and c["degree"] == (9 if c["key"]["mode"] == "major" else 0) and two_end - one == 8:
                    propose("held", "Dura dos compases: una voz baja por semitonos (fundamental, séptima mayor, séptima, sexta).", two_end,
                            *(chord(one + 2 * n, c["root"], q) for n, q in enumerate(("min", "minmaj7", "min7", "min6"))))
                    continue
                colour = bolder(c, quality)
                if colour:
                    bold.append(two)
                if colour and song.get("jazzBold"):
                    voice = "quinta" if colour == "maj9#5" else "séptima"
                    propose("held", f"Dura dos compases: el segundo cambia de color sobre la misma raíz. La {voice} sube medio tono y vuelve.", two_end,
                            chord(two, c["root"], colour, c["bass"]), chord(two + (two_end - two) // 2, c["root"], quality, c["bass"]))
                else:
                    sus = "sus4" if in_key(c["root"] + 5, c["key"]) else "sus2"
                    propose("held", f"Dura dos compases: el segundo se abre con {sus} y vuelve.", two_end,
                            chord(two, c["root"], sus, c["bass"]), chord(two + (two_end - two) // 2, c["root"], quality, c["bass"]))
        if not goes_on:
            continue

        length = c["end"] - c["beat"]
        if length < bar or c["quality"] in ("dim", "dim7", "hdim7", "aug") or c["acts"] == after["acts"]:
            continue
        stops = int(c["end"])  # chords can change halfway through a beat, but the ones added here enter on it
        tail, target, key = stops - half, after["acts"], after["key"]
        fifth = (target + 7) % 12
        arrives = is_tonic(after)
        minor = after["quality"] in (*MINORS, "hdim7", "min9b5")
        here = seen_from(c, key)
        # Em, E7, A would resolve before the song does: a minor chord already prepares the next one.
        spoils = c["acts"] == fifth and c["quality"] in (*MINORS, "min9b5")
        if arrives and is_dominant(here):
            if split_in_two(before, c, after, bar):
                second = "min7" if key["mode"] == "major" else "hdim7"
                propose("cadence", "Parte el dominante en dos: primero el segundo grado y luego el dominante, el ii-V del jazz.", c["end"],
                        chord(c["beat"], target + 2, second), chord(c["beat"] + bar - half, c["root"], quality))
        elif arrives and is_subdominant(here):
            if here["degree"] == 5 and c["quality"] in ("maj", "add9", "maj7", "maj9", "maj6") and c["bass"] is None and key["mode"] == "major":
                propose("cadence", "Llega a la tónica desde el subdominante: pasa por su versión menor antes de resolver.", c["end"],
                        chord(tail, c["root"], "min6"))
        elif arrives and not spoils:
            propose("cadence", "Llegaba a la tónica sin dominante ni subdominante: aquí lo prepara su dominante.", c["end"],
                    chord(tail, fifth, "7b9" if minor else "7"))
        # A dominant already asks for its own chord, and a chord over another bass is part of a bass line: both stay as they are.
        elif (found["level"] != "complex" and not moved and not spoils and not acts_dominant and c["bass"] is None and c["end"] - last_added >= APART * bar and after["bass"] is None and not hangs(after)
              and after["quality"] not in ("dim", "dim7", "hdim7", "aug")
              and in_key(target, key) and (target - key["tonic"]) % 12 != 11
              and not split_in_two(c, after, parts[i + 2] if i + 2 < len(parts) else None, bar)):
            if (target - c["root"]) % 12 == 2:
                propose("passing", "Los dos acordes están a un tono: un disminuido llena el paso del bajo.", c["end"],
                        chord(stops - 1, c["root"] + 1, "dim7"))
            else:
                propose("passing", "Acorde de paso: el dominante del acorde que sigue.", c["end"], chord(tail, fifth, "7b9" if minor else "7"))
            last_added = c["end"]

    # The original stays under each change, so leaving one out gives back what was there.
    base = [{k: c[k] for k in ("beat", "root", "quality", "bass", "doubtful")} for c in parts]
    listed = [changes[beat] for beat in sorted(changes)]
    return {"level": found["level"], "answers": answers(song, found), "base": base, "changes": listed, "bold": bold}


def played(plan: dict, kept: list[int] = ()) -> list[dict]:
    """The chords of the jazz version, without the changes the person left out."""
    at = {c["beat"]: c for c in plan["base"]}
    for change in plan["changes"]:
        if change["beat"] not in kept:
            for c in change["chords"]:
                at[c["beat"]] = {**c, "doubtful": at.get(c["beat"], c)["doubtful"]}
    out = []
    for beat in sorted(at):
        if not out or any(out[-1][k] != at[beat][k] for k in ("root", "quality", "bass")):
            out.append(at[beat])
    return out


def count(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def answers(song: dict, found: dict) -> list[dict]:
    if not found["total"]:
        return [{"question": "¿Ya tiene acordes complejos?", "answer": "No hay acordes escritos."}]
    percent = round(100 * found["rich"])
    level = {"simple": "Pocos", "medium": "Algunos", "complex": "Sí"}[found["level"]]
    colour = f"{level}: el {percent} % del tiempo suena un acorde con séptima, sexta o tensiones."
    if found["level"] == "complex":
        colour += " Por eso la versión jazz completa lo que falta y no añade acordes de paso."

    basses = "Ninguno lleva un bajo distinto de su raíz." if not found["with_bass"] else (
        f"{count(found['with_bass'], 'acorde lleva', 'acordes llevan')} otro bajo, y el bajo camina por grados "
        f"{count(found['walks'], 'vez', 'veces')}.")

    missing = (f"{count(found['plain'], 'acorde no tiene', 'acordes no tienen')} séptima, de {found['total']}. "
               if found["plain"] else "Todos la tienen. ")
    missing += ("No hay ningún acorde dominante con séptima." if not found["sevenths"] else
                f"Hay {count(found['sevenths'], 'dominante con séptima', 'dominantes con séptima')}; "
                f"{count(found['resolved'], 'resuelve', 'resuelven')} una cuarta arriba.")

    alone = found["arrivals"] - found["by_dominant"] - found["by_subdominant"]
    cadence = "La canción no vuelve a la tónica desde otro acorde." if not found["arrivals"] else (
        f"Llega {count(found['arrivals'], 'vez', 'veces')} a la tónica: {found['by_dominant']} desde el dominante, "
        f"{found['by_subdominant']} desde un subdominante y {alone} sin ninguno de los dos.")

    names = list(dict.fromkeys(chord_name(c, c["key"]) for c in found["held"]))
    held = "Ninguno dura dos compases completos." if not names else (
        f"{count(len(found['held']), 'vez', 'veces')}: {', '.join(names[:6])}{' y otros' if len(names) > 6 else ''}.")
    return [{"question": q, "answer": a} for q, a in (
        ("¿Ya tiene acordes complejos?", colour), ("¿Tiene acordes con bajo o de paso?", basses),
        ("¿Faltan séptimas?", missing), ("¿Resuelve con dominante o subdominante?", cadence),
        ("¿Se repite un acorde dos compases?", held))]


def jazz_song(song: dict, plan: dict) -> dict:
    """The song as the PDF and the text should show it."""
    return {**song, "title": f"{song['title']} (versión jazz)", "chords": played(plan, song.get("jazzKept", []))}
