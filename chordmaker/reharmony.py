"""A first jazz version of a song, worked out from its chords and checked against the notes the voice sings."""
from . import explain
from .harmony import QUALITIES, chord_name, in_key, key_at, numbered_bars, sung_name
from .melody import seconds_at, spans

DOMINANTS = ("7", "9", "13", "7b9", "7#9", "7#5", "7#11", "7#5b9", "7sus4")
MINORS = ("min", "min7", "min9", "min6", "minmaj7", "minmaj9")
PLAIN = ("maj", "min", "dim", "aug", "add9", "sus2", "sus4")  # no sixth and no seventh
TENSIONS = ("9", "maj9", "min9", "add9", "7b9", "7#9", "7#5", "7#11", "13", "min9b5", "7#5b9", "maj7b5", "maj9#5", "minmaj9")
SIMPLE, COMPLEX = 0.25, 0.6  # share of the time with sevenths, sixths or tensions
PHRASE = 4  # bars from one bold colour to the next one recommended on a single bar
APART = 2  # bars between two chords added only for movement, so the song stays recognisable

# Semitones above the root that a voice can hold over each chord. The rest rub against one of its notes.
# The third over a suspended chord is there because a musician heard no clash in it.
SINGABLE = {quality: steps for qualities, steps in {
    ("maj", "maj6", "add9"): (0, 2, 4, 7, 9, 11), ("min", "min7", "min9"): (0, 2, 3, 5, 7, 9, 10),
    ("7", "9", "13", "7#11"): (0, 2, 3, 4, 6, 7, 9, 10), ("7b9",): (0, 1, 3, 4, 6, 7, 8, 9, 10), ("7#9",): (0, 3, 4, 6, 7, 8, 10),
    ("maj7", "maj9", "maj7b5"): (2, 4, 6, 7, 9, 11), ("maj9#5",): (2, 4, 6, 8, 9, 11), ("sus4", "7sus4"): (0, 2, 4, 5, 7, 9, 10),
    ("sus2",): (0, 2, 4, 5, 7, 9, 11), ("min6", "minmaj7", "minmaj9"): (0, 2, 3, 5, 7, 9, 11), ("hdim7", "min9b5"): (0, 2, 3, 5, 6, 8, 10),
    ("dim", "dim7"): (0, 2, 3, 5, 6, 8, 9, 11), ("7#5", "aug"): (0, 2, 4, 6, 8, 10), ("7#5b9",): (0, 1, 3, 4, 6, 8, 10),
}.items() for quality in qualities}
HELD = 0.3  # seconds a note has to last over a chord to be heard as a clash, not as a passing note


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


def other_sevenths(c: dict, quality: str) -> list[str]:
    """The qualities that would also fit where `with_seventh` chose this one. None of them loses a note the song has."""
    key, root = c["key"], c["root"]
    ninth = in_key(root + 2, key) and c["end"] - c["beat"] >= 4 and c["bass"] is None
    if quality in ("maj7", "maj9", "maj6"):
        found = ["maj9"] if c["quality"] == "add9" else [
            "maj7", *(["maj9"] if ninth else []), *(["maj6"] if in_key(root + 9, key) else [])]
    elif c["quality"] == "min":
        subdominant = c["degree"] == 5 and key["mode"] == "major"
        found = ["min7", *(["min9"] if ninth and not subdominant else []),
                 *(["min6"] if subdominant or c["degree"] == 0 and key["mode"] == "minor" else [])]
    elif quality in ("7", "7b9") and c["quality"] == "maj":
        found = ["7", *(["7sus4"] if in_key(root + 5, key) and c["bass"] is None else [])]
    else:
        found = []
    return [q for q in found if q != quality]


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


def option(name: str, level: int, why: str, end: float, *chords: dict, move: str | None = None, limit: str | None = None) -> dict:
    """One way of writing a place. `move` says what several chords do together; otherwise the chord speaks for itself."""
    effect, usual = explain.MOVES[move] if move else explain.COLOURS[chords[0]["quality"]][1:]
    return {"id": name, "level": level, "end": end, "chords": list(chords), "why": why, "effect": effect, "limits": limit or usual}


def jazz_level(song: dict) -> int:
    """How far the person lets the jazz version go. Before 0.14 there was only a switch for the bolder one."""
    return song.get("jazzLevel") or (3 if song.get("jazzBold") else 2)


