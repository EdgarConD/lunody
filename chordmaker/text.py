"""The chart as plain text, easy to correct by hand and to compare with what was detected."""
from . import explain, reharmony, transpose
from .harmony import chord_name, key_name, key_at, numbered_bars
from .translate import joined, tr

HELP = """\
# Cada línea es un compás: número | minuto en que empieza | un hueco por pulso.
# Un punto significa que sigue el acorde anterior. Para cambiar un acorde, escribe otro en su lugar
# o cambia un punto por un acorde. El bajo va tras una barra: F#/A#. Sin acorde: N.C.
# Dos acordes que se reparten un pulso van entre corchetes: [Bb/D Eb].
# Un ? al final marca un acorde que la app no tiene claro. Bórralo si está bien.
# Puedes añadir notas al final de una línea después de //."""


def clock(seconds: float) -> str:
    tenths = round(seconds * 10)
    return f"{tenths // 600}:{tenths // 10 % 60:02}.{tenths % 10}"


def artist(song: dict) -> str:
    """Who plays it, unless the title says it already, as file names do."""
    name = song.get("artist", "")
    return "" if name.casefold() in song["title"].casefold() else name


def slot(first: str, second: str | None) -> str:
    """What one beat shows. Two chords that share it go together, so the bar keeps one slot per beat."""
    return first if second is None else f"[{first} {second}]"


def place(beat: float, first: int) -> str:
    return tr("{beat} y medio" if beat % 1 else "{beat}", beat=int(beat) - first + 1)


def corrections(song: dict) -> list[str]:
    if "detected" not in song:
        return [tr("# Esta canción se añadió antes de que la app guardara lo detectado, así que aquí no se ven los cambios.")]

    def per_beat(chords):
        at, now, out = {c["beat"]: chord_name(c, key_at(song["keys"], c["beat"])) for c in chords}, "", []
        for beat in range(len(song["beats"])):
            now = at.get(beat, now)
            second = at.get(beat + 0.5)
            out.append(slot(now, second))
            now = second or now
        return out

    before, after = per_beat(song["detected"]["chords"]), per_beat(song["chords"])
    lines, last = [], None
    for number, first, end in numbered_bars(song):
        for beat in range(first, end):
            change = (before[beat], after[beat]) if before[beat] != after[beat] else None
            if change and change != last:
                lines.append(tr("# compás {bar}, pulso {beat} ({time}): {before} -> {after}", bar=number, beat=beat - first + 1, time=clock(song["beats"][beat]),
                                before=change[0] or tr("nada"), after=change[1] or tr("nada")))
            last = change
    return [tr("# Corregido en la app (detectado -> corregido):"), *lines] if lines else [tr("# Sin correcciones en la app.")]


def reasons(song: dict, plan: dict) -> list[str]:
    """What the jazz version does in each place, why, and what to expect from it."""
    lines = []
    bar_of = {beat: (number, first) for number, first, last in numbered_bars(song) for beat in range(first, last)}
    edits = song.get("jazzEdits", [])
    for change, use in reharmony.in_use(plan["changes"], song.get("jazzKept", []), reharmony.picks(song)):
        if {c["beat"] for c in use["chords"]} <= {e["beat"] for e in edits}:
            continue  # nothing of it is left
        before = [c for c in plan["base"] if c["beat"] <= change["beat"]][-1]
        named = lambda chords: " – ".join(chord_name(c, key_at(song["keys"], change["beat"])) for c in chords)
        number, first = bar_of[int(change["beat"])]
        others = [named(o["chords"]) for o in change["options"] if o is not use]
        lines += [tr("# compás {bar}, pulso {beat}: {before} -> {after}. {why}", bar=number, beat=place(change["beat"], first), before=named([before]), after=named(use["chords"]), why=use["why"]),
                  *(tr("#     {label}: {said}", label=tr(label), said=said) for label, said in (
                      ("Con la voz", joined(use.get("voice"), use.get("clash", {}).get("text"))), ("Cómo enlaza", use.get("link")), ("Efecto", use["effect"]),
                      ("Ten en cuenta", use["limits"]), ("También puede ser", " | ".join(others))) if said)]
    by_hand = []
    proposed = reharmony.played(plan, song.get("jazzKept", []), reharmony.picks(song))
    for edit in edits:
        beat = edit["beat"]
        name = lambda c: chord_name(c, key_at(song["keys"], beat)) if c else tr("nada")
        number, first = bar_of[int(beat)]
        by_hand.append(tr("# compás {bar}, pulso {beat}: {before} -> {after}", bar=number, beat=place(beat, first),
                          before=name(next((c for c in proposed if c["beat"] == beat), None)), after=name(edit["chord"])))
    level = reharmony.jazz_level(song)
    return [tr("# Nivel de la versión jazz: {level}, {name}.", level=level, name=tr(explain.LEVELS[level])),
            *([tr("# Cambios (original -> jazz):"), *lines] if lines else [] if by_hand else [tr("# Sin cambios.")]),
            *([tr("# Corregido a mano en la versión jazz (propuesto -> corregido):"), *by_hand] if by_hand else [])]


def render(song: dict, notes: list[str] | None = None) -> str:
    at = {c["beat"]: chord_name(c, key_at(song["keys"], c["beat"])) + ("?" if c["doubtful"] else "") for c in song["chords"]}
    rows = [(number, song["beats"][first], [slot(at.get(b, "."), at.get(b + 0.5)) for b in range(first, last)])
            for number, first, last in numbered_bars(song)]
    width = max(len(name) for name in (".", *at.values()))
    lines = [f"{number:>4} | {clock(start):>6} | {' '.join(one.ljust(width) for one in slots).rstrip()}"
             for number, start, slots in rows]
    bar_of = {beat: number for number, first, last in numbered_bars(song) for beat in range(first, last)}
    keys = [tr("{key} desde el compás {bar}", key=key_name(k), bar=bar_of[k["beat"]]) if k["beat"] else key_name(k) for k in song["keys"]]
    credit = artist(song)
    head = [tr("Título: {title}", title=song["title"]), *([tr("Artista: {artist}", artist=credit)] if credit else []), tr("Tonalidad: {key}", key=tr(", ").join(keys)),
            *([tr("Transpuesta: {distance} respecto a la grabación", distance=transpose.said(song))] if transpose.distance(song) else []),
            tr("Pulsos por compás: {beats}", beats=song["beatsPerBar"]), tr("Tempo: {tempo}", tempo=song["tempo"])]
    return "\n".join([*head, "", tr(HELP), "", *lines, "", *(corrections(song) if notes is None else notes), ""])
