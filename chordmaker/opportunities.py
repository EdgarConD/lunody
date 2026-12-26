"""The questions a jazz musician asks of a song, each answered with the bars where it happens or could happen."""
from . import explain
from .harmony import chord_name, key_at, numbered_bars
from .ideas import is_minor, sung_tension
from .roles import DOMINANTS, hangs
from .translate import joined, plural, tr

ALTERED = ("7b9", "7#9", "7#5", "7#5b9", "7#11")
KINDS = {  # question: (options that answer it, what they are)
    "¿Dónde cabe un disminuido?": (("diminished", "leading", "diminished-down", "common"), "de paso, sobre la sensible o sobre la misma raíz"),
    "¿Se puede cambiar un dominante por su sustituto tritonal?": (("tritone",), "donde el bajo baja por semitono y resuelve"),
    "¿Dónde cabe un dominante alterado?": (ALTERED, "con b9, #9, b13 o #11, según el acorde que sigue y la voz"),
    "¿Se puede llenar el bajo?": (("walk", "inversion", "diminished", "diminished-down"), "con una nota entre dos raíces"),
    "¿Se pueden enlazar mejor los acordes?": (("smooth",), "con una inversión que evita dos saltos del bajo"),
}


def is_secondary(c: dict, following: dict) -> bool:
    """A dominant that leads to a chord other than the tonic."""
    return (c["quality"] in DOMINANTS and not hangs(c) and c["acts"] == (following["acts"] + 7) % 12
            and (following["acts"] - following["key"]["tonic"]) % 12 != 0)


