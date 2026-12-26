"""More ways of writing a chord: what jazz would try there, each only where the chords around it, and the voice, leave room."""
from . import explain
from .harmony import QUALITIES, in_key, sung_name
from .melody import seconds_at
from .roles import DOMINANTS, HELD, MINORS, SINGABLE, chord, filled_bars, hangs, is_dominant, is_tonic, seen_from
from .translate import joined, tr

FAR = 8  # bars between two tritone substitutions that the app recommends
MOST = 6  # options in one place; more would be a list to study, not a choice
STILL = ("dim", "dim7", "hdim7", "min9b5", "aug")  # chords that already ask to move
LOWER = {"maj9": "maj7", "min9": "min7", "min11": "min7", "add9": "maj", "9": "7"}  # without the ninth, for a chord with another note in the bass

# What a sung note is to a chord, and the quality that takes it in. By ear, a dominant gets no ninth that the song does not have.
SUNG = {"maj": {2: "maj9", 6: "maj7#11", 9: "maj6", 11: "maj7"}, "min": {2: "min9", 5: "min11", 9: "min6", 10: "min7"}, "7": {2: None, 5: "7sus4", 9: "13", 10: "7"}}


def option(name: str, level: int, why: str, end: float, *chords: dict, move: str | None = None, limit: str | None = None) -> dict:
    """One way of writing a place. `move` says what several chords do together; otherwise the chord speaks for itself."""
    effect, usual = explain.MOVES[move] if move else explain.COLOURS[chords[0]["quality"]][1:]
    return {"id": name, "level": level, "end": end, "chords": list(chords), "why": why, "effect": tr(effect), "limits": limit or usual and tr(usual)}


def dominant(root: int, beat: float, end: float, minor: bool, why: str) -> list[dict]:
    """Ways of leading to the chord a fourth above this root. The third of the suspended one is missing, so it asks for less."""
    altered = option("7b9", 2, joined(why, tr("Lleva b9 porque resuelve a un acorde menor.")), end, chord(beat, root, "7b9"))
    plain = option("7", 2, why, end, chord(beat, root, "7"))
    return [*([altered, plain] if minor else [plain]), option("7sus4", 2, joined(why, tr("Va suspendido, para llegar con más calma.")), end, chord(beat, root, "7sus4"))]


def is_minor(c: dict) -> bool:
    return c["quality"] in (*MINORS, "hdim7", "min9b5")


def movement(a: dict, b: dict) -> int:
    """How far the notes of one chord travel to those of the next, in semitones, each by its shortest way."""
    first, second = ([(c["root"] + step) % 12 for step in QUALITIES[c["quality"]][1]] for c in (a, b))
    return sum(min(min((x - y) % 12, (y - x) % 12) for x in first) for y in second)


def low(c: dict) -> int:
    return c["root"] if c["bass"] is None else c["bass"]


def step_between(a: int, b: int) -> int:
    """1 or 2 semitones up, -1 or -2 down, or 0 if the two notes are further apart."""
    up = (b - a) % 12
    return up if up in (1, 2) else up - 12 if up in (10, 11) else 0


def leaning(song: dict, melody: list[dict], start: float, end: float) -> list[int]:
    """The notes the voice rests on between two beats, the longest first: they last a whole beat, or they enter on one."""
    if not melody:
        return []
    first, last = seconds_at(song, start), seconds_at(song, end)
    beat = (last - first) / (end - start)
    found = {}
    for n in melody:
        lasts = min(last, n["end"]) - max(first, n["start"])
        if lasts >= HELD and (lasts >= 0.9 * beat or min(abs(n["start"] - t) for t in song["beats"]) < 0.12):
            found[n["note"]] = found.get(n["note"], 0) + lasts
    return sorted(found, key=lambda note: -found[note])


def sung_tension(song: dict, c: dict, quality: str, melody: list[dict]) -> dict | None:
    """A note outside the triad that the voice rests on, if it is a tension of this chord and not a clash."""
    family = "7" if quality in ("7", "7b9") else "maj" if c["quality"] in ("maj", "maj7", "maj6", "add9", "maj9") else "min" if c["quality"] in ("min", "min7", "min9") else None
    if family is None or hangs(c):
        return None
    for note in leaning(song, melody, c["beat"], c["end"]):
        step = (note - c["root"]) % 12
        if step in SUNG[family] and in_key(note, c["key"]):
            return {"note": note, "step": step, "quality": SUNG[family][step], "name": tr(explain.TENSIONS[step])}
    return None


