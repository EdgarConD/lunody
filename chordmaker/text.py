"""The chart as plain text, easy to correct by hand and to compare with what was detected."""
from .harmony import chord_name, key_name, key_at, numbered_bars

HELP = """\
# Cada línea es un compás: número | minuto en que empieza | un hueco por pulso.
# Un punto significa que sigue el acorde anterior. Para cambiar un acorde, escribe otro en su lugar
# o cambia un punto por un acorde. El bajo va tras una barra: F#/A#. Sin acorde: N.C.
# Un ? al final marca un acorde que la app no tiene claro. Bórralo si está bien.
# Puedes añadir notas al final de una línea después de //."""


def clock(seconds: float) -> str:
    tenths = round(seconds * 10)
    return f"{tenths // 600}:{tenths // 10 % 60:02}.{tenths % 10}"


def corrections(song: dict) -> list[str]:
    if "detected" not in song:
        return ["# Esta canción se añadió antes de que la app guardara lo detectado, así que aquí no se ven los cambios."]

    def per_beat(chords):
        at, now, out = {c["beat"]: chord_name(c, key_at(song["keys"], c["beat"])) for c in chords}, "", []
        for beat in range(len(song["beats"])):
            now = at.get(beat, now)
            out.append(now)
        return out

    before, after = per_beat(song["detected"]["chords"]), per_beat(song["chords"])
    lines, last = [], None
    for number, first, end in numbered_bars(song):
        for beat in range(first, end):
            change = (before[beat], after[beat]) if before[beat] != after[beat] else None
            if change and change != last:
                lines.append(f"# compás {number}, pulso {beat - first + 1} ({clock(song['beats'][beat])}): "
                             f"{change[0] or 'nada'} -> {change[1] or 'nada'}")
            last = change
    return ["# Corregido en la app (detectado -> corregido):", *lines] if lines else ["# Sin correcciones en la app."]


def reasons(song: dict, plan: dict) -> list[str]:
    """Why the jazz version writes each chord that is not in the original."""
    kept, lines = song.get("jazzKept", []), []
    bar_of = {beat: (number, beat - first + 1) for number, first, last in numbered_bars(song) for beat in range(first, last)}
    for change in plan["changes"]:
        if change["beat"] in kept:
            continue
        before = [c for c in plan["base"] if c["beat"] <= change["beat"]][-1]
        old, *new = (chord_name(c, key_at(song["keys"], change["beat"])) for c in (before, *change["chords"]))
        number, beat = bar_of[change["beat"]]
        lines.append(f"# compás {number}, pulso {beat}: {old} -> {' '.join(new)}. {change['why']}")
    return ["# Cambios de la versión jazz (original -> jazz). No se han comparado con la melodía:", *lines] if lines else ["# Sin cambios."]


def render(song: dict, notes: list[str] | None = None) -> str:
    at = {c["beat"]: chord_name(c, key_at(song["keys"], c["beat"])) + ("?" if c["doubtful"] else "") for c in song["chords"]}
    rows = [(number, song["beats"][first], [at.get(b, ".") for b in range(first, last)])
            for number, first, last in numbered_bars(song)]
    width = max(len(slot) for _, _, slots in rows for slot in slots)
    lines = [f"{number:>4} | {clock(start):>6} | {' '.join(slot.ljust(width) for slot in slots).rstrip()}"
             for number, start, slots in rows]
    bar_of = {beat: number for number, first, last in numbered_bars(song) for beat in range(first, last)}
    keys = [key_name(k) + (f" desde el compás {bar_of[k['beat']]}" if k["beat"] else "") for k in song["keys"]]
    head = [f"Título: {song['title']}", f"Tonalidad: {', '.join(keys)}",
            f"Pulsos por compás: {song['beatsPerBar']}", f"Tempo: {song['tempo']}"]
    return "\n".join([*head, "", HELP, "", *lines, "", *(corrections(song) if notes is None else notes), ""])