def answers(song: dict, parts: list[dict], calm: list[dict], whole: list[dict], melody: list[dict]) -> list[dict]:
    """`calm` are the places of level 2 and `whole` those of level 3, as the app recommends them. A place is where a tap on the sheet should lead."""
    numbers = {beat: number for number, first, last in numbered_bars(song) for beat in range(first, last)}

    def place(beat: float, chords: list[dict], level: int = 1) -> dict:
        """`level` is the first one that offers it."""
        key = key_at(song["keys"], int(beat))
        return {"beat": beat, "bar": numbers[int(beat)], "name": " – ".join(chord_name(c, key) for c in chords), "level": level}

    def reply(question: str, answer: str, places: list[dict]) -> dict:
        return {"question": tr(question), "answer": answer, "places": places}

    def offers(ids: tuple, kinds: tuple = ()) -> list[dict]:
        """The first option of these in each place."""
        found = [(c, next((o for o in c["options"] if o["id"] in ids), None)) for c in whole if not kinds or c["kind"] in kinds]
        return [place(c["beat"], o["chords"], o["level"]) for c, o in found if o]

    out = []
    pairs = [(a, b) for a, b in zip(parts, parts[1:]) if a["root"] is not None and b["root"] is not None]

    singles = [(c, c["options"][0]["chords"][0]["quality"]) for c in calm if "optional" not in c and c["kind"] == "seventh" and len(c["options"][0]["chords"]) == 1]
    groups = [("{n} acorde con color mayor", "{n} acordes con color mayor", ("maj7", "maj9", "maj6")), ("{n} acorde con color menor", "{n} acordes con color menor", ("min7", "min9", "min6")),
              ("{n} acorde con color de dominante", "{n} acordes con color de dominante", DOMINANTS)]
    said = [plural(n, one, many) for one, many, kinds in groups if (n := sum(q in kinds for _, q in singles))]
    out.append(reply("¿Dónde caben séptimas?", tr("{chords}. La mayor da reposo; la de dominante empuja al acorde que sigue.", chords=explain.listed(said)) if said else tr("No falta ninguna."),
                     [place(c["beat"], c["options"][0]["chords"]) for c, _ in singles]))

    sung = []
    qualities = {c["beat"]: q for c, q in singles}
    for c in parts:
        tension = sung_tension(song, c, qualities.get(c["beat"], c["quality"]), melody) if c["root"] is not None else None
        if tension:
            sung.append((c, tension))
    tensions = offers(("min11", "maj7#11", "maj9", "min9", "13"), ("seventh",))
    if melody:
        names = list(dict.fromkeys(t["name"] for _, t in sung))
        out.append(reply("¿Canta la voz tensiones?", plural(len(sung), "{n} vez se apoya en {tensions} del acorde.", "{n} veces se apoya en {tensions} del acorde.", tensions=explain.listed(names))
                         if sung else tr("Se apoya casi siempre en notas del acorde."),
                         [{**place(c["beat"], [c]), "name": tr("{chord}, {tension}", chord=chord_name(c, c["key"]), tension=t["name"])} for c, t in sung]))
    out.append(reply("¿Dónde caben novenas, oncenas o trecenas?", joined(
        plural(len(tensions), "En {n} lugar, con notas de la tonalidad.", "En {n} lugares, con notas de la tonalidad."),
        tr("Sobre un acorde mayor, la oncena se evita porque roza con la tercera, salvo que sea aumentada.")) if tensions else tr("En ninguno sin rozar con el acorde o con la voz."), tensions))

    has = [(a, b) for a, b in pairs if is_secondary(a, b)]
    more = [p for p in offers(("7", "7b9"), ("passing",)) if p["beat"] not in [a["beat"] for a, _ in has]]
    seen = [explain.numeral_of(a, b) for a, b in has]
    names = list(dict.fromkeys(filter(None, seen)))
    out.append(reply("¿Tiene dominantes secundarios?", joined(
        tr("Todavía no tiene.") if not has else tr("Ya tiene {n} ({chords}).", n=len(has), chords=explain.listed(names)) if names else tr("Ya tiene {n}.", n=len(has)),
        more and plural(len(more), "Caben en {n} lugar más.", "Caben en {n} lugares más.")),
                     [place(a["beat"], [a]) for a, _ in has] + more))

    runs = [(a, b, c) for a, b, c in zip(parts, parts[1:], parts[2:]) if None not in (a["root"], b["root"], c["root"])
            and is_minor(a) and (b["quality"] in DOMINANTS or b["quality"] in ("maj", "add9") or hangs(b)) and (a["acts"] - c["acts"]) % 12 == 2 and (b["acts"] - c["acts"]) % 12 == 7]
    home = sum((c["acts"] - c["key"]["tonic"]) % 12 == 0 for *_, c in runs)
    more = offers(("ii-V",))
    out.append(reply("¿Tiene II–V–I?", joined(
        tr("Ya tiene {n}: {home} hacia la tónica y {others} hacia otros acordes.", n=len(runs), home=home, others=len(runs) - home) if runs else tr("Todavía no tiene."),
        more and plural(len(more), "Se puede formar en {n} lugar más.", "Se puede formar en {n} lugares más.")),
                     [place(a["beat"], [a, b, c]) for a, b, c in runs] + more))

    for question, (ids, what) in KINDS.items():
        found = offers(ids)
        out.append(reply(question, plural(len(found), "En {n} lugar, {what}.", "En {n} lugares, {what}.", what=tr(what)) if found else tr("No hay ningún lugar donde convenga."), found))

    usual = {c["beat"]: c["options"][0]["id"] for c in calm if "optional" not in c}
    daring = [c for c in whole if "optional" not in c and usual.get(c["beat"]) != c["options"][0]["id"]]
    clashing = sum("clash" in c["options"][0] for c in daring)
    out.append(reply("¿Qué cambia en Atrevido?", joined(
        plural(len(daring), "Recomienda otra cosa en {n} lugar.", "Recomienda otra cosa en {n} lugares."),
        plural(clashing, "{n} puede chocar con la voz.", "{n} pueden chocar con la voz.") if clashing else melody and tr("Ninguno choca con la voz."))
                     if daring else tr("Recomienda lo mismo que el nivel Jazz; solo hay más opciones en cada lugar."), [place(c["beat"], c["options"][0]["chords"], 3) for c in daring]))
    return out