def add(song: dict, parts: list[dict], settled: dict[int, str], places: dict[float, dict], level: int, melody: list[dict]) -> list[dict]:
    """Put these ideas into the places that exist, and open others where the original stays unless the person picks one.

    Returns the tritone substitutions and the altered dominants where the song has its own dominant: those may be recommended.
    """
    bar, half, bold = song["beatsPerBar"], max(1, song["beatsPerBar"] // 2), []

    def offer(kind: str, beat: float, *options: dict):
        options = [{**o, "idea": True} for o in options if o["level"] <= level]
        if beat not in places:
            # Inside a place that already moves there is no room for another one.
            if not options or any(p["beat"] < beat < o["end"] and any(c["beat"] > p["beat"] for c in o["chords"]) for p in places.values() for o in p["options"][:1] if "optional" not in p):
                return
            places[beat] = {"beat": beat, "kind": kind, "options": [], "optional": True}
        there = places[beat]["options"]
        written = lambda o: [(c["beat"], c["root"], c["quality"], c["bass"]) for c in o["chords"]]
        for o in options:
            if o["id"] not in [x["id"] for x in there] and written(o) not in [written(x) for x in there]:
                there.append(o)

    for i, c in enumerate(parts):
        if c["root"] is None:
            continue
        before, after = (parts[i + d] if 0 <= i + d < len(parts) and parts[i + d]["root"] is not None else None for d in (-1, 1))
        quality, beat, end, key = settled[i], c["beat"], c["end"], c["key"]
        length = end - beat

        # The ninth, the eleventh or the thirteenth: where the chord lasts long enough, or where the voice already sings it.
        sung = sung_tension(song, c, quality, melody)
        wide = length >= 4 and c["bass"] is None
        tensions = []
        if c["quality"] in ("min", "min7", "min9") and in_key(c["root"] + 5, key) and in_key(c["root"] + 2, key) and wide:
            tensions.append(("min11", tr("La oncena es de la tonalidad y queda a un tono de la tercera, así que no roza.")))
        if c["quality"] in ("maj", "maj7", "maj9") and quality not in DOMINANTS and in_key(c["root"] + 6, key) and wide:
            tensions.append(("maj7#11", tr("En este grado la oncena natural rozaría con la tercera; la aumentada es de la tonalidad y no roza.")))
        if sung and sung["quality"] and c["bass"] is None:
            why = tr("La voz se apoya en {note}, {tension} de este acorde: aquí el acorde la hace suya.", note=sung_name(sung["note"], c, key), tension=sung["name"])
            tensions = [(sung["quality"], why), *((q, w) for q, w in tensions if q != sung["quality"])]
        offer("seventh", beat, *(option(q, 1 if q in ("maj7", "maj9", "maj6", "min7", "min9", "min6") else 2, why, end, chord(beat, c["root"], q))
                                 for q, why in tensions if q != c["quality"]))
        if after is None or c["acts"] == after["acts"]:
            continue

        target, minor, home = after["acts"], is_minor(after), after["key"]
        arrives, here = is_tonic(after), seen_from(c, home)
        fifth = (target + 7) % 12
        resolves = quality in DOMINANTS and c["acts"] == fifth and not hangs(after)
        stops = int(end)
        mid = beat + length - half

        if resolves and not hangs(c) and c["bass"] is None and c["quality"] in ("maj", "add9", "7", "9", "13", "7b9"):
            prepared = before is not None and before["acts"] == (target + 2) % 12
            second = "hdim7" if minor else "min7"
            to = explain.degree_of(target, minor, home)
            if length == bar and not prepared and not arrives:
                offer("cadence", beat, option("ii-V", 2, tr("Este dominante lleva a {chord}. Se parte en dos: primero su segundo grado y luego él, un II–V hacia ese acorde.", chord=to), end,
                                              chord(beat, target + 2, second), chord(mid, c["root"], quality), move="ii-V"))
            if c["quality"] in ("maj", "7") and not minor and in_key(c["root"] + 9, home):
                offer("seventh", beat, option("13", 2, tr("La trecena es de la tonalidad y se queda como tercera del acorde que sigue."), end, chord(beat, c["root"], "13")))
            sub = target + 1
            if prepared or length < 4:
                shape = [chord(beat, sub, "7")]
            else:
                first = chord(beat, target + 2, second) if length == bar else chord(beat, c["root"], quality)
                shape = [first, chord(mid, sub, "7")]
            how = ("Cambia el dominante por el que está a tres tonos." if len(shape) == 1 else
                   "Parte el dominante en dos: primero su segundo grado y luego el que está a tres tonos." if length == bar else
                   "Parte el dominante en dos: primero suena él y luego el que está a tres tonos.")
            why = joined(tr(how), tr("Los dos dominantes comparten la tercera y la séptima, que son las que resuelven, y el bajo baja por semitono."))
            swap = after["bass"] is None and option("tritone", 3, why, end, *shape, move="tritone")
            if swap:
                offer("cadence", beat, swap)
            if swap and beat in places and (prepared or len(shape) > 1):
                bold.append({"place": places[beat], "id": "tritone", "beat": shape[-1]["beat"]})
            for q in (("7#5b9", "7#9") if minor else ("7b9", "7#5", "7#11")):
                if q != c["quality"]:
                    offer("seventh", beat, option(q, 3, explain.altered(q, target, minor), end, chord(beat, c["root"], q)))
                    if beat in places:
                        bold.append({"place": places[beat], "id": q, "beat": beat})

        # An inversion of the whole chord, when it turns two leaps of the bass into steps.
        lands = before is not None and is_dominant(before) and is_tonic(c)
        if before is not None and c["bass"] is None and length >= 2 and c["quality"] not in STILL and not hangs(c) and not lands:
            for step in QUALITIES[c["quality"]][1][1:3]:
                one, two = step_between(low(before), (c["root"] + step) % 12), step_between((c["root"] + step) % 12, low(after))
                if one * two > 0 and not hangs(before):
                    offer("seventh", beat, option("smooth", 2, tr("Con esta inversión el bajo camina por grados desde el acorde anterior hasta el siguiente, en lugar de saltar."), end,
                                                  chord(beat, c["root"], LOWER.get(quality, quality), c["root"] + step), move="smooth"))
                    break
        if length < bar or c["quality"] in STILL or hangs(c) or c["bass"] is not None or after["bass"] is not None:
            continue

        tone_up = (target - c["root"]) % 12 == 2
        tail = stops - half
        enters = next((b for b in (tail, stops - 1) if b in places and "optional" not in places[b]), stops - 1 if tone_up else tail)
        if enters <= beat:
            continue
        third = c["root"] + QUALITIES[c["quality"]][1][1]
        plain = LOWER.get(quality, quality)
        down = c["root"] - (1 if in_key(c["root"] - 1, home) else 2)
        ways = []
        # A dominant that resolves keeps its own way in; a minor chord a fifth above already prepares the next one, and more would resolve too soon.
        spoils = c["acts"] == fifth and is_minor(c)
        fits = in_key(target, home) and (target - home["tonic"]) % 12 != 11 and after["quality"] not in STILL and not hangs(after)
        if fits and not spoils and quality not in DOMINANTS and not (arrives and is_dominant(here)):
            to = explain.degree_of(target, minor, home)
            said = tr("Acorde de paso: el dominante de {chord}, el acorde que sigue.", chord=to)
            if half >= 2 and enters == tail:
                ways.append(option("ii-V", 2, tr("Un II–V completo hacia {chord}, el acorde que sigue, en la segunda mitad del compás.", chord=to), end,
                                   chord(tail, target + 2, "hdim7" if minor else "min7"), chord(tail + half // 2, fifth, "7b9" if minor else "7"), move="ii-V"))
            if (c["root"] - target) % 12 == 2:
                ways.append(option("diminished-down", 2, tr("Los dos acordes están a un tono: un disminuido baja el bajo por semitonos."), end,
                                   chord(enters, target + 1, "dim7"), move="diminished-down"))
            if tone_up:
                ways.append(option("diminished", 2, tr("Los dos acordes están a un tono: un disminuido llena el paso del bajo."), end,
                                   chord(enters, target - 1, "dim7"), move="diminished"))
            else:
                ways.append(option("leading", 2, tr("Disminuido sobre la sensible del acorde que sigue: es su dominante sin la raíz."), end, chord(enters, target - 1, "dim7"), move="leading"))
            ways += dominant(fifth, enters, end, minor, said)
            ways.append(option("tritone", 3, tr("Sustituto tritonal del dominante de {chord}: comparte con él la tercera y la séptima, y el bajo baja por semitono.", chord=to), end,
                               chord(enters, target + 1, "7"), move="tritone"))
            q = "7#5b9" if minor else "7#5"
            ways.append(option(q, 3, joined(said, explain.altered(q, target, minor)), end, chord(enters, fifth, q)))
        if step_between(third % 12, target):
            ways.append(option("inversion", 2, tr("Pone la tercera en el bajo, que queda a un paso del acorde que sigue."), end, chord(enters, c["root"], plain, third), move="inversion"))
        if (c["root"] - target) % 12 in (3, 4) and step_between(down % 12, target) < 0:
            q = {"maj": "maj7", "maj6": "maj7", "min": "min7", "min6": "min7"}.get(plain, plain)
            if (down - c["root"]) % 12 in QUALITIES[q][1]:
                ways.append(option("walk", 2, tr("El bajo salta una tercera: esta nota llena el hueco, y arriba el acorde no cambia."), end, chord(enters, c["root"], q, down), move="walk"))
        ways.sort(key=lambda o: movement(o["chords"][-1], {**after, "quality": settled.get(i + 1, after["quality"])}))
        offer("passing", enters, *ways)

    # On a tonic held two bars, the second can turn dark over the same bass and come back.
    for i, c in enumerate(parts):
        if c["root"] is None or not is_tonic(c) or is_minor(c) or c["bass"] is not None or settled[i] in DOMINANTS:
            continue
        bars = filled_bars(song, c)
        for (_, _), (two, two_end) in zip(bars[::2], bars[1::2]):
            offer("held", two, option("common", 2, tr("Dura dos compases: el disminuido sobre la misma raíz lo oscurece y vuelve, sin mover el bajo."), two_end,
                                      chord(two, c["root"], "dim7"), chord(two + (two_end - two) // 2, c["root"], settled[i]), move="common"))
    return bold


def settle(changes: list[dict], picked: dict) -> list[dict]:
    """Leave out the ideas that clash with the voice, and the last ones where there are too many. What the person picked stays."""
    for change in changes:
        keep = []
        for o in change["options"]:
            if not o.pop("idea", False) or o["id"] == picked.get(change["beat"]) or "clash" not in o and len(keep) < MOST:
                keep.append(o)
        change["options"] = keep
    return [c for c in changes if c["options"]]


def advise(song: dict, changes: list[dict], bold: list[dict], melody: list[dict]):
    """Recommend an altered dominant where the voice sings its altered note, and a tritone substitution now and then, where the voice leaves room.

    The substitutions keep their distance from each other and from the bold colours, so each one is still a surprise.
    """
    bar = song["beatsPerBar"]
    colours = [c["beat"] for c in changes if c["options"][0]["id"] == "colour" and "optional" not in c]
    swapped = []
    for one in sorted(bold, key=lambda one: (one["id"] == "tritone", one["beat"])):
        place = one["place"]
        o = next((o for o in place["options"] if o["id"] == one["id"]), None)
        if o is None or one["id"] == "tritone" and any(abs(one["beat"] - other) < 2 * bar for other in colours):
            continue
        c = o["chords"][-1]
        steps = {(note - c["root"]) % 12 for note in leaning(song, melody, c["beat"], o["end"])}
        usual = QUALITIES[place["options"][0]["chords"][-1]["quality"]][1]
        if one["id"] == "tritone":
            fits = all(step in SINGABLE["7"] for step in steps) and all(abs(one["beat"] - other) >= FAR * bar for other in swapped)
            reason = tr("La voz deja sitio para él.")
        else:
            fits = any(step in QUALITIES[c["quality"]][1] and step not in usual and step in (1, 3, 6, 8) for step in steps)
            reason = tr("La voz ya canta la nota alterada.")
        if fits:
            (swapped if one["id"] == "tritone" else colours).append(one["beat"])
            if steps:
                o["why"] = joined(o["why"], reason)
            place["options"].sort(key=lambda x: x is not o)
            place.pop("optional", None)