def picks(song: dict) -> dict:
    return {pick["beat"]: pick["option"] for pick in song.get("jazzPicks", [])}


def chosen(change: dict, picked: dict) -> dict:
    """The option the person picked, or the first one, which is the one the app recommends."""
    return next((o for o in change["options"] if o["id"] == picked.get(change["beat"])), change["options"][0])


def reharmonise(song: dict, melody: list[dict] | None = None) -> dict:
    """Questions about the song with their answers, and the places where its harmony could change.

    Each place starts on a beat and has one or more options, the recommended one first, none above the level of the song.
    An option holds the chords it writes and the beat where they stop. Where two places write on the same beat, the later one wins.
    With the notes the voice sings, the options make room for them, and those that may still clash say so.
    """
    found = analyse(song)
    parts, bar = found["parts"], song["beatsPerBar"]
    half = max(1, bar // 2)
    level, picked = jazz_level(song), picks(song)
    places: dict[float, dict] = {}

    def propose(kind, beat, *options) -> bool:
        """Offer these ahead of what was already proposed on that beat."""
        options = [o for o in options if o["level"] <= level]
        if options:
            places[beat] = {"beat": beat, "kind": kind, "options": options + (places[beat]["options"] if beat in places else [])}
        return bool(options)

    def dominant(root, beat, end, minor, why):
        """Ways of leading to the chord a fourth above this root. The third of the suspended one is missing, so it asks for less."""
        altered = option("7b9", 2, f"{why} Lleva b9 porque resuelve a un acorde menor.", end, chord(beat, root, "7b9"))
        plain = option("7", 2, why, end, chord(beat, root, "7"))
        return [*([altered, plain] if minor else [plain]), option("7sus4", 2, f"{why} Va suspendido, para llegar con más calma.", end, chord(beat, root, "7sus4"))]

    last_added = -APART * bar
    single = []  # bold colours on one bar, which are recommended only where they fit best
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
        if quality != c["quality"]:
            propose("seventh", c["beat"], *(
                option(q, 2 if q in ("7b9", "7sus4") and c["quality"] != "sus4" else 1,
                       "Pasa a la sexta para que una voz se mueva mientras el acorde sigue." if moves and q == quality else explain.why(q, c),
                       c["end"], chord(c["beat"], c["root"], q, c["bass"]),
                       limit=explain.unanswered(q, c, after))
                for q in (quality, *other_sevenths(c, quality))))
            quality = chosen(places[c["beat"]], picked)["chords"][0]["quality"]
        settled[i] = quality

        # One chord over two bars: one of them moves.
        bars = filled_bars(song, c)
        acts_dominant = quality in DOMINANTS
        moved = len(bars) >= 2 and not hangs(c) and c["quality"] not in ("dim", "dim7", "hdim7", "min9b5", "aug", "sus2", "sus4")
        if moved:
            for (one, one_end), (two, two_end) in zip(bars[::2], bars[1::2]):
                back = two + (two_end - two) // 2
                if acts_dominant:
                    propose("held", one, option("suspended", 2, "Dura dos compases: el primero queda suspendido y el segundo trae la tercera, que resuelve.", c["end"],
                                                chord(one, c["root"], "7sus4", c["bass"]), chord(two, c["root"], quality, c["bass"]), move="suspended"))
                    continue
                if c["quality"] == "min" and c["bass"] is None and c["degree"] == (9 if c["key"]["mode"] == "major" else 0) and two_end - one == 8:
                    line = [chord(one + 2 * n, c["root"], q) for n, q in enumerate(("min", "minmaj7", "min7", "min6"))]
                    propose("held", one, option("line", 2, "Dura dos compases: una voz baja por semitonos (fundamental, séptima mayor, séptima, sexta).", two_end, *line, move="line"))
                    continue
                ways = []
                colour = bolder(c, quality)
                if colour:
                    voice = "quinta" if colour == "maj9#5" else "séptima"
                    ways.append(option("colour", 3, f"Dura dos compases: el segundo cambia de color sobre la misma raíz. La {voice} sube medio tono y vuelve.", two_end,
                                       chord(two, c["root"], colour, c["bass"]), chord(back, c["root"], quality, c["bass"]), move="colour"))
                for sus, step in (("sus4", 5), ("sus2", 2)):
                    if in_key(c["root"] + step, c["key"]) or sus == "sus2" and not ways:
                        ways.append(option(sus, 2, f"Dura dos compases: el segundo se abre con {sus} y vuelve.", two_end,
                                           chord(two, c["root"], sus, c["bass"]), chord(back, c["root"], quality, c["bass"]), move="opened"))
                propose("held", two, *ways)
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
                second, middle = "min7" if key["mode"] == "major" else "hdim7", c["beat"] + bar - half
                propose("cadence", c["beat"],
                        option("ii-V", 2, "Parte el dominante en dos: primero el segundo grado y luego el dominante, el ii-V del jazz.", c["end"],
                               chord(c["beat"], target + 2, second), chord(middle, c["root"], quality), move="ii-V"),
                        option("suspended", 2, "Parte el dominante en dos: primero suspendido y luego con su tercera, que resuelve.", c["end"],
                               chord(c["beat"], c["root"], "7sus4"), chord(middle, c["root"], quality), move="suspended"))
        elif arrives and is_subdominant(here):
            if here["degree"] == 5 and c["quality"] in ("maj", "add9", "maj7", "maj9", "maj6") and c["bass"] is None and key["mode"] == "major":
                propose("cadence", tail,
                        option("minor-iv", 2, "Llega a la tónica desde el subdominante: pasa por su versión menor antes de resolver.", c["end"],
                               chord(tail, c["root"], "min6"), move="minor-iv"),
                        *dominant(fifth, tail, c["end"], minor, "Llega a la tónica desde el subdominante: aquí añade el dominante antes de resolver."))
        elif arrives and not spoils:
            propose("cadence", tail, *dominant(fifth, tail, c["end"], minor, "Llegaba a la tónica sin dominante ni subdominante: aquí lo prepara su dominante."))
        # A dominant already asks for its own chord, and a chord over another bass is part of a bass line: both stay as they are.
        elif (found["level"] != "complex" and not moved and not spoils and not acts_dominant and c["bass"] is None and c["end"] - last_added >= APART * bar and after["bass"] is None and not hangs(after)
              and after["quality"] not in ("dim", "dim7", "hdim7", "aug")
              and in_key(target, key) and (target - key["tonic"]) % 12 != 11
              and not split_in_two(c, after, parts[i + 2] if i + 2 < len(parts) else None, bar)):
            tone_up = (target - c["root"]) % 12 == 2
            enters = stops - 1 if tone_up else tail
            ways = dominant(fifth, enters, c["end"], minor, "Acorde de paso: el dominante del acorde que sigue.")
            if tone_up:
                ways.insert(0, option("diminished", 2, "Los dos acordes están a un tono: un disminuido llena el paso del bajo.", c["end"],
                                      chord(enters, c["root"] + 1, "dim7"), move="diminished"))
            third = c["root"] + (4 if 4 in QUALITIES[c["quality"]][1] else 3)
            if (target - third) % 12 in (1, 2, 10, 11):
                ways.append(option("inversion", 2, "Pone la tercera en el bajo, que queda a un paso del acorde que sigue.", c["end"],
                                   chord(enters, c["root"], {"maj9": "maj7", "min9": "min7"}.get(quality, quality), third), move="inversion"))
            if propose("passing", enters, *ways):
                last_added = c["end"]
        # The last half can take the bolder colour, if the raised note walks by semitone into the next chord.
        colour = bolder(c, quality)
        if level == 3 and colour and not moved and c["bass"] is None and tail > c["beat"] and c["quality"] not in ("dim", "dim7", "hdim7", "aug"):
            raised = c["root"] + (8 if colour == "maj9#5" else 11)
            if any((after["root"] + step - raised) % 12 in (1, 11) for step in QUALITIES[after["quality"]][1]):
                rise = option("colour", 3, "La nota que sube medio tono sigue por semitono hasta una nota del acorde que viene.", c["end"],
                              chord(tail, c["root"], colour), move="colour")
                if tail in places:
                    places[tail]["options"].append(rise)
                    continue
                if c["beat"] in places:
                    rise["chords"].insert(0, chord(c["beat"], c["root"], quality))
                    places[c["beat"]]["options"].append(rise)
                else:
                    propose("held", tail, rise)
                on = any((after["root"] + step - raised) % 12 == 1 for step in QUALITIES[after["quality"]][1])
                single.append({"place": places[c["beat"] if c["beat"] in places else tail], "option": rise, "beat": tail, "goes_on": on})

    # The original stays under each change, so leaving one out gives back what was there.
    base = [{k: c[k] for k in ("beat", "root", "quality", "bass", "doubtful")} for c in parts]
    changes = [places[beat] for beat in sorted(places)]
    for change in changes:
        original, key = [c for c in base if c["beat"] <= change["beat"]][-1], key_at(song["keys"], int(change["beat"]))
        change["end"] = max(o["end"] for o in change["options"])
        for o in change["options"]:
            o["limits"] = " ".join(filter(None, (o["limits"], explain.outside(o["chords"], original, key)))) or None
    replies = answers(song, found)
    sixths = listen(song, base, changes, melody) if melody is not None else 0
    advise_colours(changes, single, melody or [], song)
    changes = [c for c in changes if c["options"]]
    if melody is not None:
        if found["total"]:
            replies.append({"question": "¿Choca con la voz?", "answer": beside_voice(song, changes, melody, sixths)})
    return {"level": found["level"], "answers": replies, "base": base, "changes": changes}


def listen(song: dict, base: list[dict], changes: list[dict], melody: list[dict]) -> int:
    """Compare what each option writes with the voice. Where a major seventh rubs against it the sixth is recommended; other clashes are noted.

    Where the voice already clashed with the original, it counts only if the new chord makes it worse. Returns how many chords took the sixth.
    """
    kept, picked, sixths = set(song.get("jazzKept", [])), picks(song), 0
    for change in changes:
        original = [c for c in base if c["beat"] <= change["beat"]][-1]
        key = key_at(song["keys"], int(change["beat"]))
        others = [c for c in changes if c is not change and c["beat"] not in kept]

        def meets(o: dict) -> list[tuple[dict, list[int]]]:
            """The chords of this option with the notes that the voice holds over each."""
            written = [chosen(c, picked) if c is not change else o for c in sorted([*others, change], key=lambda c: c["beat"])]
            return [(c, list(dict.fromkeys(n["note"] for n in melody if min(end, n["end"]) - max(start, n["start"]) >= HELD)))
                    for start, end, c in spans(song, layered(base, written)) if any(c is one for one in o["chords"])]

        def worse(c: dict, held: list[int]) -> list[int]:
            return [note for note in held if clash(note, c) and (not clash(note, original) or rubs(note, c) > rubs(note, original))]

        def why_sixth(c: dict, held: list[int], alone: bool) -> str | None:
            """Why the sixth suits the voice better than the major seventh of this chord, if it does."""
            if c["quality"] not in ("maj7", "maj9"):
                return None
            name = chord_name(c, key)
            root = next((sung_name(note, c, key) for note in held if clash(note, c) and note % 12 == c["root"]), None)
            if root:
                return (f"La voz sostiene {root}, la raíz, y chocaría con la séptima mayor de {name}. La sexta da color sin ese choque." if alone else
                        f"Vuelve con la sexta porque la voz sostiene {root}, la raíz.")
            rough = worse(c, held)
            if rough and all(rubs(note, {**c, "quality": "maj6"}) <= rubs(note, original) for note in rough):
                said = f"Lleva la sexta y no {name}, que rozaría más con el {sung_name(rough[0], original, key)} de la voz."
                return f"{explain.COLOURS['maj6'][0]} {said}" if alone else said
            return None

        # A single chord gives way to the sixth, which goes first; the chord that several of them come back to turns into it.
        first = change["options"][0]
        if len(first["chords"]) == 1:
            for c, held in meets(first):
                why = why_sixth(c, held, True)
                if why:
                    sixth = next((o for o in change["options"] if o["id"] == "maj6"), None) or option(
                        "maj6", 1, "", first["end"], {**c, "quality": "maj6"})
                    change["options"] = [{**sixth, "why": why},
                                         *(o for o in change["options"] if o is not sixth)]
        for o in change["options"]:
            if len(o["chords"]) > 1:
                for c, held in meets(o):
                    why = why_sixth(c, held, False)
                    if why:
                        o["why"], c["quality"] = f"{o['why']} {why}", "maj6"
                        sixths += o is chosen(change, picked)
            met = meets(o)
            rough = [(c, note) for c, held in met for note in worse(c, held)]
            before = any(clash(note, original) and clash(note, c) for c, held in met for note in held)
            if melody:
                o["voice"] = explain.beside([(note, c) for c, held in met for note in held], len(o["chords"]) > 1, before and not rough, key)
            if rough:
                c, note = rough[0]
                o["clash"] = {"beats": list(dict.fromkeys(c["beat"] for c, _ in rough)),
                              "text": f"Puede chocar con la voz, que canta {sung_name(note, original, key)} sobre {chord_name(c, key)}."}
        # The boldest colour is no advice where it fights the voice and a calmer one does not.
        first_now, calm = change["options"][0], next((o for o in change["options"] if "clash" not in o), None)
        if first_now["id"] == "colour" and "clash" in first_now and calm:
            calm["why"] += " El color más atrevido chocaría aquí con la voz."
            change["options"].sort(key=lambda o: o is not calm)
        sixths += len(first["chords"]) == 1 and first is not change["options"][0] and chosen(change, picked) is change["options"][0]
    return sixths


def advise_colours(changes: list[dict], single: list[dict], melody: list[dict], song: dict):
    """Recommend the bold colour on a single bar where the voice sings one of its notes or, if nobody sings, where it leads up to the next chord.

    Once in a phrase at most, or in two where nobody sings: more often it would stop being a surprise. Elsewhere it stays as an option, unless the place has no other.
    """
    apart = PHRASE * song["beatsPerBar"]
    taken = [c["beat"] for c in changes if c["options"][0]["id"] == "colour" and not any(c is one["place"] for one in single)]
    fitting = []
    for one in single:
        c = one["option"]["chords"][-1]
        start, end = (seconds_at(song, beat) for beat in (one["beat"], one["option"]["end"]))
        held = [n["note"] for n in melody if min(end, n["end"]) - max(start, n["start"]) >= HELD]
        with_voice = any((note - c["root"]) % 12 in QUALITIES[c["quality"]][1] for note in held)
        if "clash" not in one["option"] and (with_voice or not held and one["goes_on"]):
            fitting.append((not with_voice, one["beat"], one))
    for silent, beat, one in sorted(fitting, key=lambda f: f[:2]):
        if all(abs(beat - other) >= (2 * apart if silent else apart) for other in taken):
            taken.append(beat)
            rise = one["option"]
            if not silent:
                rise["why"] = f"Va con la voz, que canta una de sus notas. {rise['why']}"
            one["place"]["options"].sort(key=lambda o: o is not rise)
            one["advised"] = True
    for one in single:
        if "advised" not in one and one["place"]["options"] == [one["option"]]:
            one["place"]["options"] = []


def clash(note: int, c: dict) -> bool:
    return c["root"] is not None and (note - c["root"]) % 12 not in SINGABLE[c["quality"]]


def rubs(note: int, c: dict) -> int:
    """How many notes of the chord are a semitone away from the one the voice sings."""
    return 0 if c["root"] is None else sum((note - c["root"] - step) % 12 in (1, 11) for step in QUALITIES[c["quality"]][1])


def beside_voice(song: dict, changes: list[dict], melody: list[dict], sixths: int) -> str:
    if not melody:
        return "No se oye a nadie cantar, así que no hay con qué comparar."
    marked = sum("clash" in chosen(c, picks(song)) and c["beat"] not in song.get("jazzKept", []) for c in changes)
    first = f"En {count(sixths, 'acorde', 'acordes')} propone la sexta en lugar de la séptima mayor, que chocaría con la voz. " if sixths else ""
    return first + ("Ningún cambio choca con ella." if not marked else
                    f"{count(marked, 'cambio puede', 'cambios pueden')} chocar con ella y {'va marcado' if marked == 1 else 'van marcados'} con !.")


def layered(base: list[dict], options: list[dict]) -> list[dict]:
    """The original chords with those of the options written over them."""
    at = {c["beat"]: c for c in base}
    for o in options:
        at.update({c["beat"]: c for c in o["chords"]})
    return [at[beat] for beat in sorted(at)]


def played(plan: dict, kept: list[float] = (), picked: dict | None = None) -> list[dict]:
    """The chords of the jazz version: the option picked in each place, or the original where the person kept it."""
    at = {c["beat"]: c for c in plan["base"]}
    for change in plan["changes"]:
        if change["beat"] not in kept:
            for c in chosen(change, picked or {})["chords"]:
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
    return {**song, "title": f"{song['title']} (versión jazz)", "chords": played(plan, song.get("jazzKept", []), picks(song))}
