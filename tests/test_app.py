import ast
import errno
import hashlib
import io
import json
import os
import re
import shutil
import socket
import ssl
import subprocess
import sys
import time
import unicodedata
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Barrier, Event, Thread

import httpx
import imageio_ffmpeg
import numpy as np
import pytest
from fastapi.testclient import TestClient

from chordmaker import NAME, REPOSITORY, analysis, audio, chords, door, explain, harmony, languages, lettering, library, links, lyrics, melody, midi, models, moving, nets, network, notes, opportunities, pdf, place, placer, refine, reharmony, rhythm, secure, server, store, text, translate, transpose, trouble, underlay, updates, weights, window, work, writer
from chordmaker.beats import BeatTracker, group_bars, steady_beats
from chordmaker.server import create_app

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
RATE = 22050


def song_samples(progression, beat=0.5):
    """Four beats per chord: sustained notes plus a click, louder on the first beat of the bar."""
    parts = []
    t = np.arange(int(RATE * beat)) / RATE
    for notes in progression:
        for b in range(4):
            tone = sum(np.sin(2 * np.pi * 440 * 2 ** ((n - 69) / 12) * h * t) / h ** 1.5 for n in notes for h in (1, 2, 3, 4))
            click = np.random.default_rng(0).normal(size=len(t)) * np.exp(-t * 60) * (3 if b == 0 else 1)
            parts.append(tone * np.exp(-t * 2) + click)
    y = np.concatenate(parts)
    return (y / np.abs(y).max() * 0.8).astype(np.float32)


def encode(samples, *options, inputs=()):
    cmd = [FFMPEG, "-v", "error", "-y", *inputs, "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-", *options]
    subprocess.run(cmd, input=samples.tobytes(), check=True)


C, AM, F, G = (36, 48, 52, 55, 60), (33, 45, 48, 52, 57), (41, 53, 57, 60, 65), (43, 50, 55, 59, 62)


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    return TestClient(create_app(tmp_path_factory.mktemp("data")), base_url="http://localhost")


@pytest.fixture(scope="module")
def song(client, tmp_path_factory):
    path = tmp_path_factory.mktemp("in") / "a.mp3"
    encode(song_samples([C, AM, F, G] * 4), str(path))
    response = client.post("/api/songs", files={"file": ("Canción ñ.mp3", path.read_bytes())})
    assert response.status_code == 200, response.text
    return response.json()


def edits(song):
    return {k: song[k] for k in ("title", "keys", "beatsPerBar", "bars", "chords", "revision")}


def test_finds_the_chords_beats_and_key(song):
    key = harmony.key_at(song["keys"], 0)
    found = [harmony.chord_name(c, key) for c in song["chords"] if c["root"] is not None]
    assert found[:8] == ["C", "Am", "F", "G"] * 2
    assert abs(song["tempo"] - 120) <= 2
    assert song["keys"] == [{"beat": 0, "tonic": 0, "mode": "major"}]
    assert song["title"] == "Canción ñ" and song["video"] is False


def test_edits_are_kept_and_exported(client, song):
    changed = edits(song)
    changed["title"] = "Otra"
    changed["chords"][0] = {"beat": 0, "root": 10, "quality": "min7", "bass": 8, "doubtful": False}
    url = f"/api/songs/{song['id']}"
    assert client.put(url, json=changed).json() == {"revision": 1}
    assert client.put(url, json=edits(song)).status_code == 409  # an older copy on another device
    again = client.get(url).json()
    assert again["title"] == "Otra" and again["chords"][0]["bass"] == 8 and again["beats"] == song["beats"]
    assert client.get("/api/songs").json()[0]["title"] == "Otra"
    assert client.get(url + "/pdf").content.startswith(b"%PDF")
    text = client.get(url + "/text").text
    assert "Título: Otra" in text and "Bbm7/Ab" in text
    assert "(detectado -> corregido):\n# compás 1, pulso 1" in text and "C -> Bbm7/Ab" in text


@pytest.mark.parametrize("break_it", [
    lambda e: e["chords"].reverse(),
    lambda e: e["chords"][0].update(quality="nope"),
    lambda e: e["chords"][0].update(root=None),
    lambda e: e["chords"][-1].update(beat=99999),
    lambda e: e["chords"][-1].update(beat=e["chords"][-1]["beat"] + 0.3),
    lambda e: e.update(bars=[4, 4]),
    lambda e: e.update(title=""),
    lambda e: e.update(keys=[]),
    lambda e: e["keys"][0].update(beat=2),
])
def test_broken_edits_are_refused(client, song, break_it):
    before = client.get(f"/api/songs/{song['id']}").json()
    bad = edits(before)
    bad = json.loads(json.dumps(bad))
    break_it(bad)
    assert client.put(f"/api/songs/{song['id']}", json=bad).status_code == 422
    assert client.get(f"/api/songs/{song['id']}").json() == before


def test_video_and_formats_browsers_cannot_play(client, tmp_path):
    samples = song_samples([C, G] * 2)
    picture = ("-f", "lavfi", "-i", "color=c=blue:s=64x64:r=5")
    encode(samples, "-shortest", "-pix_fmt", "yuv420p", str(tmp_path / "v.mp4"), inputs=picture)
    encode(samples, "-shortest", str(tmp_path / "v.avi"), inputs=picture)
    video = client.post("/api/songs", files={"file": ("v.mp4", (tmp_path / "v.mp4").read_bytes())}).json()
    assert video["video"] is True
    other = client.post("/api/songs", files={"file": ("v.avi", (tmp_path / "v.avi").read_bytes())}).json()
    assert other["video"] is False
    part = client.get(f"/api/songs/{other['id']}/media", headers={"Range": "bytes=0-9"})
    assert part.status_code == 206 and other["media"] == "media.m4a"


def test_the_recording_is_served_in_parts_on_the_clock_of_the_chart(client, song):
    def part(start, frames):
        reply = client.get(f"/api/songs/{song['id']}/sound", params={"rate": 48000, "start": start, "frames": frames})
        assert reply.status_code == 200
        return np.frombuffer(reply.content, dtype="<i2").reshape(-1, 2)

    whole = part(0, 2_000_000)
    assert abs(len(whole) / 48000 - song["duration"]) < 0.05
    assert np.array_equal(np.concatenate([part(0, 1000), part(1000, 1000)]), whole[:2000])
    assert len(part(len(whole), 1000)) == 0


def test_files_without_audio_leave_nothing_behind(client):
    before = client.get("/api/songs").json()
    response = client.post("/api/songs", files={"file": ("foto.jpg", b"not audio")})
    assert response.status_code == 422 and "no tiene sonido" in response.json()["detail"]
    assert client.get("/api/songs").json() == before


def test_other_websites_cannot_use_the_server(client, song):
    assert client.delete(f"/api/songs/{song['id']}", headers={"Origin": "https://evil.example"}).status_code == 403
    assert client.get("/api/songs", headers={"Host": "evil.example"}).status_code == 403
    assert client.get("/api/songs", headers={"Host": "192.168.1.5:8765"}).status_code == 403
    assert client.get("/api/songs/..%2f..%2fetc").status_code == 404


def test_local_network_is_opt_in(tmp_path):
    lan = TestClient(create_app(tmp_path, lan=True), base_url="http://192.168.1.5:8765")
    assert lan.get("/api/songs").status_code == 200
    assert lan.get("/api/songs", headers={"Host": "evil.example:8765"}).status_code == 403
    assert lan.get("/api/songs", headers={"Host": "8.8.8.8:8765"}).status_code == 403
    assert lan.get("/api/songs", headers={"Origin": "http://192.168.1.9:8765"}).status_code == 403


def test_delete(client, tmp_path):
    encode(song_samples([C, G]), str(tmp_path / "a.wav"))
    added = client.post("/api/songs", files={"file": ("a.wav", (tmp_path / "a.wav").read_bytes())}).json()
    assert client.delete(f"/api/songs/{added['id']}").status_code == 200
    assert client.get(f"/api/songs/{added['id']}").status_code == 404
    assert client.delete(f"/api/songs/{added['id']}").status_code == 404


def test_a_song_that_is_playing_is_deleted_whole_for_everybody(tmp_path, monkeypatch):
    """Windows does not delete a file that another device is listening to. What stays is not a song, and goes later."""
    shelf, folder = store.Store(tmp_path), tmp_path / ("a" * 12)
    (folder / "earlier" / "1").mkdir(parents=True)
    shelf.save({"id": folder.name, "chords": []})
    (folder / "source.mp3").write_bytes(b"sound")
    whole = Path.unlink
    with monkeypatch.context() as windows:
        windows.setattr(Path, "unlink", lambda self, **more: whole(self, **more) if self.name != "source.mp3" else exec("raise PermissionError"))
        shelf.delete(folder.name)
    assert sorted(p.name for p in folder.iterdir()) == ["half", "source.mp3"] and shelf.list() == []
    with pytest.raises(KeyError):
        shelf.load(folder.name)
    store.Store(tmp_path)
    assert folder.exists()  # it could be a song that another window adds now
    os.utime(folder / "half", (0, 0))
    store.Store(tmp_path)
    assert not folder.exists()


def test_what_was_left_halfway_never_takes_a_song_with_it(tmp_path):
    song = {"id": "b" * 12, "title": "Mía", "duration": 1, "tempo": 100, "created": 1, "keys": [{"beat": 0, "tonic": 0, "mode": "major"}], "beats": [0.0], "chords": []}
    (tmp_path / song["id"]).mkdir()
    store.Store(tmp_path).save(song)
    (tmp_path / song["id"] / "half").touch()
    os.utime(tmp_path / song["id"] / "half", (0, 0))
    (tmp_path / ("c" * 12)).mkdir()
    (tmp_path / ("c" * 12) / "song.json").write_text("")  # a power cut
    assert [s["title"] for s in store.Store(tmp_path).list()] == ["Mía"]


def test_deleting_a_song_stops_what_was_being_done_with_it(client, short, monkeypatch):
    song, began = upload(client, short / "plain.mp3"), Event()

    def forever(*given):
        began.set()
        while True:
            work.breathe()
            time.sleep(0.02)
    monkeypatch.setattr(library, "analyse", forever)
    assert client.post(f"/api/songs/{song['id']}/redetect").status_code == 200 and began.wait(10)
    assert client.delete(f"/api/songs/{song['id']}").status_code == 200
    until(lambda: client.app.state.work.tasks == [])
    assert not client.app.state.store.folder(song["id"]).exists()


def test_a_correction_whose_answer_was_lost_is_no_conflict(client, song):
    url = f"/api/songs/{song['id']}"
    mine = edits(client.get(url).json())
    first = client.put(url, json=mine).json()
    assert client.put(url, json=mine).json() == first == {"revision": mine["revision"] + 1}
    assert client.put(url, json={**mine, "title": "De otro dispositivo"}).status_code == 409


def test_steady_pulse_ignores_a_jump_to_triplets():
    logits = np.full(3000, -8.0)
    logits[::30] = 4
    logits[1200:1800:10] = 4
    beats = steady_beats(logits)
    assert set(np.diff(beats)) <= {29, 30, 31} and abs(len(beats) - 100) <= 1


def test_bars_survive_a_missed_and_a_false_downbeat():
    down = np.where(np.arange(48) % 3 == 1, 4.0, -6.0)
    down[7], down[20] = -3, 2
    assert group_bars(down) == (list(range(1, 48, 3)), 3)


def test_pdf_handles_long_titles_and_crowded_bars():
    song = {"title": "Título larguísimo " * 12, "keys": [{"beat": 0, "tonic": 1, "mode": "major"}, {"beat": 40, "tonic": 2, "mode": "major"}], "tempo": 90, "beatsPerBar": 4,
            "beats": list(range(400)), "bars": list(range(2, 400, 4)),
            "chords": [{"beat": b, "root": b % 12, "quality": "hdim7", "bass": (b + 3) % 12} for b in range(400)]}
    assert pdf.render(song).count(b"/Type /Page\n") == 2


def test_the_pdf_says_what_made_it_and_links_to_it(song):
    made = pdf.render(song)
    assert f"(https://{REPOSITORY})".encode() in made and f"/Creator ({NAME})".encode() in made
    assert all(ord(letter) in pdf.pdfmetrics.getFont("Brand").face.charToGlyph for letter in NAME.lower())


@pytest.mark.parametrize("title, fonts", [
    ("그 후로 오랫동안", {"NotoSansKR-Regular"}),
    (unicodedata.normalize("NFD", "손승연 é"), {"NotoSansKR-Regular", "DejaVuSans-Bold"}),
    ("听妈妈的话「现场」", {"NotoSansSC-Regular"}),
    ("一千年以後 太原站現場版", {"NotoSansTC-Regular"}),
    ("東京事変", {"NotoSansJP-Regular"}),
    ("直 ヒカル", {"NotoSansJP-Regular"}),
    ("朱镕基", {"NotoSansSC-Regular"}),
    ("Группа крови Ελλάδα Diễm Xưa", {"DejaVuSans-Bold"}),
])
def test_titles_find_a_font_with_their_letters(title, fonts):
    runs = lettering.runs(title)
    assert "".join(text for _, text in runs) == unicodedata.normalize("NFC", title)
    assert {font for font, text in runs if text.strip()} == fonts
    assert all(lettering.has(font, c) for font, text in runs for c in text)


@pytest.mark.parametrize("text, right", [("Hasta que me olvides", True), ("널 잊지 못해", True), ("后来 𠮷", True), ("Кино 7", True),
                                         ("انت عمري", False), ("תודה", False), ("รักแท้", False), ("तुम ही हो", False)])
def test_scripts_that_would_come_out_wrong_are_known(text, right):
    assert lettering.writes(text) is right


def lead_sheet(bars, chord_every=4):
    beats = bars * 4
    return {"title": "T", "keys": [{"beat": 0, "tonic": 0, "mode": "major"}], "tempo": 60, "beatsPerBar": 4, "beats": [1.0 + b for b in range(beats)],
            "bars": list(range(0, beats, 4)), "chords": [{"beat": b, "root": 0, "quality": "maj", "bass": None} for b in range(0, beats, chord_every)]}


def test_words_go_under_the_beat_where_they_are_sung():
    song = lead_sheet(8)
    # Before the first beat, a little before the second one, halfway through the third, and after the last.
    words = underlay.words([[[0.2, 0.9, "Oh "], [1.9, 2.4, "sí"]], [[3.5, 4, "ven"]], [[90, 91, "ya"]]], song["beats"])
    assert [word.beat for word in words] == [0, 1, 2.5, 31.99]
    assert [word.first for word in words] == [True, False, True, True]
    first, last = pdf.rows_of(harmony.numbered_bars(song), words, {}, 4)
    step = first.bars[0].left[1]
    assert first.spots == pytest.approx([first.bars[0].x + 6 + step * at for at in (0, 1, 2.5)])
    assert last.spots[0] + lettering.width(last.words[0].pieces, last.size) <= pdf.WIDTH - pdf.MARGIN + 0.1


@pytest.mark.parametrize("sung, columns", [("sol ", 4), ("voces ", 2), ("larguísimamente ", 1)])
def test_bars_get_wider_where_the_words_do_not_fit(sung, columns):
    song = lead_sheet(8)
    lines = [[[1 + i / 2, 1.5 + i / 2, sung] for i in range(32)]]  # two words in each beat of the first four bars
    rows = pdf.rows_of(harmony.numbered_bars(song), underlay.words(lines, song["beats"]), {}, 4)
    assert [len(row.bars) for row in rows] == [columns] * (4 // columns) + [4]
    assert [bar.number for row in rows for bar in row.bars] == list(range(1, 9))
    assert sum(len(row.words) for row in rows) == 32
    for row in rows:
        ends = [x + lettering.width(word.pieces, row.size) for x, word in zip(row.spots, row.words)]
        assert all(end <= x + 0.1 for end, x in zip(ends, row.spots[1:]))
        assert not row.words or row.spots[0] >= pdf.MARGIN - 0.1 and ends[-1] <= pdf.WIDTH - pdf.MARGIN + 0.1


def test_a_bar_with_far_too_many_words_still_keeps_them_all():
    song = lead_sheet(1)
    words = underlay.words([[[1 + i / 50, 1 + i / 50, "palabra "] for i in range(60)]], song["beats"])
    (row,) = pdf.rows_of(harmony.numbered_bars(song), words, {}, 4)
    assert len(row.spots) == 60 and row.size < underlay.SIZE
    assert pdf.render(song, [[[1, 2, "palabra "]] * 60]).startswith(b"%PDF")


def test_the_pdf_carries_the_lyrics_if_asked(client, song):
    url, kept = f"/api/songs/{song['id']}", client.app.state.store.folder(song["id"]) / store.LYRICS
    before = kept.read_text("utf-8") if kept.is_file() else None
    try:
        kept.unlink(missing_ok=True)
        assert "no tiene letra" in client.get(url + "/pdf?lyrics=true").json()["detail"]
        kept.write_text(json.dumps({"lines": [[[1, 2, "널 "], [2, 3, "잊지"]]]}), "utf-8")
        for version in ("original", "jazz"):
            plain, sung = (client.get(f"{url}/pdf?version={version}{more}").content for more in ("", "&lyrics=true"))
            assert b"NotoSansKR" in sung and b"NotoSansKR" not in plain
        kept.write_text(json.dumps({"lines": [[[1, 2, "عمري"]]]}), "utf-8")
        assert "alfabeto" in client.get(url + "/pdf?lyrics=true").json()["detail"]
        assert client.get(url + "/pdf").status_code == 200
    finally:
        kept.unlink(missing_ok=True) if before is None else kept.write_text(before, "utf-8")


def test_titles_leave_out_emoji_and_fit_the_page():
    assert lettering.runs("🎵 Imagine 🎵 Live") == [("DejaVuSans-Bold", "Imagine Live")]
    long = lettering.runs("그 후로 JJ Lin 오랫동안 " * 20)
    short = lettering.shorten(long, 12, 400)
    assert short[-1][1].endswith("…") and 370 < lettering.width(short, 12) <= 400
    assert lettering.shorten(short, 12, 400.1) == short


def test_text_has_one_slot_per_beat():
    chord = {"root": 6, "quality": "maj", "bass": None, "doubtful": False}
    song = {"title": "T", "keys": [{"beat": 0, "tonic": 6, "mode": "major"}], "beatsPerBar": 4, "tempo": 60, "beats": [i + 0.96 for i in range(9)],
            "bars": [1, 5], "chords": [{**chord, "beat": 1}, {**chord, "beat": 3, "bass": 10, "doubtful": True}]}
    song["detected"] = {"chords": song["chords"][:1]}
    lines = text.render(song).splitlines()
    bars = [[part.split() for part in line.split("|")] for line in lines if "|" in line and not line.startswith("#")]
    assert bars == [[["0"], ["0:01.0"], ["."]],
                    [["1"], ["0:02.0"], ["Gb", ".", "Gb/Bb?", "."]],
                    [["2"], ["0:06.0"], [".", ".", ".", "."]]]
    assert lines[-1] == "# compás 1, pulso 3 (0:04.0): Gb -> Gb/Bb"


def test_same_chord_over_another_bass_is_a_new_chord():
    c_major = chords.QUALITIES.index("maj")
    scores = np.full((8, 170), -8.0)
    scores[:, c_major] = -0.1
    low = np.full((8, 12), np.log(0.02))
    low[:4, 0] = low[4:, 4] = np.log(0.78)
    key = {"tonic": 0, "mode": "major"}
    assert [(c["beat"], harmony.chord_name(c, key)) for c in analysis.chart(scores, low)] == [(0, "C"), (4, "C/E")]
    assert [harmony.chord_name(c, key) for c in analysis.chart(scores)] == ["C"]


def test_bass_is_only_trusted_when_there_is_a_bass():
    def tone(*notes):
        t = np.arange(RATE * 4) / RATE
        return sum(np.sin(2 * np.pi * 440 * 2 ** ((n - 69) / 12) * t) for n in notes).astype(np.float32) / 4

    beats = [0.0, 1.0, 2.0, 3.0]
    assert notes.bass_log_probs(notes.loudness(tone(52, 55, 60), beats)) is None
    assert set(notes.bass_log_probs(notes.loudness(tone(28, 55, 60, 64), beats)).argmax(1)) == {4}


def modulating_song():
    """Eight bars of I IV V I in Db, then the same in D."""
    return [{"beat": 4 * i, "root": (root + (1 if i < 16 else 2)) % 12, "quality": "maj", "bass": None, "doubtful": False}
            for i, root in enumerate((0, 5, 7, 0) * 8)]


def test_finds_key_changes_but_not_borrowed_chords():
    chords_ = modulating_song()
    assert harmony.detect_keys(chords_, 128) == [{"beat": 0, "tonic": 1, "mode": "major"}, {"beat": 64, "tonic": 2, "mode": "major"}]
    chords_[6] = {**chords_[6], "root": 3, "quality": "7"}
    assert len(harmony.detect_keys(chords_, 64)) == 1


def test_songs_from_older_versions_still_open():
    old = {"beats": list(range(128)), "chords": modulating_song(), "key": {"tonic": 1, "mode": "major"}}
    assert [k["tonic"] for k in store.upgrade(dict(old))["keys"]] == [1, 2]
    chosen = store.upgrade({**old, "key": {"tonic": 10, "mode": "minor"}})
    assert chosen["keys"] == [{"beat": 0, "tonic": 10, "mode": "minor"}] and "key" not in chosen


def test_misread_bass_is_ignored():
    c_major = chords.QUALITIES.index("maj")
    scores = np.full((8, 170), -8.0)
    scores[:, c_major] = -0.1
    low = np.full((8, 12), np.log(0.02))
    low[:, 4] = np.log(0.78)
    assert [c["bass"] for c in analysis.chart(scores, low)] == [None]


@pytest.mark.parametrize("cents", [0, 40, -40])
def test_detuned_recordings_give_the_same_chords(cents, tmp_path):
    samples = song_samples([C, AM, F, G] * 2)
    path = tmp_path / "a.wav"
    encode(samples, "-af", f"asetrate={round(RATE * 2 ** (cents / 1200))},aresample={RATE}", str(path))
    result = analysis.analyse(path)
    key = harmony.key_at(result["keys"], 0)
    assert [harmony.chord_name(c, key) for c in result["chords"] if c["root"] is not None][:8] == ["C", "Am", "F", "G"] * 2


def test_a_loud_fourth_turns_a_close_call_into_a_suspended_chord():
    scores = np.full((4, 170), -8.0)
    scores[:, chords.QUALITIES.index("maj")] = np.log(0.5)
    scores[:, chords.QUALITIES.index("sus4")] = np.log(0.3)
    loud = np.zeros((4, 84))
    loud[:, [36, 41, 43]] = 1  # C, F and G
    named = [harmony.chord_name(c, {"tonic": 2, "mode": "major"}) for c in analysis.chart(chords.favour_suspended(scores, notes.suspended(loud)))]
    assert named == ["Csus4"]
    loud[:, 40] = 1  # and E
    assert [c["quality"] for c in analysis.chart(chords.favour_suspended(scores, notes.suspended(loud)))] == ["maj"]


def test_hears_the_seventh_and_the_flat_fifth(tmp_path):
    d_half, g7, c_minor = (38, 53, 56, 60, 65), (43, 53, 59, 62, 65), (36, 51, 55, 58, 63)
    path = tmp_path / "a.mp3"
    encode(song_samples([d_half, g7, c_minor, c_minor] * 4), str(path))
    found = [(c["root"], c["quality"]) for c in analysis.analyse(path)["chords"]]
    assert found.count((2, "hdim7")) >= 3 and (7, "7") in found and (0, "min7") in found


def test_second_opinion_adds_up_and_leaves_silence_alone():
    rng = np.random.default_rng(0)
    scores, loud = np.log(rng.dirichlet(np.ones(170), 6)), rng.random((6, 84))
    out = refine.Refiner()(scores, loud)
    assert np.allclose(np.exp(out).sum(1), 1)
    assert np.allclose(out[:, 169] - out[:, 168], scores[:, 169] - scores[:, 168])


def test_the_key_settles_close_calls_but_keeps_borrowed_chords():
    e_minor, e_major, c_sharp_dim = 4 * 14, 4 * 14 + 1, 14 + chords.QUALITIES.index("dim7")
    scores = np.full((3, 170), -9.0)
    scores[0, [e_minor, e_major]] = np.log([0.45, 0.5])
    scores[1, [e_minor, e_major]] = np.log([0.1, 0.8])
    scores[2, [c_sharp_dim, e_minor]] = np.log([0.6, 0.35])
    in_c = chords.favour_key(scores, [{"beat": 0, "tonic": 0, "mode": "major"}])
    assert list(in_c.argmax(1)) == [e_minor, e_major, c_sharp_dim]
    assert np.allclose(np.exp(in_c).sum(1), 1)
    # From the second beat on the key is E, where the major chord belongs.
    then_in_e = chords.favour_key(scores, [{"beat": 0, "tonic": 0, "mode": "major"}, {"beat": 1, "tonic": 4, "mode": "major"}])
    assert np.exp(then_in_e)[1, e_major] > 0.8


def test_a_bass_that_walks_for_one_beat_is_written():
    b_minor, e_major, a_major = 11 * 14, 4 * 14 + 1, 9 * 14 + 1
    scores, low = np.full((8, 170), -8.0), np.full((8, 12), np.log(0.05))
    scores[:2, b_minor] = scores[2:4, e_major] = scores[4:, a_major] = -0.2
    for beat, note in enumerate((11, 9, 8, 8, 9, 9, 9, 9)):
        low[beat, note] = np.log(0.45)
    named = [harmony.chord_name(c, {"tonic": 2, "mode": "major"}) for c in analysis.chart(scores, low)]
    assert named == ["Bm", "Bm/A", "E/G#", "A"]


def test_a_tie_between_suspended_and_dominant_is_suspended():
    dominant, suspended = (8 * 14 + chords.QUALITIES.index(q) for q in ("7", "sus4"))
    scores = np.full((2, 170), -8.0)
    scores[0, [dominant, suspended]] = np.log([0.5, 0.4])
    scores[1, [dominant, suspended]] = np.log([0.6, 0.2])
    assert list(refine.blend(scores, scores).argmax(1)) == [suspended, dominant]


@pytest.mark.parametrize("tonic, mode, root, quality, bass, name", [
    (2, "major", 10, "maj7", None, "Bbmaj7"),
    (2, "major", 6, "7", 10, "F#7/A#"),
    (2, "minor", 1, "dim7", None, "C#dim7"),
    (2, "minor", 9, "7", 1, "A7/C#"),
    (3, "major", 2, "7", 6, "D7/F#"),
    (0, "major", 6, "hdim7", None, "F#m7b5"),
    (0, "major", 1, "maj7", None, "Dbmaj7"),
    (0, "major", 3, "dim7", None, "Ebdim7"),
    (6, "major", 11, "maj", 1, "B/Db"),
    (1, "major", 5, "7", 9, "F7/A"),
    (6, "major", 8, "min9b5", 2, "Abm9b5/D"),
    (7, "major", 0, "maj7b5", 6, "Cmaj7b5/F#"),
    (7, "major", 4, "7#5b9", None, "E7#5b9"),
    (7, "major", 2, "7#11", 8, "D7#11/G#"),
])
def test_chords_are_spelled_as_in_sheet_music(tonic, mode, root, quality, bass, name):
    assert harmony.chord_name({"root": root, "quality": quality, "bass": bass}, {"tonic": tonic, "mode": mode}) == name


def test_altered_dominants_are_named_when_their_note_is_clear():
    b_flat, f = {"beat": 0, "root": 10, "quality": "7", "bass": None}, {"beat": 2, "root": 5, "quality": "aug", "bass": None}
    loud = np.zeros((4, 84))
    loud[:2, [34, 38, 41, 44, 47]] = 1  # Bb, D, F, Ab and Cb
    loud[2:, [29, 33, 37, 39]] = 1  # F, A, C# and Eb
    assert [c["quality"] for c in notes.alter_dominants([b_flat, f], loud)] == ["7b9", "7#5"]
    loud[:2, 47] = 0.5
    loud[2:, 39] = 0.5
    assert [c["quality"] for c in notes.alter_dominants([b_flat, f], loud)] == ["7", "aug"]
    loud[0, 47] = 1
    assert notes.alter_dominants([b_flat, {**b_flat, "beat": 1}], loud[:2])[0]["quality"] == "7"


def test_a_clear_root_over_its_third_is_an_inversion():
    b_flat_minor, g_flat = 10 * 14 + chords.QUALITIES.index("min7"), 6 * 14 + chords.QUALITIES.index("maj")
    scores = np.full((2, 170), -8.0)
    scores[:, [b_flat_minor, g_flat]] = np.log([0.6, 0.3])
    loud = np.zeros((2, 84))
    loud[:, [10, 37, 41, 44]] = 1  # Bb in the bass, Db, F and Ab
    loud[1, 42] = 1  # and Gb on the second beat
    low = notes.bass_log_probs(loud)
    assert list(chords.favour_inversions(scores, notes.on_the_third(loud, low), np.zeros((2, 12))).argmax(1)) == [b_flat_minor, g_flat]
    loud[1, [10, 13]] = 0, 1  # with Db in the bass it is not an inversion over its third
    low = notes.bass_log_probs(loud)
    assert chords.favour_inversions(scores, notes.on_the_third(loud, low), np.zeros((2, 12))).argmax(1)[1] == b_flat_minor
    assert not notes.on_the_third(loud, None).any()


def test_a_clear_minor_seventh_stays_when_the_melody_sings_its_sixth():
    b_flat_minor, g_flat = 10 * 14 + chords.QUALITIES.index("min7"), 6 * 14 + chords.QUALITIES.index("maj7")
    scores = np.full((3, 170), -8.0)
    scores[0, [b_flat_minor, g_flat]] = np.log([0.9, 0.05])
    scores[1, [b_flat_minor, g_flat]] = np.log([0.5, 0.4])  # not sure
    scores[2, [b_flat_minor, g_flat]] = np.log([0.9, 0.05])
    loud = np.zeros((3, 84))
    loud[:, [10, 37, 41, 42]] = 1  # Bb in the bass, Db, F and Gb
    loud[2, 37] = 0.5  # sure, but the Db hardly sounds
    minor = chords.clearly_minor(scores, notes.heard_notes(loud))
    named = chords.favour_inversions(scores, notes.on_the_third(loud, notes.bass_log_probs(loud)), minor).argmax(1)
    assert list(named) == [b_flat_minor, g_flat, g_flat]


def pushed_song(early):
    """Eight bars of C and F, two beats each. In the bars of `early`, F is heard from the "and" of the second beat."""
    c, f = chords.QUALITIES.index("maj"), 5 * 14 + chords.QUALITIES.index("maj")
    halves = np.full((64, 170), -8.0)
    for bar in range(8):
        change = 8 * bar + (3 if bar in early else 4)
        halves[8 * bar:change, c] = halves[change:8 * bar + 8, f] = -0.1
    first, second = halves[::2], halves[1::2]
    whole = np.logaddexp(first, second) - np.log(2)
    whole[[4 * bar + 1 for bar in early], f] += 0.1  # the new chord is the one that stands out
    return whole, first, second


def test_a_chord_that_usually_comes_early_is_written_on_its_beat():
    starts = lambda scores: [c["beat"] for c in analysis.chart(scores)]
    bars = list(range(0, 32, 4))
    on_the_beat = list(range(0, 32, 2))
    scores, first, second = pushed_song(range(8))
    assert starts(scores) != on_the_beat
    assert starts(rhythm.without_what_comes_early(scores, first, second, bars, 4)) == on_the_beat
    scores, first, second = pushed_song([5, 6])  # twice in a song is not a habit
    assert np.array_equal(rhythm.without_what_comes_early(scores, first, second, bars, 4), scores)


def test_beats_before_the_first_bar_count_back_from_it():
    assert list(rhythm.places_in_bar(8, [1, 5], 4)) == [3, 0, 1, 2, 3, 0, 1, 2]
    assert list(rhythm.places_in_bar(3, [], 4)) == [0, 1, 2]
    assert rhythm.in_halves([0.0, 1.0], 3.0) == [0.0, 0.5, 1.0, 2.0]


def test_a_suspended_chord_without_its_fifth_is_a_slash_chord():
    d_sus = {"beat": 0, "root": 2, "quality": "sus4", "bass": None}
    loud = np.zeros((2, 84))
    loud[:, [26, 36, 38, 40, 43]] = 1  # D under C, D, E and G
    [found] = notes.name_slash_chords([d_sus], loud)
    assert (found["root"], found["quality"], found["bass"]) == (0, "maj", 2)
    loud[:, 45] = 1  # and A
    assert notes.name_slash_chords([d_sus], loud) == [d_sus]


def test_a_low_note_of_the_piano_is_the_bass_when_nothing_is_lower():
    loud = np.zeros((40, notes.NOTES))
    loud[:36, [2, 26, 33, 36]] = 1  # D minor over a low D, so that the song has a bass
    loud[36:, [28, 31, 36]] = 1  # C/E on E3, which spills into the notes beside it
    loud[36:, [27, 29]] = 0.5
    loud[39, 9] = 0.5  # a softer A1 underneath
    assert list(notes.bass_log_probs(loud)[[0, 36, 39]].argmax(1)) == [2, 4, 9]


def test_a_bass_that_joins_its_neighbours_by_step_counts_more():
    low = np.full((5, 12), np.log(0.05))
    for beat, note in enumerate((8, 6, 5, 9, 9)):  # Ab Gb F, then a leap to A
        low[beat, note] = np.log(0.45)
    louder = notes.favour_walking_bass(low) - low
    assert np.argwhere(louder).tolist() == [[1, 6]] and louder[1, 6] > 0
    assert notes.favour_walking_bass(None) is None


def written(line, mode="major", tonic=0, beats_per_bar=4):
    """A song from text: bars split by |, a dot where the chord goes on, and F_G when two chords share a beat."""
    symbols = {symbol: quality for quality, (symbol, _) in harmony.QUALITIES.items()}
    slots = [slot for bar in line.split("|") for slot in bar.split()]
    found = []
    for beat, slot in ((b + i / 2 if i else b, one) for b, slot in enumerate(slots) for i, one in enumerate(slot.split("_"))):
        if slot == ".":
            continue
        name, _, bass = slot.partition("/")
        size = 2 if name[1:2] in ("#", "b") else 1
        pitch = lambda n: (harmony.SHARPS if "#" in n else harmony.FLATS).index(n)
        found.append({"beat": beat, "root": pitch(name[:size]), "quality": symbols[name[size:]], "bass": pitch(bass) if bass else None, "doubtful": False})
    return {"title": "T", "tempo": 60, "beatsPerBar": beats_per_bar, "beats": list(range(len(slots))), "bars": list(range(0, len(slots), beats_per_bar)),
            "keys": [{"beat": 0, "tonic": tonic, "mode": mode}], "chords": found}


def jazz(line, kept=(), level=2, picked=None, **options):
    song = {**written(line, **options), "jazzLevel": level, "jazzPicks": [{"beat": b, "option": o} for b, o in (picked or {}).items()]}
    at = {c["beat"]: harmony.chord_name(c, song["keys"][0]) for c in reharmony.played(reharmony.reharmonise(song), kept, picked)}
    slots = [at.get(b, ".") for b in song["beats"]]
    return " | ".join(" ".join(slots[b: b + song["beatsPerBar"]]) for b in song["bars"])


@pytest.mark.parametrize("line, expected", [
    ("C . F . | G . C .", "Cmaj7 . Fmaj7 . | G7 . Cmaj7 ."),  # sevenths by function
    ("Dm . E . | Am . Fm .", "Dm7 . E7b9 . | Am7 . Fm6 ."),
    ("F . F/A . | G/F . C/E .", "Fmaj7 . Fmaj7/A . | G7/F . Cmaj7/E ."),
    ("F . F/G . | C . . .", "Fmaj7 . F/G . | Cmaj9 . . ."),  # F/G already is the dominant
    ("C . . . | . . . . | G7 . C .", "Cmaj9 . . . | Csus4 . Cmaj9 . | G7 . Cmaj7 ."),  # held chords move
    ("F . . . | . . . . | G7 . C .", "Fmaj9 . . . | Fsus2 . Fmaj9 . | G7 . Cmaj7 ."),
    ("G . . . | . . . . | C . . .", "G7sus4 . . . | G7 . . . | Cmaj9 . . ."),
    ("C . . . | F . . . | C . . .", "Cmaj9 . C7 . | Fmaj9 . Fm6 . | Cmaj9 . . ."),  # subdominant cadence
    ("Am . . . | C . . .", "Am9 . G7 . | Cmaj9 . . ."),  # no dominant, no subdominant
    ("C . . . | Bm . . . | E7 . Am .", "Cmaj9 . . . | Bm7 . . . | E7 . Am7 ."),  # F#7 would be far from the key
    ("Dm . . . | G . . . | Gm . . . | C . . .", "Dm9 . . . | G7 . . . | Gm7 . . . | Cmaj9 . . ."),  # no minor chord turns into a dominant
    ("F . . . | G/F . . . | Fm . . . | C . . .", "Fmaj9 . . . | G7/F . . . | Fm6 . . . | Cmaj9 . . ."),  # the bass stays on F
    ("Dm . . . | Gadd9 . . . | C . . .", "Dm9 . . . | G9 . . . | Cmaj9 . . ."),  # a ninth only where the song has one
    ("Em . . . | G . . . | C . . .", "Em7 . . . | Dm7 . G7 . | Cmaj9 . . ."),
])
def test_jazz_version_answers_what_the_song_lacks(line, expected):
    assert jazz(line) == expected


def test_a_minor_chord_held_two_bars_walks_down():
    assert jazz("Am . . . | . . . . | Dm . E7 . | Am . . .", mode="minor", tonic=9).startswith("Am . Am(maj7) . | Am7 . Am6 . | Dm7 . E7 .")


def test_songs_that_are_already_rich_get_no_passing_chords():
    rich = "Cmaj9 . . . | Am9 . . . | Dm9 . . . | G13 . . . | Cmaj9 . . ."
    assert advised(reharmony.reharmonise(written(rich))) == []


def test_waltzes_and_silence_are_left_whole():
    assert jazz("C . . | . . . | G7 . . | C . .", beats_per_bar=3) == "Cmaj9 . . | Csus4 Cmaj9 . | Dm7 . G7 | Cmaj7 . ."
    silent = {**written("C . . ."), "chords": [{"beat": 0, "root": None, "quality": "N", "bass": None, "doubtful": False}]}
    plan = reharmony.reharmonise(silent)
    assert plan["changes"] == [] and reharmony.played(plan) == silent["chords"]


def ways(line, beat, level=3, notes=None, **options):
    """What can be chosen on a beat, as written on the chart."""
    song = {**written(line, **options), "jazzLevel": level}
    change = next((c for c in reharmony.reharmonise(song, notes)["changes"] if c["beat"] == beat), {"options": []})
    return [" ".join(harmony.chord_name(c, song["keys"][0]) for c in o["chords"]) for o in change["options"]]


@pytest.mark.parametrize("line, expected", [
    ("C . . . | . . . . | Dm . . . | . . . . | G7 . C .", (
        "Cmaj9 . . . | . . . . | Dm9 . . . | . . . . | G7 . Cmaj7 .",
        "Cmaj9 . . . | Csus4 . Cmaj9 . | Dm9 . . . | Dsus4 . Dm9 . | G7 . Cmaj7 .",
        "Cmaj9 . . . | Cmaj9#5 . Cmaj9 . | Dm9 . . . | Dm(maj9) . Dm9 . | G7 . Cmaj7 .")),
    ("Dm . E . | Am . Fm .", ("Dm7 . E7 . | Am7 . Fm6 .", "Dm7 . E7b9 . | Am7 . Fm6 .", "Dm7 . E7b9 . | Am7 . Fm6 .")),
    ("Am . . . | C . . .", ("Am9 . . . | Cmaj9 . . .", "Am9 . G7 . | Cmaj9 . . .", "Am9 . G7 . | Cmaj9 . . .")),
    ("Em . . . | . . . . | Am . . .", ("Em7 . . . | . . . . | Am9 . . .", *["Em7 . . . | Esus4 . Em7 . | Am9 . . ."] * 2)),  # its ninth is outside C major
])
def test_each_level_dares_more_than_the_one_before(line, expected):
    assert tuple(jazz(line, level=level) for level in (1, 2, 3)) == expected


def test_a_place_offers_several_options():
    assert ways("C . . . | G7 . C .", 0) == ["Cmaj9", "Cmaj7", "C6"]
    assert ways("E . . . | Am . . .", 0, level=1) == ["E7"] and ways("E . . . | Am . . .", 0, level=2) == ["E7b9", "E7", "E7sus4", "Bm7b5 E7b9"]
    assert ways("Dm . . . | G . . . | C . . .", 4, level=2) == ["G7", "G7sus4", "G13"]
    assert ways("Em . . . | G . . . | C . . .", 4, level=2) == ["Dm7 G7", "G7sus4 G7", "G7", "G7sus4", "G13", "G7/D"]
    assert ways("F . . . | C . . .", 2)[:4] == ["Fm6", "G7", "G7sus4", "Fmaj9#5"] and ways("F . . . | C . . .", 2, level=1) == []
    assert ways("C . . . | F . . . | G . . .", 2)[:4] == ["C7", "C7sus4", "Cmaj7/E", "Cmaj9#5"]  # G# walks up to the A of F
    assert ways("C . . . | F . . . | G . . .", 2, level=2) == ["C7", "C7sus4", "Cmaj7/E", "Gm7 C7", "Edim7"]
    assert ways("C . . . | Dm . . . | C . . .", 3, level=2) == ["C#dim7", "A7b9", "A7", "A7sus4", "Cmaj7/E"]


def test_the_bold_colour_on_one_bar_goes_with_the_voice():
    plain = lambda plan: [c["beat"] for c in plan["changes"] if any(o["id"] == "colour" for o in c["options"])]
    advice = lambda plan: [c["beat"] for c in plan["changes"] if c["options"][0]["id"] == "colour" and "optional" not in c]
    line = "Fmaj7 . . . | G7 . . . | " * 6 + "C . . ."  # the C# of Fmaj9#5 walks up to the D of G7
    _, silent = sung_over(line, jazzLevel=3)
    assert advice(silent) == [2, 34]  # eight bars apart while nobody sings
    _, sung = sung_over(line, (9.0, 9.9, 76), (13.0, 13.9, 74), jazzLevel=3)  # E is in Fmaj9#5, D is not
    assert 18 in advice(sung) and 26 not in advice(sung)
    assert next(c for c in sung["changes"] if c["beat"] == 18)["options"][0]["why"].startswith("Va con la voz")
    _, rubbing = sung_over(line, (9.0, 9.9, 72), jazzLevel=3)  # C against C#
    assert 18 not in advice(rubbing)
    assert advice(sung_over(line, (9.0, 9.9, 76), jazzLevel=2)[1]) == [] == plain(sung_over(line, jazzLevel=1)[1])


def test_no_option_breaks_what_a_musician_already_ruled_out():
    minor_then_fourth = "Dm . . . | G . . . | Gm . . . | C . . . | F . . . | Em . . . | Am . . . | C . . ."
    for level in (1, 2, 3):
        plan = reharmony.reharmonise({**written(minor_then_fourth), "jazzLevel": level})
        for change in plan["changes"]:
            original = [c for c in plan["base"] if c["beat"] <= change["beat"]][-1]
            for c in (c for o in change["options"] for c in o["chords"]):
                assert not (original["quality"] == "min" and c["root"] == original["root"] and c["quality"] in reharmony.DOMINANTS)
                assert c["quality"] != "9"  # the song has no dominant with a ninth
        assert not any(c["options"][0]["id"] == "13" for c in plan["changes"] if "optional" not in c)


def test_an_optional_place_changes_nothing_until_the_person_picks_an_idea():
    line = "C . . . | A7 . . . | Dm . . . | G7 . . . | C . . ."
    plan = reharmony.reharmonise(written(line))
    ideas = next(c for c in plan["changes"] if c["beat"] == 4)
    assert ideas["optional"] and reharmony.chosen(ideas, {}) is None and [o["id"] for o in ideas["options"]] == ["ii-V", "smooth"]
    assert " | A7 . . . | " in jazz(line) and " | Em7b5 . A7 . | " in jazz(line, picked={4: "ii-V"})
    assert jazz(line, picked={4: "ii-V"}, kept=[4]) == jazz(line)
    assert not any("compás 2," in said for said in text.reasons(written(line), plan))


@pytest.mark.parametrize("line, beat, expected", [
    ("C . . . | A7 . . . | Dm . . .", 4, {"ii-V": "Em7b5 A7", "tritone": "Em7b5 Eb7", "7#5b9": "A7#5b9", "7#9": "A7#9", "smooth": "A7/C#"}),
    ("Dm . . . | G7 . . . | C . . .", 4, {"tritone": "Db7", "7b9": "G7b9", "7#5": "G7#5", "7#11": "G7#11", "13": "G13"}),  # the ii is there already
    ("Dm . . . | C . . . | F . . .", 2, {"diminished-down": "C#dim7", "leading": "Bdim7"}),
    ("C . . . | Am . . . | F . . .", 2, {"walk": "Cmaj7/B", "ii-V": "Bm7b5 E7b9"}),
    ("C . . . | Am . . . | F . . .", 6, {"walk": "Am7/G", "ii-V": "Gm7 C7", "leading": "Edim7"}),
    ("C . . . | . . . . | G7 . . .", 4, {"common": "Cdim7 Cmaj9"}),
    ("C . . . | F . . . | C . . . | Em . . . | Am . . .", 12, {"smooth": "Em7/B"}),  # C, B, A in the bass
    ("Am . . . | F . . . | C . . .", 4, {"maj7#11": "Fmaj7#11"}), ("Dm . . . | F . . . | C . . .", 0, {"min11": "Dm11"}),
])
def test_jazz_ideas_come_from_what_each_chord_does(line, beat, expected):
    song = {**written(line), "jazzLevel": 3}
    change = next(c for c in reharmony.reharmonise(song)["changes"] if c["beat"] == beat)
    found = {o["id"]: " ".join(harmony.chord_name(c, song["keys"][0]) for c in o["chords"]) for o in change["options"]}
    assert expected.items() <= found.items()


def test_an_idea_never_resolves_before_the_song_nor_moves_a_written_bass():
    offered = lambda line: {o["id"] for c in reharmony.reharmonise({**written(line), "jazzLevel": 3})["changes"] if c["beat"] in (1, 2, 3) for o in c["options"]}
    assert not offered("Gm . . . | C . . . | Am . . .") & {"ii-V", "tritone", "7", "leading", "7#5"}  # Gm already prepares C
    assert not offered("C/E . . . | F . . . | C/E . . .")
    assert not any(o.startswith(("Db7", "Dm7 Db7")) for o in ways("Em . . . | G7 . . . | C/E . . .", 4))  # the bass would not go down to C


def test_the_adventurous_level_swaps_a_dominant_now_and_then():
    line = "Dm . . . | G7 . . . | C . . . | Am . . . | " * 4
    swapped = lambda *notes: [c["beat"] for c in sung_over(line, *notes, jazzLevel=3)[1]["changes"] if c["options"][0]["id"] == "tritone" and "optional" not in c]
    assert swapped() == [20, 52]  # eight bars apart, and away from the bold colours
    assert 20 not in swapped((10.0, 11.9, 72))  # C against the Db of Db7


def test_an_altered_dominant_is_recommended_where_the_voice_sings_its_note():
    line = "Dm . . . | E7 . . . | Am . . . | F . . ."
    altered = next(o for o in advised(sung_over(line, (2.0, 3.9, 72), jazzLevel=3)[1]) if o["chords"][0]["beat"] == 4)  # C is the b13 of E7
    assert altered["id"] == "7#5b9" and "La voz ya canta la nota alterada." in altered["why"]
    assert not any(o["id"] == "7#5b9" for o in advised(sung_over(line, (2.0, 3.9, 71), jazzLevel=3)[1]))


def test_the_voice_can_sing_the_tension_of_a_chord():
    _, plan = sung_over("C . . . | Dm . . . | F . . .", (2.0, 3.9, 76))
    ninth = next(o for c in plan["changes"] if c["beat"] == 4 for o in c["options"] if o["id"] == "min9")
    assert "E5 (la novena)" in ninth["voice"]
    assert answer(plan, "¿Canta la voz tensiones?")["places"] == [{"beat": 4, "bar": 2, "name": "Dm, la novena", "level": 1}]


def test_a_short_note_that_moves_by_step_is_no_clash():
    line = "C . . . | . . . . | G7 . C ."
    _, plan = sung_over(line, (2.0, 2.4, 71), (2.4, 2.9, 69))  # B over Csus4 goes down to A
    held = next(c for c in plan["changes"] if c["beat"] == 4)["options"][0]
    assert "clash" not in held and "roza solo de paso y resuelve en A4" in held["voice"]
    _, plan = sung_over(line, (2.0, 2.4, 71), (2.4, 2.9, 67))  # it leaps away
    assert "clash" in next(c for c in plan["changes"] if c["beat"] == 4)["options"][0]


def test_an_option_says_how_it_reaches_the_next_chord():
    plan = reharmony.reharmonise({**written("Dm . . . | G7 . . . | C . . ."), "jazzLevel": 3})
    links = {o["id"]: o["link"] for c in plan["changes"] if c["beat"] == 4 for o in c["options"]}
    assert links["tritone"] == "Hacia Cmaj9: B sigue sonando, Db baja a C, F baja a E y Ab baja a G."
    assert plan["changes"][-1]["options"][0].get("link") is None


def test_the_analysis_says_in_which_bars():
    plan = reharmony.reharmonise(written("C . . . | A7 . . . | Dm . . . | G7 . . . | C . . ."))
    assert answer(plan, "¿Tiene dominantes secundarios?")["answer"].startswith("Ya tiene 1 (V7/ii).")
    assert answer(plan, "¿Tiene II–V–I?")["places"][0] == {"beat": 8, "bar": 3, "name": "Dm – G7 – C", "level": 1}
    assert [p["name"] for p in answer(plan, "¿Se puede cambiar un dominante por su sustituto tritonal?")["places"]] == ["Em7b5 – Eb7", "Db7"]
    assert answer(reharmony.reharmonise(written("F . . . | C . . .")), "¿Tiene dominantes secundarios?")["places"] == []  # G7 leads to the tonic
    beats = {c["beat"] for level in (2, 3) for c in reharmony.reharmonise({**written("C . . . | A7 . . . | Dm . . . | G7 . . . | C . . ."), "jazzLevel": level})["changes"]}
    assert all(p["beat"] in beats for a in plan["answers"] for p in a.get("places", []) if a["question"].startswith(("¿Dónde", "¿Se")))


def test_the_person_picks_another_option():
    line = "C . . . | . . . . | G7 . C ."
    assert jazz(line, picked={0: "maj6"}) == "C6 . . . | Csus4 . C6 . | G7 . Cmaj7 ."  # what follows comes back to the picked chord
    assert jazz(line, picked={4: "sus2"}) == "Cmaj9 . . . | Csus2 . Cmaj9 . | G7 . Cmaj7 ."
    assert jazz(line, picked={4: "colour"}) == jazz(line)  # out of reach on this level, so the recommended one is used
    assert jazz(line, picked={4: "sus2"}, kept=[4]) == "Cmaj9 . . . | . . . . | G7 . Cmaj7 ."


def test_every_option_is_explained():
    line = "C . . . | . . . . | Am . . . | Dm . E . | Am . . . | . . . . | F . . . | C . Bdim . | G . . . | . . . . | C . . ."
    song, plan = sung_over(line, (0.1, 1.9, 76), (4.0, 5.9, 69), jazzLevel=3)
    options = [o for c in plan["changes"] for o in c["options"]]
    assert {o["level"] for o in options} == {1, 2, 3} and all(o["why"] and o["effect"] and o["voice"] for o in options)
    assert all(len({o["id"] for o in c["options"]}) == len(c["options"]) for c in plan["changes"])
    assert plan["changes"][0]["options"][0]["voice"] == "La voz sostiene E5 (la tercera)."
    sheet = "\n".join(text.reasons(song, plan))
    assert "# Nivel de la versión jazz: 3, atrevido." in sheet
    for label in ("Con la voz: La voz sostiene E5 (la tercera).", "Efecto: ", "Ten en cuenta: ", "También puede ser: Cmaj7 | C6"):
        assert label in sheet
    assert "G# no es de la tonalidad." in sheet


def test_a_dominant_that_does_not_resolve_says_so():
    limits = lambda line: reharmony.reharmonise(written(line))["changes"][0]["options"][0]["limits"]
    assert limits("G . . . | F . . . | C . . .") == "Esta tensión espera un C y llega F, así que queda en el aire."
    assert limits("G . . . | C . . . | F . . .") is None or "en el aire" not in limits("G . . . | C . . . | F . . .")


def test_the_boldest_colour_gives_way_to_the_voice():
    _, plan = sung_over("C . . . | . . . . | G7 . C .", (2.0, 2.9, 79), jazzLevel=3)  # G against G#
    held = plan["changes"][1]["options"]
    assert [o["id"] for o in held] == ["sus4", "colour", "sus2"] and "clash" in held[1] and "chocaría" in held[0]["why"]


def test_two_chords_can_share_a_beat(client, song):
    url = f"/api/songs/{song['id']}"
    now = client.get(url).json()
    chord = {"quality": "maj", "bass": None, "doubtful": False}
    halves = [{**chord, "beat": 0, "root": 0}, {**chord, "beat": 3, "root": 10, "bass": 2}, {**chord, "beat": 3.5, "root": 3},
              {**chord, "beat": 4.0, "root": 5}, {**chord, "beat": 6.5, "root": 7}]
    assert client.put(url, json={**edits(now), "bars": list(range(0, len(now["beats"]), 4)), "chords": halves, "jazzKept": [3.5]}).status_code == 200
    again = client.get(url).json()
    assert again["chords"] == halves and [type(c["beat"]) for c in again["chords"]] == [int, int, float, int, float]
    sheet = client.get(url + "/text").text
    assert "[Bb/D Eb]" in sheet and "[. G]" in sheet and "-> [Bb/D Eb]" in sheet
    assert client.get(url + "/reharmony").status_code == 200
    assert client.get(url + "/text?version=jazz").status_code == client.get(url + "/pdf?version=jazz").status_code == client.get(url + "/pdf").status_code == 200
    client.put(url, json={**edits(now), "revision": again["revision"]})  # the other tests share this song


def test_the_jazz_version_copes_with_split_beats():
    line = "Gm . Cm7 Bb/D_Eb | F . . . | Bb . . ._Eb | F . . . | Bb . . ."
    song = {**written(line, tonic=10), "jazzLevel": 3}
    plan = reharmony.reharmonise(song)
    halves = [c["beat"] for c in reharmony.played(plan) if c["beat"] % 1]
    assert halves == [3.5, 11.5]  # the song's own ones; the added chords enter on a beat
    lines = text.reasons(song, plan)
    assert any(line.startswith("# compás 1, pulso 4 y medio: Eb -> Ebmaj7.") for line in lines)
    assert pdf.render(reharmony.jazz_song(song, plan)).startswith(b"%PDF")


def test_each_change_can_be_left_out():
    line = "Am . . . | C . . ."
    assert jazz(line, kept=[2]) == "Am9 . . . | Cmaj9 . . ."
    assert jazz(line, kept=[0, 4]) == "Am . G7 . | C . . ."


def test_the_jazz_version_is_saved_and_exported(client, song):
    url = f"/api/songs/{song['id']}"
    now = client.get(url).json()
    changes = client.get(url + "/reharmony").json()["changes"]
    left_out = changes[0]["beat"]
    picked = [{"beat": changes[1]["beat"], "option": changes[1]["options"][-1]["id"]}]
    assert client.put(url, json={**edits(now), "jazzKept": [left_out], "jazzPicks": picked, "jazzLevel": 3}).status_code == 200
    again = client.get(url).json()
    assert again["jazzKept"] == [left_out] and again["jazzPicks"] == picked and again["jazzLevel"] == 3 and again["chords"] == now["chords"]
    sheet = client.get(url + "/text?version=jazz").text
    assert "(versión jazz)" in sheet and "maj9" in sheet and sheet.count("# compás") == len(reharmony.in_use(changes, [left_out], reharmony.picks(again)))
    assert "versión jazz" not in client.get(url + "/text").text
    assert client.get(url + "/pdf?version=jazz").content.startswith(b"%PDF")
    assert client.get(url + "/pdf?version=blues").status_code == 422


def test_a_chord_corrected_in_the_jazz_version_leaves_the_original_alone(client, song):
    url = f"/api/songs/{song['id']}"
    now = client.get(url).json()
    plain = client.get(url + "/text").text
    first, last = now["chords"][0]["beat"], now["chords"][-1]["beat"]
    mine = [{"beat": first, "chord": {"root": 1, "quality": "maj7#11", "bass": None}}, {"beat": last, "chord": None}]
    assert client.put(url, json={**edits(now), "jazzEdits": mine}).status_code == 200
    again = client.get(url).json()
    assert again["jazzEdits"] == mine and again["chords"] == now["chords"]
    assert client.get(url + "/text").text == plain
    sheet = client.get(url + "/text?version=jazz").text
    assert "Dbmaj7#11" in sheet and "# Corregido a mano en la versión jazz" in sheet
    assert client.get(url + "/pdf?version=jazz").content.startswith(b"%PDF")

    assert client.put(url, json={**edits(again), "jazzEdits": mine, "transpose": 2}).status_code == 200
    assert "Ebmaj7#11" in client.get(url + "/text?version=jazz").text
    assert client.get(url).json()["jazzEdits"] == mine  # what is saved stays in the key of the recording

    stored = client.get(url).json()
    for wrong in (mine[::-1], [{"beat": 10_000, "chord": None}], [{"beat": 0, "chord": {"root": 1, "quality": "?"}}]):
        assert client.put(url, json={**edits(stored), "jazzEdits": wrong}).status_code == 422
    assert client.put(url, json=edits(stored)).status_code == 200  # the other tests share this song


def test_what_was_written_by_hand_only_changes_its_own_beat():
    line = "Am . . . | C . . ."
    song = {**written(line), "jazzEdits": [{"beat": 2, "chord": None}, {"beat": 4, "chord": {"root": 9, "quality": "min", "bass": 0}}]}
    plan = reharmony.reharmonise(song)
    before = reharmony.played(plan)
    assert [c["beat"] for c in before] == [0, 2, 4]
    after = reharmony.jazz_song(song, plan)["chords"]
    assert [(c["beat"], c["quality"]) for c in after] == [(0, before[0]["quality"]), (4, "min")]


def test_offers_the_likeliest_chords_of_a_stretch(client, song):
    url = f"/api/songs/{song['id']}"
    first, second = song["detected"]["chords"][:2]
    found = client.get(f"{url}/options", params={"start": first["beat"], "end": second["beat"]}).json()
    assert len(found) == 12 and found[0] == {k: first[k] for k in ("root", "quality", "bass")}
    assert len({tuple(c.values()) for c in found}) == 12
    assert client.get(f"{url}/options", params={"start": 4.5, "end": 5}).status_code == 200
    assert client.get(f"{url}/options", params={"start": 9999, "end": 10000}).status_code == 422


def test_a_song_from_an_older_version_is_heard_again_and_its_chart_stays(client, song):
    folder = client.app.state.store.folder(song["id"])
    chart, params = (folder / "song.json").read_bytes(), {"start": 0, "end": 4}
    before = client.get(f"/api/songs/{song['id']}/options", params=params).json()
    (folder / "heard.npz").unlink()
    assert client.get(f"/api/songs/{song['id']}/options", params=params).json() == before
    assert (folder / "heard.npz").is_file() and (folder / "song.json").read_bytes() == chart


def test_a_low_note_among_the_options_changes_the_bass():
    scores, bass = np.full((2, 170), -9.0), np.full((2, 12), np.log(0.02))
    scores[:, chords.QUALITIES.index("maj")] = -0.1
    bass[:, 4] = np.log(0.8)
    assert chords.likeliest(scores, bass, 1) == [{"root": 0, "quality": "maj", "bass": 4}]


def sing(*notes):
    """A voice-like tone: (MIDI number or None, seconds) one after another, with vibrato and many harmonics."""
    pitch = np.concatenate([np.full(int(melody.RATE * seconds), np.nan if note is None else note, float) for note, seconds in notes])
    t = np.arange(len(pitch)) / melody.RATE
    phase = np.cumsum(2 * np.pi * 440 * 2 ** ((np.nan_to_num(pitch, nan=60) + 0.25 * np.sin(2 * np.pi * 5.5 * t) - 69) / 12) / melody.RATE)
    tone = sum(np.sin(h * phase) / h for h in range(1, 12))
    return (tone * np.where(np.isnan(pitch), 0, 0.2)).astype(np.float32)


def test_a_sung_line_becomes_notes():
    voice = sing((None, 0.3), (69, 0.6), (71, 0.5), (None, 0.4), (81, 0.7), (None, 0.3))
    pitch = melody.smooth(melody.follow(voice)[0])
    pitch[np.abs(voice[: len(pitch) * melody.STEP]).reshape(-1, melody.STEP).max(1) < 0.01] = np.nan
    found = melody.cut(pitch, np.zeros(len(pitch)))
    assert [n[2] for n in found] == [69, 71, 81]
    assert np.allclose([n[:2] for n in found], [(0.3, 0.9), (0.9, 1.4), (1.8, 2.5)], atol=0.06)


def harmonics(note, seconds, loudness):
    """A steady note with that much of each harmonic."""
    t = np.arange(int(melody.RATE * seconds)) / melody.RATE
    return sum(much * np.sin(2 * np.pi * n * 440 * 2 ** ((note - 69) / 12) * t) for n, much in enumerate(loudness, 1)).astype(np.float32)


def test_a_choir_does_not_hide_a_high_note():
    singer, choir = harmonics(77, 2, [0.02, 0.3, 0.15, 0.05]), harmonics(70, 2, [0.1, 0.05])  # F5 over Bb4: both fit a Bb3
    pitch, _ = melody.follow(melody.lead(singer + 0.8 * choir, singer - 0.8 * choir))
    assert abs(np.nanmedian(pitch[20:-20]) - 77) < 0.3


def test_a_note_that_fades_stays_in_its_octave():
    rate = melody.RATE
    held = harmonics(70, 1, [0.05, 0.3, 0.1, 0.15])
    tail = harmonics(70, 0.3, [0, 0.2, 0.02, 0.1]) * np.linspace(1, 0.2, int(0.3 * rate))
    rest = np.zeros(rate // 2, np.float32)
    window = np.hanning(melody.SPECTRUM)

    def heard(*parts):
        sound = np.pad(np.concatenate(parts), (0, melody.SPECTRUM))
        partials = np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(sound, melody.SPECTRUM)[::melody.STEP] * window))[:, :melody.HEARD]
        pitch, sure = np.full(len(partials), np.nan), np.zeros(len(partials))
        pitch[:100], pitch[100:125], sure[:125] = 70, 82, 1
        return melody.without_flips(pitch, sure, partials)[:125]

    assert set(heard(held, tail, rest)) == {70}
    leap = harmonics(82, 0.3, [0.3, 0.2, 0.1]) * np.linspace(1, 0.2, int(0.3 * rate))
    assert set(heard(held, 2 * leap, rest)) == {70, 82}  # louder: it was sung up there


def test_a_held_note_stays_in_one_piece():
    window = np.hanning(melody.SPECTRUM)

    def heard(sound):
        partials = np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(sound, melody.SPECTRUM)[::melody.STEP] * window))[:, :melody.HEARD]
        pitch = np.full(len(partials), 74.0)
        pitch[60:100] = 62  # what the network hears for a moment
        return melody.without_detours(pitch, partials)

    held = harmonics(74, 2, [0.01, 0.3, 0.1, 0.1])
    assert set(heard(held)) == {74}
    there, low = np.arange(len(held)) // melody.STEP, harmonics(62, 2, [0.3, 0.1, 0.2, 0.05, 0.1])
    assert set(heard(np.where((there > 60) & (there < 106), low, held))) == {62, 74}  # the voice did go down


def test_the_choir_left_after_the_singer_is_not_a_note():
    rate = melody.RATE
    singer, choir = harmonics(74, 1, [0.2, 0.2]), harmonics(65, 0.5, [0.04, 0.03])
    middle, sides = np.concatenate([singer, choir, np.zeros(rate)]), np.concatenate([0 * singer, choir, np.zeros(rate)])
    loud = np.concatenate([np.zeros(100), np.full(50, -14.0), np.full(100, -90.0)])
    notes = [[0.0, 0.5, 74, 0.0], [0.5, 1.0, 74, 0.0], [1.0, 1.5, 65, 0.0]]
    assert melody.without_leftovers(notes, loud, middle + sides, middle - sides) == notes[:2]
    assert melody.without_leftovers(notes, loud, middle, middle) == notes  # it comes from the middle: the singer ends softly


def test_a_held_note_a_little_out_of_tune_is_not_cut():
    song = {**written("C . . . | F . . ."), "beats": [b * 0.5 for b in range(8)], "duration": 4.0}
    heard = [[0.0, 1.0, 64, 0.0], [1.0, 1.3, 63, 0.4], [1.3, 2.0, 64, 0.0]]
    assert melody.tidy(heard, song) == [{"start": 0.0, "end": 2.0, "note": 64}]


def test_a_note_that_only_shares_harmonics_is_a_ghost():
    window = np.hanning(melody.SPECTRUM)
    heard = harmonics(77, 1, [0.02, 0.3, 0.15, 0.05]) + harmonics(70, 1, [0.05, 0.02])
    partials = np.abs(np.fft.rfft(heard[:melody.SPECTRUM] * window))[None, :melody.HEARD]
    doubt = {note: melody.ghosts(partials)[0, np.abs(melody.PITCHES - 440 * 2 ** ((note - 69) / 12)).argmin()] for note in (58, 77)}
    assert doubt[58] > 0.7 and doubt[77] < 0.1


def test_a_singer_on_one_side_is_still_heard():
    singer = harmonics(69, 1, [0.2, 0.1, 0.1])
    assert np.allclose(melody.lead(singer, 0 * singer)[2000:-2000], singer[2000:-2000] / 2, atol=0.01)


def test_only_a_lone_high_note_is_a_mistake():
    low = [[i * 0.5, i * 0.5 + 0.5, 58, 0.0] for i in range(6)]
    lone, leap = [3.0, 3.2, 77, 0.0], [[3.0, 3.2, 77, 0.0], [3.2, 3.5, 75, 0.0], [3.5, 3.8, 77, 0.0]]
    assert melody.without_wild([*low, lone]) == low
    assert melody.without_wild([*low, *leap]) == [*low, *leap]


def test_the_melody_follows_the_corrected_chords():
    heard = [[0.0, 0.5, 60, 0.0], [0.5, 0.6, 61, 0.0], [0.6, 1.0, 62, 0.0], [2.0, 2.5, 66, 0.3], [3.0, 3.5, 68, 0.1]]
    song = {**written("C . . . | F . . ."), "beats": [b * 0.5 for b in range(8)], "duration": 4.0}
    assert [n["note"] for n in melody.tidy(heard, song)] == [60, 62, 67, 68]  # an ornament joins its neighbour, a doubtful note moves
    assert melody.tidy(heard, song)[0]["end"] == 0.6
    song["chords"][1].update(root=2, quality="7")  # D7 has the F#
    assert [n["note"] for n in melody.tidy(heard, song)] == [60, 62, 66, 68]


def advised(plan):
    """The recommended option of each place."""
    return [c["options"][0] for c in plan["changes"] if "optional" not in c]


def answer(plan, question):
    return next(a for a in plan["answers"] if a["question"] == question)


def sung_over(line, *notes, **options):
    song = {**written(line), "duration": 0.5 * len(written(line)["beats"]), **options}
    song["beats"] = [b * 0.5 for b in range(len(song["beats"]))]
    return song, reharmony.reharmonise(song, [{"start": s, "end": e, "note": n} for s, e, n in notes])


def test_the_sixth_replaces_the_seventh_under_its_own_root():
    song, plan = sung_over("C . F . | G . C .", (0.1, 0.9, 72), (1.0, 1.1, 77), (3.0, 3.9, 67))
    names = [harmony.chord_name(c, song["keys"][0]) for c in reharmony.played(plan)]
    assert names == ["C6", "Fmaj7", "G7", "Cmaj7"]  # over F the root only passes
    assert "C5" in advised(plan)[0]["why"] and not any("clash" in c for c in advised(plan))
    assert "En 1 acorde" in answer(plan, "¿Choca con la voz?")["answer"]


def test_a_clash_with_the_voice_is_marked_and_written():
    song, plan = sung_over("C . . . | . . . . | G7 . C .", (2.0, 2.9, 71))
    assert [c.get("clash") for c in advised(plan)][1] == {"beats": [4], "text": "Puede chocar con la voz, que canta B4 sobre Csus4."}
    assert any("Puede chocar con la voz" in line for line in text.reasons(song, plan))
    kept, plan = sung_over("C . . . | . . . . | G7 . C .", (2.0, 2.9, 71), jazzKept=[4])
    assert answer(plan, "¿Choca con la voz?")["answer"] == "Ningún cambio choca con ella."
    _, plan = sung_over("C . . . | . . . . | G7 . C .", (2.0, 2.9, 73))  # it already clashed with the original
    assert not any("clash" in c for c in advised(plan))


def test_the_third_can_be_sung_over_a_suspended_chord():
    _, plan = sung_over("C . . . | . . . . | G7 . C .", (2.0, 2.9, 76))
    assert not any("clash" in c for c in advised(plan))


def test_a_clash_that_was_there_does_not_get_worse():
    _, plan = sung_over("C . . . | . . . . | G7 . C .", (3.0, 3.9, 73))  # Db rubs against C, and in Cmaj9 against D too
    assert [c["quality"] for c in advised(plan)[1]["chords"]] == ["sus4", "maj6"] and "clash" not in advised(plan)[1]
    _, plan = sung_over("C . F . | G . C .", (0.1, 0.9, 70))  # Bb fits C, but not the B of Cmaj7
    assert "Bb4 sobre Cmaj7" in advised(plan)[0]["clash"]["text"]


def test_every_quality_knows_what_can_be_sung_over_it():
    assert set(reharmony.SINGABLE) == set(harmony.QUALITIES)


def test_a_song_nobody_sings_has_no_melody_and_its_chart_stays(client, song):
    folder = client.app.state.store.folder(song["id"])
    chart = (folder / "song.json").read_bytes()
    (folder / "voice-3.json").unlink(missing_ok=True)
    assert client.get(f"/api/songs/{song['id']}/melody").json() == []
    assert (folder / "voice-3.json").is_file() and (folder / "song.json").read_bytes() == chart
    assert "No se oye a nadie" in client.get(f"/api/songs/{song['id']}/reharmony").json()["answers"][5]["answer"]


def test_notes_are_named_with_their_octave():
    key = {"tonic": 2, "mode": "minor"}
    assert harmony.sung_name(69, None, key) == "A4" and harmony.sung_name(60, None, key) == "C4"
    assert harmony.sung_name(73, {"root": 9, "quality": "7"}, key) == "C#5" and harmony.sung_name(73, None, key) == "Db5"


def read_midi(data):
    """The events of each track as (tick, bytes), and the seconds of a tick according to the tempo changes."""
    assert data[:14] == b"MThd\0\0\0\6\0\1\0\2" + midi.QUARTER.to_bytes(2, "big")
    tracks, at = [], 14
    while at < len(data):
        assert data[at:at + 4] == b"MTrk"
        end, at, tick, events = at + 8 + int.from_bytes(data[at + 4:at + 8], "big"), at + 8, 0, []

        def count():
            nonlocal at
            value = 0
            while True:
                at += 1
                value = value << 7 | data[at - 1] & 0x7F
                if data[at - 1] < 0x80:
                    return value

        while at < end:
            tick += count()
            start = at
            if data[at] == 0xFF:
                at += 2
                size = count()
                at += size
                events.append((tick, bytes((0xFF, data[start + 1])) + data[at - size:at]))
            else:
                at += 3
                events.append((tick, data[start:at]))
        tracks.append(events)
    tempos = [(tick, int.from_bytes(e[2:], "big")) for tick, e in tracks[0] if e[:2] == b"\xff\x51"]

    def seconds(tick):
        return sum((min(tick, end) - start) * tempo / 1e6 / midi.QUARTER
                   for (start, tempo), end in zip(tempos, [t for t, _ in tempos[1:]] + [10 ** 9]) if tick > start)

    return tracks, seconds


@pytest.mark.parametrize("first, bars, expected", [
    (0.0, [0, 4, 8], [(0, 4)]),
    (0.1, [0, 4, 8], [(0, 4)]),  # too short for a beat of its own
    (1.6, [2, 6, 10], [(0, 1), (1, 4)]),  # three beats of silence and two of pickup make a bar and a beat
    (0.5, [0, 4, 7], [(0, 1), (1, 4), (5, 3), (8, 5)]),
])
def test_midi_bars_fall_on_the_bars_of_the_chart(first, bars, expected):
    beats = [round(first + 0.5 * b + 0.02 * (b % 3), 3) for b in range(12)]
    song = {**written("C . . . | F . . . | G . . ."), "title": "Año 그", "beats": beats, "bars": bars, "duration": 7.0}
    song["keys"] = [{"beat": 0, "tonic": 3, "mode": "major"}, {"beat": 4, "tonic": 6, "mode": "minor"}]
    notes = [{"start": beats[bars[1]], "end": beats[bars[1]] + 0.3, "note": 69}, {"start": beats[bars[1]] + 0.3, "end": beats[bars[1]] + 0.41, "note": 69},
             {"start": beats[-1] + 0.2, "end": beats[-1] + 0.9, "note": 72}]
    (guide, voice), seconds = read_midi(midi.render(song, notes))
    lead = midi.lead_in(beats)
    assert [(tick / midi.QUARTER, e[2]) for tick, e in guide if e[1] == 0x58] == expected
    assert [e[2:] for _, e in guide if e[1] == 0x59] == [b"\xfd\0", b"\3\1"]
    assert guide[0][1][2:].decode() == "Año 그"
    ons, offs = ([tick for tick, e in voice if e[0] == kind] for kind in (0x90, 0x80))
    assert ons[0] == (lead + bars[1]) * midi.QUARTER
    assert np.allclose([[seconds(a), seconds(b)] for a, b in zip(ons, offs)], [[n["start"], n["end"]] for n in notes], atol=0.002)
    assert [e[0] for _, e in voice if e[0] != 0xFF] == [0x90, 0x80] * 3


def test_the_voice_can_wait_until_someone_asks(client, tmp_path):
    path = tmp_path / "b.wav"
    encode(song_samples([C, G] * 4), str(path))
    later = client.post("/api/songs", files={"file": ("b.wav", path.read_bytes())}, data={"voice": "false"}).json()
    url = f"/api/songs/{later['id']}"
    says = lambda: (client.get(url).json()["voiceLater"], next(s["voice"] for s in client.get("/api/songs").json() if s["id"] == later["id"]))
    assert says() == (True, "none")
    assert client.put(url, json=edits(later)).status_code == 200 and says() == (True, "none")
    client.get(url + "/melody")
    assert says() == (False, "silent")
    client.delete(url)


def test_asking_for_the_voice_does_not_make_anyone_wait(client, song, monkeypatch):
    found = client.app.state.store.folder(song["id"]) / "voice-3.json"
    before = found.read_bytes() if found.is_file() else None
    found.unlink(missing_ok=True)
    go, heard = Event(), Event()
    monkeypatch.setattr(melody, "listen", lambda media: go.wait(10) and [])
    monkeypatch.setattr(melody, "keep", lambda path, notes: (path.write_text("[]"), heard.set()))
    url = f"/api/songs/{song['id']}/melody"
    assert client.post(url).json() == {"asked": True} and client.post(url).status_code == 200  # nothing has been heard yet
    assert not found.is_file()
    go.set()
    assert heard.wait(10) and client.get(url).json() == []
    assert client.post("/api/songs/000000000000/melody").status_code == 404
    found.unlink()
    if before is not None:
        found.write_bytes(before)


def test_the_recording_can_sound_without_its_voice(client, song, monkeypatch):
    asked = []
    monkeypatch.setattr(melody, "voices", lambda stereo: asked.append(1) or stereo * 0.75)
    url = f"/api/songs/{song['id']}/sound?rate=44100&start=44100&frames=44100"
    whole, band = (np.frombuffer(client.get(url + more).content, "<i2").astype(float) for more in ("", "&voice=false"))
    assert len(band) == len(whole) == 88200
    assert np.abs(band - whole / 4).max() <= 2  # the same moment of the song, without what is sung
    client.get(url + "&voice=false&semitones=2")
    assert len(asked) == 1  # it is kept
    assert client.get(url).content == whole.astype("<i2").tobytes()


def test_a_song_nobody_sings_has_no_midi(client, song):
    answer = client.get(f"/api/songs/{song['id']}/midi")
    assert answer.status_code == 422 and "nadie cantar" in answer.json()["detail"]


def test_the_melody_is_exported(client, song):
    kept = client.app.state.store.folder(song["id"]) / "voice-3.json"
    kept.write_text("[[1.0, 1.5, 69, 0.0]]", "utf-8")
    answer = client.get(f"/api/songs/{song['id']}/midi")
    assert answer.headers["content-type"] == "audio/midi" and bytes((0x90, 69, midi.LOUDNESS)) in answer.content
    kept.write_text("[]", "utf-8")  # the other tests share this song


def test_the_page_can_tell_which_program_answers(client):
    package = json.loads((Path(__file__).parents[1] / "frontend" / "package.json").read_text("utf-8"))
    assert client.get("/api/version").json() == {"version": package["version"]}
    assert client.get("/").headers["cache-control"] == "no-cache"


@pytest.fixture(scope="module")
def short(tmp_path_factory):
    """A tagged MP3 with cover art, whose picture is wider than tall."""
    folder = tmp_path_factory.mktemp("library")
    subprocess.run([FFMPEG, "-v", "error", "-f", "lavfi", "-i", "color=c=red:s=1200x800", "-frames:v", "1", str(folder / "art.png")], check=True)
    encode(song_samples([C, G] * 2), str(folder / "plain.mp3"))
    subprocess.run([FFMPEG, "-v", "error", "-i", str(folder / "plain.mp3"), "-i", str(folder / "art.png"), "-map", "0:a", "-map", "1:v", "-c:a", "copy",
                    "-metadata", "artist=손승연; Edy = \\ #1", "-disposition:v", "attached_pic", str(folder / "tagged.mp3")], check=True)
    encode(song_samples([C, G] * 2), "-metadata", "artist=Ópera", str(folder / "a.ogg"))
    encode(song_samples([C, G] * 2), "-shortest", "-pix_fmt", "yuv420p", str(folder / "v.mp4"), inputs=("-f", "lavfi", "-i", "color=c=blue:s=64x64:r=5"))
    return folder


def upload(client, path, name=None):
    response = client.post("/api/songs", files={"file": (name or path.name, path.read_bytes())})
    assert response.status_code == 200, response.text
    return response.json()


def until(true):
    for _ in range(500):
        if true():
            return
        time.sleep(0.02)
    raise AssertionError("it never happened")


def again(client, url):
    """Finds the chords of a song again and waits for it."""
    asked = client.post(url + "/redetect")
    assert asked.status_code == 200, asked.text
    until(lambda: not [t for t in client.get("/api/work").json() if t["kind"] == "chords"])


def listed(client, song_id):
    return next(s for s in client.get("/api/songs").json() if s["id"] == song_id)


def colour_of(jpeg):
    """Width, height and the average red, green and blue of a picture."""
    assert jpeg.startswith(b"\xff\xd8")
    info = subprocess.run([FFMPEG, "-i", "-"], input=jpeg, capture_output=True).stderr.decode()
    width, height = map(int, re.search(r", (\d+)x(\d+)", info).groups())
    raw = subprocess.run([FFMPEG, "-v", "error", "-i", "-", "-vf", "scale=1:1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], input=jpeg, capture_output=True).stdout
    return width, height, *raw[:3]


def test_covers_come_from_the_file_or_the_video(client, short):
    tagged, video, plain = (upload(client, short / name) for name in ("tagged.mp3", "v.mp4", "plain.mp3"))
    width, height, red, green, blue = colour_of(client.get(f"/api/songs/{tagged['id']}/cover").content)
    assert (width, height) == (600, 400) and red > 200 and max(green, blue) < 60
    assert tagged["artist"] == "손승연; Edy = \\ #1" and tagged["video"] is False
    width, height, red, green, blue = colour_of(client.get(f"/api/songs/{video['id']}/cover").content)
    assert (width, height) == (64, 64) and blue > 200 and red < 60
    assert plain["cover"] == 0 and plain["artist"] == "" and client.get(f"/api/songs/{plain['id']}/cover").status_code == 404
    assert upload(client, short / "a.ogg")["artist"] == "Ópera"


def test_songs_saved_before_there_were_covers_get_theirs_once(tmp_path, short):
    client = TestClient(create_app(tmp_path), base_url="http://localhost")
    old = upload(client, short / "tagged.mp3")
    saved = tmp_path / old["id"] / "song.json"
    before = {k: v for k, v in json.loads(saved.read_text("utf-8")).items() if k not in ("cover", "artist", "detected", "jazzLevel", "hands", "saved")}
    saved.write_text(json.dumps(before), "utf-8")
    (tmp_path / old["id"] / "cover.jpg").unlink()
    shutil.rmtree(tmp_path / "written")
    client = TestClient(create_app(tmp_path), base_url="http://localhost")
    first = listed(client, old["id"])
    assert first["cover"] is None and first["artist"] == "" and first["corrected"] is None and first["title"] == "tagged"
    assert client.get(f"/api/songs/{old['id']}").status_code == 200
    after = client.post("/api/songs/covers").json()[0]
    assert after["cover"] > 0 and after["artist"].startswith("손승연") and client.get(f"/api/songs/{old['id']}/cover").status_code == 200
    now = json.loads(saved.read_text("utf-8"))
    assert {k: now[k] for k in before} == before  # nothing the song had was touched, and other devices need not read it again
    client.delete(f"/api/songs/{old['id']}/cover")
    assert client.post("/api/songs/covers").json()[0]["cover"] == 0  # a cover taken away does not come back


def test_the_details_and_the_cover_can_be_changed(client, short):
    song = upload(client, short / "plain.mp3")
    url = f"/api/songs/{song['id']}"
    assert client.put(url + "/details", json={"title": " 一千年以後 ", "artist": "林俊傑"}).status_code == 200
    now = listed(client, song["id"])
    assert (now["title"], now["artist"], now["cover"]) == ("一千年以後", "林俊傑", 0)
    assert client.put(url, json=edits(song)).status_code == 409  # a device that still has the old title
    assert client.put(url, json=edits(client.get(url).json())).status_code == 200
    assert listed(client, song["id"])["artist"] == "林俊傑"
    assert "Título: 一千年以後\nArtista: 林俊傑\n" in client.get(url + "/text").text and client.get(url + "/pdf").content.startswith(b"%PDF")
    assert text.artist({"title": "Imagine - John Lennon", "artist": "john lennon"}) == "" == text.artist({"title": "Imagine"})
    assert client.put(url + "/details", json={"title": "  ", "artist": ""}).status_code == 422
    chosen = client.put(url + "/cover", files={"file": ("foto.png", (short / "art.png").read_bytes())}).json()["cover"]
    assert chosen > 0 and colour_of(client.get(url + "/cover").content)[:2] == (600, 400)
    assert client.put(url + "/cover", files={"file": ("foto.png", b"nope")}).status_code == 422
    assert listed(client, song["id"])["cover"] == chosen


def test_hearing_a_song_again_can_be_undone(client, short, tmp_path):
    song = upload(client, short / "plain.mp3")
    url, folder = f"/api/songs/{song['id']}", client.app.state.store.folder(song["id"])
    mine = {**edits(song), "chords": [{"beat": 0, "root": 1, "quality": "maj7", "bass": 5, "doubtful": False}], "jazzKept": [0], "jazzLevel": 3}
    assert client.put(url, json=mine).status_code == 200
    corrected = client.get(url).json()
    (folder / "heard.npz").write_bytes(b"mine")
    assert listed(client, song["id"])["corrected"] == 1 and listed(client, song["id"])["earlier"] == 0

    again(client, url)
    fresh = client.get(url).json()
    assert fresh["chords"] == song["chords"] and fresh["jazzKept"] == [] and fresh["jazzLevel"] == 3 and fresh["revision"] == 2
    assert (folder / "heard.npz").read_bytes() != b"mine"
    assert client.put(url, json=mine).status_code == 409  # another device must see the new chords first
    client.put(url + "/details", json={"title": "Otro nombre", "artist": "Edy"})

    again(client, url)  # twice in a row does not lose the corrections either
    kept = client.get(url + "/earlier").json()
    assert [version["corrected"] for version in kept] == [0, 1] and kept[0]["moment"] > kept[1]["moment"]
    assert client.post(f"{url}/earlier/{kept[1]['moment']}").status_code == 200
    back = client.get(url).json()
    changed = ("title", "artist", "revision", "hands", "saved")
    assert {k: v for k, v in back.items() if k not in changed} == {k: v for k, v in corrected.items() if k not in changed}
    assert (back["title"], back["artist"]) == ("Otro nombre", "Edy") and back["revision"] > fresh["revision"]
    assert (folder / "heard.npz").read_bytes() == b"mine"
    assert [version["corrected"] for version in client.get(url + "/earlier").json()] == [0, 0]  # the one it replaced can come back too
    assert client.post(f"{url}/earlier/{kept[1]['moment']}").status_code == 404

    client.delete(url)
    assert not folder.exists() and client.post(url + "/redetect").status_code == 404


def test_a_song_that_cannot_be_heard_again_keeps_its_chords(client, short):
    song = upload(client, short / "plain.mp3")
    url, folder = f"/api/songs/{song['id']}", client.app.state.store.folder(song["id"])
    (folder / song["media"]).write_bytes(b"broken")
    before = client.get(url).json()
    assert listed(client, song["id"])["problem"] is None
    again(client, url)
    assert client.get(url).json() == before and client.get(url + "/earlier").json() == [] and listed(client, song["id"])["listening"] is False
    assert "siguen como estaban" in listed(client, song["id"])["problem"]


def test_songs_find_their_chords_one_at_a_time_and_any_can_be_cancelled():
    desk, done, free = work.Work(), [], Event()

    def hear(name):
        try:
            with desk.listed("chords", song=name) as task:
                desk.turn(task)
                assert [t["song"] for t in desk.now() if t["status"] == "working"] == [name]
                while not free.wait(0.01):
                    work.breathe()
                desk.settle(task)
                assert not desk.drop(task["id"])
                done.append(name)
        except work.Dropped:
            done.append(f"no {name}")

    threads = []
    for name in "abcd":
        threads.append(Thread(target=hear, args=(name,)))
        threads[-1].start()
        until(lambda: len(desk.lines.get("chords", [])) == len(threads))  # the first one may not have started yet
    first, second, *_ = desk.now()
    assert [t["status"] for t in desk.now()] == ["working", "waiting", "waiting", "waiting"] and desk.rehearing() == set("abcd")
    assert desk.drop(second["id"]) and not desk.drop(second["id"])
    until(lambda: done == ["no b"])
    desk.hurry("d", "chords")
    assert desk.drop(first["id"])
    until(lambda: done == ["no b", "no a"])
    free.set()
    for thread in threads:
        thread.join(10)
    assert done == ["no b", "no a", "d", "c"] and desk.now() == [] == desk.lines["chords"]


def test_the_home_screen_knows_what_is_going_on(client, short, monkeypatch):
    started, free = Event(), Event()
    whole = library.analyse

    def slowly(*given):
        started.set()
        free.wait(20)
        return whole(*given)

    song = upload(client, short / "plain.mp3")
    url = f"/api/songs/{song['id']}"
    monkeypatch.setattr(library, "analyse", slowly)
    answers = []
    more = Thread(target=lambda: answers.append(client.post("/api/songs", files={"file": ("Otra.mp3", (short / "plain.mp3").read_bytes())}).json()))
    assert client.post(url + "/redetect").json() == {"asked": True} and listed(client, song["id"])["listening"]  # without waiting for it
    assert started.wait(10)
    more.start()
    until(lambda: [t["status"] for t in client.get("/api/work").json()] == ["working", "waiting"])
    hearing, adding = client.get("/api/work").json()
    assert (hearing["kind"], hearing["song"]) == ("chords", song["id"]) and listed(client, song["id"])["listening"]
    assert (adding["song"], adding["name"], adding["asked"]) == (None, "Otra", "Otra.mp3")
    assert client.post(url + "/redetect").status_code == 409
    songs = len(list(client.app.state.store.root.iterdir()))
    assert client.delete(f"/api/work/{adding['id']}").json() == {"dropped": True}
    more.join(10)
    assert "Se canceló" in answers[0]["detail"] and len(list(client.app.state.store.root.iterdir())) == songs - 1
    free.set()
    until(lambda: client.get("/api/work").json() == [])
    assert not listed(client, song["id"])["listening"] and listed(client, song["id"])["earlier"] == 1


def test_what_is_going_on_can_be_cancelled_and_leaves_no_trace(client, short, monkeypatch):
    song = upload(client, short / "plain.mp3")
    url, root = f"/api/songs/{song['id']}", client.app.state.store.root
    going = lambda: client.get("/api/work").json()

    def held(module, name):
        """Stops there until it is cancelled, as a long song would."""
        whole = getattr(module, name)

        def slow(*given):
            for _ in range(500):
                work.breathe()
                time.sleep(0.02)
            return whole(*given)
        monkeypatch.setattr(module, name, slow)

    def cancel(path, **sent):
        answers = []
        asking = [Thread(target=lambda: answers.append(getattr(client, "get" if "melody" in path or "reharmony" in path else "post")(path, **sent))) for _ in range(2 if "melody" in path else 1)]
        for one in asking:
            one.start()
        until(lambda: [t["status"] for t in going()] == ["working"])
        assert client.delete(f"/api/work/{going()[0]['id']}").json() == {"dropped": True}
        for one in asking:
            one.join(5)
        until(lambda: going() == [])
        return answers

    before, files = client.get(url).json(), sorted(p.name for p in (root / song["id"]).iterdir())
    held(analysis, "tuning_of")
    assert cancel(url + "/redetect")[0].json() == {"asked": True}
    songs = len(list(root.iterdir()))
    assert cancel("/api/songs", files={"file": ("Otra.mp3", (short / "plain.mp3").read_bytes())})[0].status_code == 409
    assert len(list(root.iterdir())) == songs
    assert client.get(url).json() == before and client.get(url + "/earlier").json() == []

    held(melody, "follow")
    answers = cancel(url + "/melody")  # all who waited for the voice know at once, and nobody starts it again
    assert [a.status_code for a in answers] == [409, 409] and client.get(url).json()["voiceLater"]
    assert sorted(p.name for p in (root / song["id"]).iterdir()) == files
    monkeypatch.undo()
    assert client.get(url + "/melody").status_code == 200 and not client.get(url).json()["voiceLater"]


def test_the_voice_of_the_song_on_screen_goes_before_the_rest(client, short, monkeypatch):
    songs = [upload(client, short / "plain.mp3")["id"] for _ in range(4)]
    go, heard = Event(), []
    monkeypatch.setattr(melody, "listen", lambda media: go.wait(10) and heard.append(media.parent.name) or [])
    waiting = lambda: [t["song"] for t in client.get("/api/work").json() if t["status"] == "waiting"]
    for n, song_id in enumerate(songs):
        client.post(f"/api/songs/{song_id}/melody")
        until(lambda: len(waiting()) == n)
    opening = Thread(target=lambda: client.get(f"/api/songs/{songs[3]}/melody"))
    opening.start()
    until(lambda: client.app.state.work.lines["voice"][1]["song"] == songs[3])
    go.set()
    opening.join(10)
    until(lambda: not client.get("/api/work").json())
    assert heard == [songs[0], songs[3], songs[1], songs[2]]


def test_the_voice_can_be_listened_to_again(client, short, monkeypatch):
    song = upload(client, short / "plain.mp3")
    url, kept = f"/api/songs/{song['id']}", client.app.state.store.folder(song["id"]) / "voice-3.json"
    going, now = (lambda: client.get("/api/work").json()), (lambda: listed(client, song["id"]))
    kept.write_text("[[0, 1, 58, 0]]")
    monkeypatch.setattr(melody, "listen", lambda media: [[0, 1, 60, 0]])
    client.post(url + "/melody")
    until(lambda: not going())
    assert json.loads(kept.read_text())[0][2] == 58  # it was there already
    client.post(url + "/melody?again=true")
    until(lambda: not going())
    assert json.loads(kept.read_text())[0][2] == 60

    started, free = Event(), Event()
    monkeypatch.setattr(melody, "listen", lambda media: started.set() or free.wait(10) and work.breathe() or [[0, 1, 62, 0]])
    client.post(url + "/melody?again=true")
    assert started.wait(10) and client.get(url + "/melody").json()[0]["note"] == 60  # nobody waits for the new ones
    client.delete(f"/api/work/{going()[0]['id']}")
    free.set()
    until(lambda: not client.app.state.work.tasks)
    assert json.loads(kept.read_text())[0][2] == 60 and now()["voice"] == "ready" and not client.get(url).json()["voiceLater"]
    assert now()["voiceProblem"] is None

    monkeypatch.setattr(melody, "listen", lambda media: 1 / 0)
    client.post(url + "/melody?again=true", headers={"Accept-Language": "en"})
    until(lambda: now()["voiceProblem"])
    assert now()["voiceProblem"].startswith("The voice of this song") and json.loads(kept.read_text())[0][2] == 60


def test_lyrics_that_are_replaced_can_come_back_alone(tmp_path):
    first, _, _ = two_computers(tmp_path)
    song_id, page = "a" * 12, TestClient(create_app(first.root, home=first.home), base_url="http://localhost")
    shelf, url = page.app.state.store, f"/api/songs/{'a' * 12}"
    mine, other = ({"source": source, "language": "es", "lines": [[[0, 1, word]]]} for source, word in (("written", "mía"), ("heard", "suya")))
    desk = lyrics.Desk(shelf, lambda song: [])
    word = lambda: shelf.lyrics(song_id)["lines"][0][0][2]

    def hear(found):
        desk.begin(song_id, lambda _: found)
        until(lambda: not desk.jobs)

    hear(mine)
    assert shelf.earlier(song_id) == []
    hear(other)
    hear(other)  # the same again is not worth keeping
    kept = page.get(url + "/earlier").json()
    assert word() == "suya" and [version["words"] for version in kept] == [True]
    assert (page.get("/api/songs").json()[0]["earlier"], page.get("/api/songs").json()[0]["reworded"]) == (1, 1)
    correct(shelf, 9)  # chords corrected later stay when the lyrics come back
    assert page.post(f"{url}/earlier/{kept[0]['moment']}").status_code == 200
    assert word() == "mía" and shelf.load(song_id)["chords"][0]["root"] == 9
    kept = shelf.earlier(song_id)
    assert len(kept) == 1 and shelf.reworded(song_id) == kept
    shelf.bring_back(song_id, kept[0])
    assert word() == "suya" and len(shelf.earlier(song_id)) == 1


def test_each_song_tells_what_there_is_of_it(client, short):
    song = upload(client, short / "plain.mp3")
    folder = client.app.state.store.folder(song["id"])
    now = lambda: tuple(listed(client, song["id"])[k] for k in ("voice", "lyrics"))
    assert now() == ("none", "none")
    (folder / "voice-3.json").write_text("[]")
    (folder / store.LYRICS).write_text('{"source": "heard", "lines": []}')
    assert now() == ("silent", "silent")
    (folder / "voice-3.json").write_text("[[0, 1, 58, 0]]")
    (folder / store.LYRICS).write_text('{"source": "written", "lines": []}')  # a person took them out
    assert now() == ("ready", "none")
    (folder / store.LYRICS).write_text('{"source": "written", "lines": [[[0, 1, "la"]]]}')
    assert now() == ("ready", "written")


def test_the_shape_of_a_song_is_told_from_its_first_key():
    chords = [{"beat": 0, "root": None}, {"beat": 2, "root": 7}, {"beat": 4.5, "root": 0}]
    song = {"keys": [{"beat": 0, "tonic": 7, "mode": "major"}], "beats": list(range(8)), "chords": chords}
    assert store.shape(song, 8) == [None, None, 0, 0, 0, 5, 5, 5]
    assert store.shape({**song, "chords": []}, 2) == [None, None]


def names(song):
    return [harmony.chord_name(c, harmony.key_at(song["keys"], c["beat"])) for c in song["chords"]]


@pytest.mark.parametrize("by, expected", [
    (1, ["G/B", "D7", "Eb7#9", "Ab", "Bb7/Ab"]), (-2, ["E/G#", "B7", "C7#9", "F", "G7/F"]), (4, ["Bb/D", "F7", "Gb7#9", "B", "C#7/B"])])
def test_a_song_in_another_key_is_written_as_in_sheet_music(by, expected):
    song = written("Gb/Bb Db7 D7#9 . | G . A7/G .", tonic=6)
    song["keys"].append({"beat": 4, "tonic": 7, "mode": "major"})  # it goes up at the end, as One Last Cry does
    there = transpose.moved({**song, "transpose": by})
    assert names(there) == expected
    assert transpose.moved({**there, "transpose": -by})["chords"] == song["chords"] == transpose.moved(song)["chords"]


@pytest.mark.parametrize("by", [-5, 1, 6])
@pytest.mark.parametrize("level", [1, 2, 3])
def test_the_jazz_version_is_the_same_one_in_every_key(by, level):
    song = {**written("C . . . | . . . . | Am . F . | Fm . . . | C . . . | Em . . . | G . . . | C . . ."), "jazzLevel": level, "transpose": by, "duration": 32.0}
    sung = [{"start": b + 0.1, "end": b + 0.9, "note": note} for b, note in enumerate([60, 64, 67, 72, 72, 71, 69, 67] * 4)]
    here = reharmony.reharmonise(song, sung)
    there = reharmony.reharmonise(transpose.moved(song), transpose.melody(sung, by))

    def chords(plan):
        return [(c["beat"], o["id"], "clash" in o, [(n["beat"], n["root"], n["quality"], n["bass"]) for n in o["chords"]]) for c in plan["changes"] for o in c["options"]]

    up = lambda note: None if note is None else (note + by) % 12
    assert chords(there) == [(beat, name, clash, [(b, up(root), quality, up(bass)) for b, root, quality, bass in found]) for beat, name, clash, found in chords(here)]


def test_a_moved_song_keeps_its_original(client, song):
    url = f"/api/songs/{song['id']}"
    kept = client.app.state.store.folder(song["id"]) / "voice-3.json"
    kept.write_text("[[1.0, 1.5, 69, 0.0]]", "utf-8")
    before = client.get(url).json()
    assert before["transpose"] == 0
    assert client.put(url, json={**edits(before), "transpose": 7}).status_code == 422
    assert client.put(url, json={**edits(before), "transpose": 3}).status_code == 200
    now = client.get(url).json()
    assert now["transpose"] == 3 and all(now[k] == before[k] for k in ("keys", "chords", "detected"))
    assert client.get(url + "/melody").json()[0]["note"] == 69
    assert bytes((0x90, 72, midi.LOUDNESS)) in client.get(url + "/midi").content
    plan = client.get(url + "/reharmony").json()
    assert plan["transpose"] == 3 and plan["base"][1]["root"] == (now["chords"][1]["root"] + 3) % 12
    assert client.get("/api/songs").json()[-1]["key"]["tonic"] == 3
    sheet = client.get(url + "/text").text
    assert "Tonalidad: Eb mayor\nTranspuesta: +3 semitonos respecto a la grabación" in sheet
    assert "Transpuesta" in client.get(url + "/text?version=jazz").text and client.get(url + "/pdf?version=jazz").content.startswith(b"%PDF")
    client.put(url, json=edits(now))
    assert "Transpuesta" not in client.get(url + "/text").text
    kept.write_text("[]", "utf-8")  # the other tests share this song


@pytest.mark.parametrize("bundled", [True, False])
@pytest.mark.parametrize("by", [-5, 1, 6])
def test_a_moved_recording_keeps_its_times(by, bundled, tmp_path, monkeypatch):
    """`bundled` is the filter that the ffmpeg for some Macs lacks."""
    if bundled and not audio.can_shift():
        pytest.skip("this ffmpeg has no rubberband")
    monkeypatch.setattr(audio, "can_shift", lambda: bundled)
    t = np.arange(RATE * 20) / RATE
    since = t % 0.5  # a note of A4 every half second
    encode((0.5 * np.sin(2 * np.pi * 440 * since) * np.exp(-since * 12) * (since < 0.4)).astype(np.float32), str(tmp_path / "a.wav"))
    sound = audio.Sound()
    plain, there = (np.frombuffer(sound.part(tmp_path / "a.wav", 48000, 0, 48000 * 30, n), "<i2")[::2] / 32768 for n in (0, by))
    assert abs(len(plain) - len(there)) < 48000 * 0.04
    # Someone waiting in the middle gets that part first. The whole song has a seam there, but no jump.
    seamed = audio.Sound()
    seamed.part(tmp_path / "a.wav", 48000, 48000 * 14, 48000, by)
    parts = [np.frombuffer(seamed.part(tmp_path / "a.wav", 48000, first, 9999, by), "<i2").reshape(-1, 2) for first in range(0, len(there), 9999)]
    seamed = np.concatenate(parts)[:, 0] / 32768
    assert abs(len(seamed) - len(there)) < (100 if bundled else 1000)
    loudest = np.fft.rfftfreq(48000 * 10, 1 / 48000)[np.abs(np.fft.rfft(there[48000:48000 * 11])).argmax()]
    assert abs(12 * np.log2(loudest / 440) - by) < 0.15

    def starts(samples):
        level = np.abs(samples[: len(samples) // 48 * 48]).reshape(-1, 48).max(1)  # by milliseconds
        return np.array([np.argmax(level[ms - 100: ms + 200] > 0.4 * level[ms - 100: ms + 200].max()) - 100 for ms in range(1000, 19000, 500)])

    for samples in (there, seamed):
        late = starts(samples) - starts(plain)
        assert np.abs(late).max() < (8 if bundled else 40)
        assert np.ptp(late) < (6 if bundled else 40)  # it does not drift
        assert np.abs(np.diff(samples)).max() < 1.6 * np.abs(np.diff(there)).max()


@pytest.fixture(scope="module")
def site(short):
    """A website with songs, and with what else a link can lead to. It runs here, where a link cannot reach, so tests that use it lift that rule."""
    song, video = (short / "tagged.mp3").read_bytes(), (short / "v.mp4").read_bytes()
    playlist = b"#EXTM3U\n#EXT-X-TARGETDURATION:9\n#EXTINF:9,\nfile://" + str(short / "plain.mp3").encode() + b"\n#EXT-X-ENDLIST\n"
    pages = {
        "/m%C3%BAsica/Canci%C3%B3n%20%C3%B1.mp3": (200, {"Content-Type": "audio/mpeg"}, song),
        "/get?id=7&n=%C3%B1": (200, {"Content-Type": "application/octet-stream", "Content-Disposition": "attachment; filename*=UTF-8''%EC%86%90%EC%8A%B9%EC%97%B0.mp3"}, song),
        "/raw": (200, {"Content-Disposition": 'attachment; filename="../../Ópera.mp4"'.encode().decode("latin-1")}, video),
        "/wrong-ending.wav": (200, {"Content-Type": "audio/wav"}, song),
        "/moved": (302, {"Location": "/get?id=7&n=ñ".encode().decode("latin-1")}, b""),
        "/loop": (302, {"Location": "/loop"}, b""),
        "/to-youtube": (302, {"Location": "https://www.youtube.com/watch?v=1"}, b""),
        "/to-file": (302, {"Location": f"file://{short / 'plain.mp3'}"}, b""),
        "/page": (200, {"Content-Type": "text/html; charset=utf-8"}, b"<html>"),
        "/private.mp3": (403, {}, b""),
        "/radio": (200, {"Content-Type": "audio/mpeg", "icy-name": "Radio"}, song),
        "/cut.mp3": (200, {"Content-Length": str(len(song) + 10)}, song),
        "/list.m3u8": (200, {"Content-Type": "application/vnd.apple.mpegurl"}, playlist),
        "/list.mp3": (200, {"Content-Type": "audio/mpeg"}, b"ffconcat version 1.0\nfile plain.mp3\n"),
        "/words.mp3": (200, {"Content-Type": "audio/mpeg"}, b"not a song" * 500),
    }

    class Site(BaseHTTPRequestHandler):
        def do_GET(self):
            status, headers, body = pages.get(self.path, (404, {}, b""))
            self.send_response(status)
            for name, value in {"Content-Length": str(len(body)), **headers}.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Site)
    Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://songs.example:{server.server_port}"
    server.shutdown()


@pytest.fixture
def reachable(site, monkeypatch):
    monkeypatch.setattr(links, "public_address", lambda host, port: "127.0.0.1")
    return site


@pytest.mark.parametrize("path, title, media, artist", [
    ("/música/Canción ñ.mp3", "Canción ñ", "source.mp3", "손승연"),
    ("/m%C3%BAsica/Canci%C3%B3n%20%C3%B1.mp3#t=10", "Canción ñ", "source.mp3", "손승연"),
    ("/moved", "손승연", "source.mp3", "손승연"),
    ("/raw", "Ópera", "source.mp4", ""),
    ("/wrong-ending.wav", "wrong-ending", "source.mp3", "손승연"),
])
def test_a_link_to_a_file_becomes_a_song(client, reachable, path, title, media, artist):
    response = client.post("/api/songs/link", json={"url": f"  {reachable}{path} "})
    assert response.status_code == 200, response.text
    song = response.json()
    assert (song["title"], song["media"], song["video"]) == (title, media, media.endswith("mp4")) and song["artist"].startswith(artist)
    assert client.get(f"/api/songs/{song['id']}/media").status_code == 200
    client.delete(f"/api/songs/{song['id']}")


@pytest.mark.parametrize("path, reason", [
    ("/loop", "de una dirección a otra"), ("/to-youtube", "reglas de YouTube"), ("/to-file", "http://"), ("/page", "abre una página"), ("/private.mp3", "iniciar sesión"),
    ("/radio", "radio en vivo"), ("/cut.mp3", "se cortó"), ("/gone.mp3", "ya no hay nada"),
    ("/list.m3u8", "no se puede abrir"), ("/list.mp3", "no se puede abrir"), ("/words.mp3", "no se puede abrir"),
])
def test_a_link_that_is_no_song_says_why_and_leaves_nothing_behind(client, reachable, path, reason):
    before = sorted(client.app.state.store.root.iterdir())
    response = client.post("/api/songs/link", json={"url": f"{reachable}{path}"})
    assert response.status_code == 422 and reason in response.json()["detail"]
    assert sorted(client.app.state.store.root.iterdir()) == before


def test_a_link_has_a_limit_of_size(client, reachable, monkeypatch):
    monkeypatch.setattr(links, "LARGEST", 1000)
    assert "pesa más" in client.post("/api/songs/link", json={"url": f"{reachable}/moved"}).json()["detail"]


@pytest.mark.parametrize("host", ["127.0.0.1", "localhost", "2130706433", "0x7f.1", "127.0.0.1.", "someone@127.0.0.1", "0.0.0.0", "10.0.0.1", "192.168.1.1", "172.16.0.9",
                                  "169.254.169.254", "100.64.0.1", "224.0.0.1", "[::1]", "[::ffff:127.0.0.1]", "[fe80::1]"])
def test_a_link_cannot_reach_this_computer_or_its_network(client, site, host):
    response = client.post("/api/songs/link", json={"url": f"http://{host}:{site.rsplit(':', 1)[1]}/get?id=7&n=%C3%B1"})
    assert response.status_code == 422 and ("propia red" in response.json()["detail"] or "No se pudo abrir" in response.json()["detail"])


def test_a_name_that_leads_home_is_refused_and_so_is_a_mix(monkeypatch):
    for found in (["192.168.1.1"], ["93.184.215.14", "127.0.0.1"]):
        monkeypatch.setattr(links.socket, "getaddrinfo", lambda *_: [(2, 1, 6, "", (ip, 80)) for ip in found])
        with pytest.raises(links.BadLink, match="propia red"):
            links.public_address("innocent.example", 80)


@pytest.mark.parametrize("link, reason", [
    ("https://youtu.be/abc", "YouTube"), ("music.youtube.com/watch?v=1", "YouTube"), ("https://rr1.googlevideo.com/videoplayback", "YouTube"), ("https://www.bilibili.com./video/BV1", "Bilibili"),
    ("https://open.spotify.com/playlist/1", "Spotify"), ("file:///C:/Users/a.mp3", "http://"), ("ftp://example.com/a.mp3", "http://"), ("http://", "bien escrito"), ("https://a.com:x/", "bien escrito"),
    ("C:\\Music\\a.mp3", "bien escrito"), ("https://" + "a" * 80 + ".com/", "bien escrito"),
])
def test_some_links_are_refused_before_opening_them(link, reason):
    with pytest.raises(links.BadLink, match=reason):
        links.cleaned(link)


def test_links_are_written_as_the_network_needs_them():
    assert links.cleaned("notyoutube.com/a b/ñ.mp3?x=1&y=á%20#z") == "https://notyoutube.com/a%20b/%C3%B1.mp3?x=1&y=%C3%A1%20"
    assert links.cleaned("HTTP://Música.Example:8080") == f"http://{'música'.encode('idna').decode()}.example:8080/"


@pytest.mark.parametrize("sent, name", [("../../Ópera.mp4".encode().decode("latin-1"), "Ópera.mp4"), ("..\\\\..\\\\a.mp3", "a.mp3"), ("/etc/passwd", "passwd"), ("..", ".."), (None, "")])
def test_the_name_a_site_gives_never_carries_a_folder(sent, name):
    headers = type("Headers", (), {"get_filename": lambda self: sent})()  # as it arrives, whatever this Python does with it before
    assert links.name_in(headers) == name


def test_a_song_remembers_the_file_it_came_from(client, short):
    song = upload(client, short / "plain.mp3", "Mi canción.mp3")
    client.put(f"/api/songs/{song['id']}/details", json={"title": "Otra"})
    found = listed(client, song["id"])
    assert (found["title"], found["file"], found["size"]) == ("Otra", "Mi canción", (short / "plain.mp3").stat().st_size)
    client.delete(f"/api/songs/{song['id']}")


@pytest.mark.parametrize("written, cut", [
    ("Tú, musa de mi vida.", ["Tú, ", "musa ", "de ", "mi ", "vida."]),
    ("¿Quién sabe? «Yo» - no", ["¿Quién ", "sabe? ", "«Yo» - ", "no"]),
    ("그 후로 오랫동안", ["그 ", "후로 ", "오랫동안"]),
    ("离别没说再见，你", ["离", "别", "没", "说", "再", "见，", "你"]),
    ("さよならの夏 love", ["さ", "よ", "な", "ら", "の", "夏 ", "love"]),
    ("キャッチ", ["キャッ", "チ"]),
    ("ฉันรักเธอ", ["ฉั", "น", "รั", "ก", "เธ", "อ"]),
    ("...", []),
])
def test_lyrics_are_cut_into_what_lights_up_at_once(written, cut):
    assert lyrics.units(written) == cut
    assert "".join(cut) == written or not cut


def test_the_lines_of_a_person_stay_and_the_marks_for_parts_go():
    assert lyrics.given_lines("[Coro]\r\nHola tú\n\n  (oh) sí [x2]\n") == [["Hola ", "tú"], ["(oh) ", "sí"]]


def test_a_vowel_the_writer_repeats_without_end_is_cut_short():
    assert lyrics.without_echo(lyrics.units("Sí, " + "oh, " * 40 + "ven")) == ["Sí, ", *["oh, "] * 4, "ven"]
    assert len(lyrics.without_echo(lyrics.units("la la la la la"))) == 5
    assert writer.going_round([5, 1] + [7, 8, 9] * 12) and not writer.going_round(list(range(60)))


def heard_as(sounds, frames=5):
    """What the model would say of someone who sings those letters one after another. A dot is silence."""
    letters = {".": placer.BLANK, **{c: i + 1 for i, c in enumerate("abcdefghijklmnopqrstuvwxyz")}}
    scores = np.full((len(sounds) * frames, len(letters)), -9.0)
    for i, c in enumerate(sounds):
        scores[i * frames:(i + 1) * frames, placer.BLANK] = -0.1
        scores[i * frames + 1, [placer.BLANK, letters[c]]] = [-3 if c != "." else -0.1, -0.1]
    return {"letters": np.arange(len(letters)), "scores": scores.astype(np.float16)}, letters


def test_each_word_is_placed_where_it_sounds():
    heard, letters = heard_as("....sol...y..mar...")
    found = lyrics.timed(["Sol ", "y ", "mar"], heard, letters)
    assert [(round(start, 2), word) for start, _, word in found] == [(0.42, "Sol "), (1.02, "y "), (1.32, "mar")]
    assert placer.spelled(heard, letters) == "solymar"
    # A word that did not sound keeps its order, a number shares the gap, and double letters are told apart.
    starts = [start for start, *_ in lyrics.timed(["sol ", "7 ", "qq ", "mar"], heard, letters)]
    assert starts == sorted(starts) and starts[0] == pytest.approx(0.42) and starts[-1] == pytest.approx(1.32)


def test_more_words_than_time_share_it():
    heard, letters = heard_as("sol")
    found = lyrics.timed(["palabra "] * 9, heard, letters)
    assert len(found) == 9 and found[-1][1] == pytest.approx(0.3)
    assert lyrics.timed([], heard, letters) == []


def test_what_was_heard_is_cut_into_lines():
    said = lyrics.units("siete barcos de papel azul, la tarde se queda quieta y yo me pongo a contar. mar.")
    words = [(i * 0.4, i * 0.4 + 0.3, word) for i, word in enumerate(said)]
    lines = ["".join(text for *_, text in line) for line in lyrics.verses(words)]
    assert lines[0] == "Siete barcos de papel azul" and lines[-1] == "Mar"
    assert max(map(len, lines)) <= lyrics.WIDE
    late = lyrics.verses([(0, 0.3, "uno "), (3, 3.3, "dos "), (4.5, 5, "tres "), (6.5, 7, "cuatro")])
    assert lyrics.lit(late) == [[[0, 0.6, "Uno"]], [[3, 3.6, "Dos "], [4.5, 5.3, "tres"]], [[6.5, 7.3, "Cuatro"]]]


@pytest.mark.parametrize("sounds, code", [
    ("menos de medio metro no encuentro las palabras y ya no sé que decir", "es"),
    ("teles don stand over here i like you care so i know you are not", "en"),
    ("미하은 미안의 하지마 네가 저라 oh baby", "ko"), ("里边没说在见你是否心酸转神了小亮", "zh"), ("ひがりうみにかすむ船ねはさよならの", "ja"),
    ("não sei mais o que fazer com você meu amor quando", "pt"), ("я не могу без тебя жить", "ru"), ("oh", None), ("", None),
])
def test_the_language_is_told_from_what_sounds(sounds, code):
    assert languages.guess(sounds) == code


def test_the_page_offers_the_languages_the_writer_knows():
    page = (Path(__file__).parent.parent / "frontend/src/lyrics.ts").read_text("utf-8")
    assert dict(re.findall(r'\["(\w+)", "([^"]+)"\]', page)) == {code: name for code, (_, name) in languages.NAMES.items()}


@pytest.fixture
def shop(monkeypatch, tmp_path):
    """A site with small models, which cuts the first answer halfway."""
    goods = {"a.onnx": b"0123456789" * 1000, "b.bin": b"tokens"}
    asked = []

    class Shop(BaseHTTPRequestHandler):
        def do_GET(self):
            name, first = self.path.rsplit("/", 1)[-1], int(re.search(r"\d+", self.headers["Range"])[0])
            asked.append((name, first))
            self.send_response(206)
            self.send_header("Content-Length", str(len(goods[name]) - first))
            self.end_headers()
            self.wfile.write(goods[name][first:first + 4000] if len(asked) == 1 else goods[name][first:])

        def log_message(self, *_):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Shop)
    Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(weights, "SITE", f"http://127.0.0.1:{server.server_port}")
    monkeypatch.setattr(weights, "FOLDERS", {"placer": ("x", "1", {name: (len(body), hashlib.sha256(body).hexdigest()) for name, body in goods.items()})})
    yield goods, asked, tmp_path / "models"
    server.shutdown()


def test_the_models_are_fetched_once_and_go_on_after_a_cut(shop):
    goods, asked, root = shop
    told = []
    assert weights.missing(root, "placer") == 10006
    weights.fetch(root, ("placer",), told.append)
    assert asked == [("a.onnx", 0), ("a.onnx", 4000), ("b.bin", 0)]
    assert {p.name: p.read_bytes() for p in (root / "placer").iterdir()} == goods
    assert told == sorted(told) and told[-1] == 1 and weights.missing(root, "placer") == 0
    weights.fetch(root, ("placer",), told.append)
    assert len(asked) == 3


def test_a_damaged_model_is_not_used(shop):
    goods, _, root = shop
    goods["b.bin"] = b"tokenz"
    with pytest.raises(weights.NoWeights, match="dañada"):
        weights.fetch(root, ("placer",), lambda part: None)
    assert weights.missing(root, "placer") == 6 and not list(root.glob("*/*.part"))


def finished(client, url):
    for _ in range(200):
        if (state := client.get(url).json())["status"] != "working":
            return state
        time.sleep(0.05)
    raise AssertionError("still working")


def test_lyrics_are_written_corrected_and_kept(client, song, monkeypatch):
    url = f"/api/songs/{song['id']}/lyrics"
    before = client.get(url).json()
    assert before["status"] == "none" and before["models"]["writer"]["missing"] > before["models"]["placer"]["missing"] == before["models"]["placer"]["size"] > 3e8
    heard, letters = heard_as("...solymar" + "." * 60)

    class Fake:
        def __init__(self, folder):
            pass

        def write(self, voices, language, tell):
            assert language == "Spanish"
            tell(len(voices))
            return ["sol y mar." for _ in voices]

    monkeypatch.setattr(weights, "fetch", lambda *_: None)
    monkeypatch.setattr(placer, "listen", lambda *_: heard)
    monkeypatch.setattr(placer, "alphabet", lambda _: letters)
    monkeypatch.setattr(lyrics, "Writer", Fake)
    monkeypatch.setattr(lyrics.melody, "tidy", lambda *_: [{"start": 0, "end": 5, "note": 60}])
    assert client.post(url, json={"language": "xx"}).status_code == 422
    assert client.post(url, json={"language": "es"}).json()["status"] == "working"
    found = finished(client, url)
    assert (found["status"], found["source"], found["language"]) == ("ready", "heard", "es"), found
    assert [[text for *_, text in line] for line in found["lines"]] == [["Sol ", "y ", "mar"]] and found["lines"][0][0][0] == pytest.approx(0.32)
    listened = []
    monkeypatch.setattr(placer, "listen", lambda *_: listened.append(1) or heard)
    client.post(url, json={"language": "es"})
    finished(client, url)
    assert not listened  # what was heard another time is enough
    client.post(url, json={"language": "es", "afresh": True})
    assert finished(client, url)["status"] == "ready" and listened
    client.put(url, json={"text": "Sol\nmar"})
    found = finished(client, url)
    assert found["source"] == "written" and [line[0][2] for line in found["lines"]] == ["Sol", "mar"]
    monkeypatch.setattr(weights, "fetch", lambda *_: (_ for _ in ()).throw(weights.NoWeights("Sin internet.")))
    client.post(url, json={})
    found = finished(client, url)
    assert found["status"] == "failed" and found["error"] == "Sin internet." and len(found["lines"]) == 2  # what there was stays
    dismissed = client.delete(f"{url}/work").json()
    assert dismissed["status"] == "ready" and len(dismissed["lines"]) == 2
    client.put(url, json={"text": " "})
    assert finished(client, url)["lines"] == []
    assert client.get("/api/songs/000000000000/lyrics").status_code == 404


def test_the_writer_fills_each_place_as_soon_as_it_is_free():
    lengths, busy, told = [3, 1, 40, 2, 5, 1, 0], [], []

    class Quiet(writer.Writer):
        def __init__(self):
            self.pieces, self.bytes = {n: chr(65 + n) for n in range(len(lengths))}, {chr(65 + n): 65 + n for n in range(len(lengths))}

        def read(self, number, voice, language, place):
            return writer.Piece(number, 10, 30, number if lengths[number] else writer.END)

        def step(self, going):
            busy.append(len(going))
            for piece in going.values():
                piece.said.append(piece.token)
                piece.token = piece.token if len(piece.said) < lengths[piece.number] else writer.END

    texts = Quiet().write([None] * len(lengths), "Spanish", told.append)
    assert texts == [chr(65 + n) * min(30, length) for n, length in enumerate(lengths)]  # the third one had no room for more
    assert max(busy) == writer.AT_ONCE and len(busy) == 30 and told == sorted(told) and told[-1] == len(lengths)
    assert Quiet().write([], "Spanish") == []


def test_the_voice_is_taken_apart_once_for_the_notes_and_the_lyrics(tmp_path, monkeypatch):
    path, asked = tmp_path / "song.wav", []
    encode(song_samples([C, G]), str(path))
    voices = melody.voices
    monkeypatch.setattr(melody, "voices", lambda stereo: asked.append(1) or voices(stereo))
    melody.listen(path)
    kept = melody.alone(path)
    assert len(asked) == 1
    monkeypatch.setattr(melody, "_alone", None)
    assert np.abs(kept - melody.alone(path)).max() < 1e-6 and len(asked) == 2
    os.utime(path, (1, 1))  # another recording in its place
    melody.alone(path)
    assert len(asked) == 3


def test_lyrics_can_be_stopped(tmp_path):
    desk = lyrics.Desk(store.Store(tmp_path), lambda song: [])
    first, second = "a" * 12, "b" * 12
    for name in (first, second):
        (tmp_path / name).mkdir()
    started, free = Event(), Event()

    def work(song_id):
        started.set()
        free.wait(10)
        desk.tell(song_id, "words", 0.5)
        return {"lines": []}

    desk.begin(first, work)
    desk.begin(second, work)
    assert started.wait(10)
    desk.stop(second)  # it was waiting for its turn, so there is nothing to wait for
    assert second not in desk.jobs
    desk.stop(first)
    assert desk.jobs[first]["step"] == "stopping"
    free.set()
    desk.listening.shutdown()
    assert not desk.jobs and not desk.saved(first) and not desk.saved(second)


def test_a_correction_does_not_wait_for_another_song(tmp_path):
    desk = lyrics.Desk(store.Store(tmp_path), lambda song: [])
    first, second = "a" * 12, "b" * 12
    for name in (first, second):
        (tmp_path / name).mkdir()
    free = Event()
    desk.begin(first, lambda _: free.wait(10) and {"lines": []})
    desk.begin(second, lambda _: {"lines": []}, light=True)
    for _ in range(100):
        if desk.saved(second):
            break
        time.sleep(0.02)
    assert desk.saved(second) and not desk.saved(first)
    free.set()
    desk.listening.shutdown()
    assert desk.saved(first)


def test_every_model_is_listed_with_its_size_and_licence(tmp_path):
    page = TestClient(create_app(tmp_path), base_url="http://localhost")
    found = page.get("/api/models").json()
    shipped = {p.name: p.stat().st_size for p in models.HERE.iterdir()}
    assert sorted(name for m in models.MODELS for name in m.get("files", [])) == sorted(shipped)  # a new one has to be told too
    assert sorted(m["folder"] for m in models.MODELS if "folder" in m) == sorted(weights.FOLDERS)
    assert all(m[k] for m in found["models"] for k in ("use", "name", "what", "by", "licence", "size"))
    assert sum(m["size"] for m in found["models"] if not m["optional"]) == sum(size for name, size in shipped.items() if not name.startswith("placer"))
    assert {m["here"] == m["size"] for m in found["models"] if not m["optional"]} == {True}
    assert {m["here"] for m in found["models"] if m["optional"]} == {0}
    letters = tmp_path / "models" / "placer" / "tokens.txt"
    letters.parent.mkdir(parents=True)
    letters.write_bytes(b"x")  # only complete files get their name
    now = {m["name"]: m["here"] for m in page.get("/api/models").json()["models"]}
    assert now["Omnilingual ASR CTC 300M"] == weights.PLACER[2]["tokens.txt"][0] and now["Qwen3-ASR 1.7B"] == 0


def test_the_models_give_back_the_memory_they_used():
    names = [p.stem for p in models.HERE.glob("*.onnx") if not p.stem.startswith("placer")]  # its numbers are not here
    assert names and all(nets.load(name).tidy.get_run_config_entry("memory.enable_memory_arena_shrinkage") == "cpu:0" for name in names)
    opened = {p.name for p in Path(nets.__file__).parent.glob("*.py") if "InferenceSession(" in p.read_text("utf-8")}
    assert opened == {"nets.py"}  # so that no model is opened another way


def test_the_pieces_of_a_song_are_heard_at_once_and_come_in_order(monkeypatch):
    together, most = Barrier(2), []
    monkeypatch.setattr(work, "MOST", 2)

    def listen(piece):
        most.append(piece)
        if piece < 2:
            together.wait(10)  # the first two only go on if both are being heard
        time.sleep(0.01 * (5 - piece))
        return piece

    assert list(work.side_by_side(listen, range(5))) == [0, 1, 2, 3, 4]
    assert sorted(most) == [0, 1, 2, 3, 4]


def test_a_song_heard_in_pieces_can_be_cancelled():
    line, heard = work.Work(), []
    with line.listed("chords") as task, pytest.raises(work.Dropped):
        for piece in work.side_by_side(lambda piece: heard.append(piece) or work.breathe(), range(100)):
            line.drop(task["id"])
    assert len(heard) < 20


def test_the_beats_of_a_short_song_and_of_a_long_one():
    """The network listens to thirty seconds at once, in blocks, and a short song leaves some of them empty."""
    tracker = BeatTracker()
    for seconds in (3, 12, 65):
        clicks = np.zeros(seconds * audio.SAMPLE_RATE, np.float32)
        for at in range(0, len(clicks) - 200, audio.SAMPLE_RATE // 2):
            clicks[at: at + 200] = np.hanning(200) * np.sin(np.arange(200) / 3)
        beat, down = tracker.logits(clicks)
        assert len(beat) == len(down) and np.isfinite(beat).all() and beat.min() > -1000


def test_the_quick_beat_model_finds_the_same_as_the_original():
    heard = np.random.default_rng(1).normal(size=(1, 1500, 128)).astype(np.float32)
    for quick, original in zip(BeatTracker().net.hear(spectrogram=heard), nets.load("beat_this_small").hear(spectrogram=heard)):
        assert quick.shape == original.shape and np.abs(quick - original).max() < 1e-4


def test_the_https_address_keeps_its_certificate_until_the_address_changes(tmp_path):
    cert, key = secure.certificate(tmp_path, ["192.168.1.5"])
    first = cert.read_bytes()
    ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER).load_cert_chain(cert, key)
    secure.certificate(tmp_path, ["192.168.1.5"])
    assert cert.read_bytes() == first
    secure.certificate(tmp_path, ["192.168.1.9"])
    assert cert.read_bytes() != first
    second = cert.read_bytes()
    secure.certificate(tmp_path, ["192.168.1.5"])  # an address from before is still good
    assert cert.read_bytes() == second
    cert.write_text("broken")
    secure.certificate(tmp_path, ["192.168.1.5"])
    ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER).load_cert_chain(cert, key)


def test_the_page_knows_where_its_https_address_is(tmp_path):
    ask = lambda **how: TestClient(create_app(tmp_path, 8765, **how), base_url="http://127.0.0.1:8765").get("/api/network").json()["secure"]
    assert [ask(), ask(lan=True), ask(lan=True, secure=True)] == [None, None, 8766]


def test_other_devices_have_one_address_that_opens_and_closes(tmp_path, monkeypatch):
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    monkeypatch.setattr(door, "lan_addresses", lambda: ["127.0.0.2", "127.0.0.3"])  # this computer too, without needing a network
    monkeypatch.setattr(network, "is_lan", lambda host: host.startswith("127.0.0.") and host != "127.0.0.1")
    app = create_app(tmp_path, port)
    way = door.Door(app, tmp_path, port)
    trust = ssl.create_default_context()
    ask = lambda url: httpx.get(url, verify=trust, trust_env=False)
    safe = f"https://127.0.0.2:{port + 1}/api/network"
    for _ in range(2):  # it can open again after closing
        way.open()
        assert way.addresses == [f"http://127.0.0.2:{port}", f"http://127.0.0.3:{port}"] and not way.problem
        plain = ask(way.addresses[0] + "/api/network")
        assert plain.status_code == 200 and plain.json()["secure"] == port + 1  # where the page goes when someone wants to sing
        trust.load_verify_locations(tmp_path / "secure" / "certificate.pem")
        assert ask(safe).status_code == 200
        way.close()
        assert way.addresses == []
        for closed in (safe, f"http://127.0.0.2:{port}/api/version"):
            with pytest.raises(httpx.ConnectError):
                ask(closed)
    # Without a certificate everything but the microphone still works.
    monkeypatch.setattr(secure, "certificate", lambda *_: 1 / 0)
    way.open()
    assert way.addresses[0] == f"http://127.0.0.2:{port}" and way.problem
    assert ask(way.addresses[0] + "/api/network").json()["secure"] is None
    way.close()


def test_the_networks_inside_the_computer_are_not_offered():
    assert network.reachable(["192.168.3.20", "172.30.176.1"]) == ["192.168.3.20"]  # the wifi, and the one of WSL
    assert network.reachable(["192.168.3.20", "10.0.0.7", network.HOTSPOT]) == ["192.168.3.20", "10.0.0.7", network.HOTSPOT]
    assert network.reachable(["172.30.176.1"]) == ["172.30.176.1"] and network.reachable([]) == []


def test_the_window_opens_the_app_lets_devices_in_and_turns_it_off(tmp_path):
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    start = lambda: subprocess.Popen([sys.executable, "-m", "chordmaker", "--window", "--no-browser", "--port", str(port)], text=True,
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, env={**os.environ, "CHORD_MAKER_DATA": str(tmp_path)})
    app = start()
    hear = lambda: json.loads(app.stdout.readline())
    assert hear() == {"url": f"http://127.0.0.1:{port}"}
    assert hear() == {"devices": False, "address": None, "others": [], "qr": [], "problem": ""}
    assert hear() == {"folder": str(tmp_path), "usual": str(tmp_path), "fixed": True, "songs": 0, "before": 0}
    second = start()
    assert json.loads(second.communicate(timeout=60)[0]) == {"taken": f"http://127.0.0.1:{port}"}
    app.stdin.write("devices on\n")
    app.stdin.flush()
    now = hear()
    if now["address"]:  # there may be no network here
        assert now["address"].startswith("http://") and {len(row) for row in now["qr"]} == {len(now["qr"])}
    app.stdin.close()  # as when the window ends, also if it is all of a sudden
    assert app.wait(10) == 0


def test_the_songs_are_in_the_folder_that_each_system_gives_or_where_who_starts_the_app_says(tmp_path, monkeypatch):
    monkeypatch.delenv("CHORD_MAKER_DATA", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "share"))
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    for system, folder in (("win32", tmp_path / "local" / "Lunody"), ("darwin", tmp_path / "Library" / "Application Support" / "Lunody"), ("linux", tmp_path / "share" / "lunody")):
        monkeypatch.setattr(sys, "platform", system)
        assert place.home() == place.library(place.home()) == folder / "library" and not folder.exists()
        folder.mkdir(parents=True)
        (folder / "library.txt").write_text(str(tmp_path / "cloud"))
        assert place.home() == folder / "library" and place.library(place.home()) == tmp_path / "cloud"
    monkeypatch.setenv("CHORD_MAKER_DATA", str(tmp_path / "chosen"))
    assert place.home() == place.library(place.home()) == tmp_path / "chosen"


def test_the_songs_go_to_a_folder_of_their_own_inside_the_chosen_one(tmp_path):
    assert moving.destination(tmp_path) == tmp_path  # it is empty
    (tmp_path / "Fotos").mkdir()
    assert moving.destination(tmp_path) == tmp_path / "Lunody"
    (tmp_path / ("a" * 12)).mkdir()
    (tmp_path / ("a" * 12) / "song.json").write_text("{}")
    assert moving.destination(tmp_path) == tmp_path  # the songs of another computer


def shelf_song(name, title="Una", chord=0, **more):
    return {"id": name, "title": title, "duration": 1, "tempo": 100, "created": 1, "keys": [{"beat": 0, "tonic": 0, "mode": "major"}], "beats": [0.0, 0.5], "media": "source.mp3",
            "chords": [{"beat": 0, "root": chord, "quality": "maj", "bass": None}], **more}


def two_computers(tmp_path):
    """Two that use the same folder. What the cloud service does with it, the tests do by hand."""
    shared, name = tmp_path / "cloud", "a" * 12
    (shared / name).mkdir(parents=True)
    (shared / name / "source.mp3").write_bytes(b"sound")
    first, second = (store.Store(shared, tmp_path / home) for home in ("pc", "mac"))
    first.save(shelf_song(name))
    second.load(name)
    return first, second, shared / name / "song.json"


def correct(shelf, chord):
    song = shelf.load("a" * 12)
    song["chords"][0]["root"] = chord
    shelf.save({**song, "revision": song["revision"] + 1})
    return song["revision"] + 1


def roots(shelf):
    now = shelf.load("a" * 12)
    return now["chords"][0]["root"], [shelf.load_earlier("a" * 12, moment)["chords"][0]["root"] for moment in shelf.earlier("a" * 12)]


def test_computers_that_take_turns_do_not_get_in_each_others_way(tmp_path):
    first, second, _ = two_computers(tmp_path)
    for chord, shelf in enumerate((second, first, first, second), 1):
        correct(shelf, chord)
        assert roots(first) == roots(second) == (chord, [])
    assert store.Store(first.root, first.home).load("a" * 12)["chords"][0]["root"] == 4


def test_nothing_is_lost_when_the_cloud_drops_one_of_two_corrections(tmp_path):
    first, second, file = two_computers(tmp_path)
    before = file.read_text("utf-8")
    old = correct(first, 5)
    file.write_text(before, "utf-8")  # the second computer has not heard of it
    correct(second, 7)  # and what it writes arrives last
    assert roots(first) == (7, [5]) and roots(second) == (7, [5])
    assert first.load("a" * 12)["revision"] > old, "the open pages have to read it again"
    assert first.list()[0]["crossed"] == 1
    # Once is enough, also after opening the app again and going on.
    again = store.Store(first.root, first.home)
    assert roots(again) == (7, [5])
    correct(again, 8)
    assert roots(again) == roots(second) == (8, [5])
    second.looked("a" * 12)
    assert first.list()[0]["crossed"] == 0 and first.list()[0]["earlier"] == 1
    again.bring_back("a" * 12, again.earlier("a" * 12)[0])
    assert roots(again) == roots(second) == (5, [8])


@pytest.mark.parametrize("name", ["song-MY-PC.json", "song (1).json", "song 2.json", "song (conflicted copy 2026-12-27).json"])
def test_the_copies_a_cloud_service_leaves_beside_become_earlier_versions(tmp_path, name):
    first, second, file = two_computers(tmp_path)
    before = file.read_text("utf-8")
    correct(first, 5)
    file.rename(file.with_name(name))
    file.write_text(before, "utf-8")
    correct(second, 7)
    third = store.Store(first.root, tmp_path / "third")
    assert roots(third) == (7, [5]) and not file.with_name(name).exists()
    assert roots(first) == roots(second) == (7, [5])


def on_the_page(shelf):
    """The same song in an open page, with a way to correct it."""
    page, url = TestClient(create_app(shelf.root, home=shelf.home), base_url="http://localhost"), "/api/songs/" + "a" * 12
    seen = page.get(url).json()

    def put(chord, revision):
        chords = [{**seen["chords"][0], "root": chord}]
        return page.put(url, json={**{k: seen[k] for k in ("title", "keys")}, "chords": chords, "beatsPerBar": 4, "bars": [0], "revision": revision})
    return page, url, put, seen["revision"]


@pytest.mark.parametrize("names", [["song(1).json", "song 2.json", "song 3.json"], []])
def test_a_song_that_the_cloud_takes_away_while_it_is_corrected_is_put_back(tmp_path, names):
    """iCloud for Windows does this with a file that is saved often: it leaves it with other names, or with none."""
    first, _, file = two_computers(tmp_path)
    page, url, put, revision = on_the_page(first)
    for step, chord in enumerate((3, 4, 5)):
        assert put(chord, revision + step).status_code == 200
        if names:
            shutil.copyfile(file, file.with_name(names[step]))
    file.unlink()
    (file.parent / "half").write_text("adding " + first.memory.hand)  # it also brings back what was deleted
    assert page.get(url + "/text").status_code == 200
    assert put(6, revision + 3).json() == {"revision": revision + 4}, "the open page goes on as if nothing had happened"
    assert roots(first) == (6, []) and not list(file.parent.glob("song?*.json"))
    file.unlink()
    assert [s["id"] for s in page.get("/api/songs").json()] == ["a" * 12], "it does not leave the list either"
    assert roots(first)[0] == 6


def test_opening_the_app_another_day_does_not_sweep_a_song_without_its_chart(tmp_path):
    first, _, file = two_computers(tmp_path)
    correct(first, 5)
    file.rename(file.with_name("song 2.json"))
    (file.parent / "half").write_text("adding " + first.memory.hand)
    os.utime(file.with_name("half"), (0, 0))
    again = store.Store(first.root, first.home)
    assert roots(again) == (5, [])
    file.unlink()
    assert roots(store.Store(first.root, first.home)) == (5, []), "also with no copy beside"


def test_the_newest_copy_stays_and_one_of_another_computer_is_kept(tmp_path):
    first, second, file = two_computers(tmp_path)
    before = file.read_text("utf-8")
    correct(first, 5)
    file.rename(file.with_name("song 2.json"))
    file.write_text(before, "utf-8")
    time.sleep(0.01)
    correct(second, 7)
    file.rename(file.with_name("song 3.json"))
    assert roots(first) == (7, [5]) and not list(file.parent.glob("song?*.json"))


def test_going_back_to_an_older_version_is_not_a_correction_of_somebody_else(tmp_path):
    first, _, file = two_computers(tmp_path)
    page, url, put, revision = on_the_page(first)
    assert put(3, revision).status_code == 200
    older = file.read_text("utf-8")
    assert put(4, revision + 1).status_code == 200
    file.write_text(older, "utf-8")
    assert put(5, revision + 2).json() == {"revision": revision + 3}
    assert roots(first) == (5, [])


@pytest.mark.parametrize("inside", ["", '{"id": "aaaa'])
def test_a_damaged_song_is_put_back_from_what_this_computer_remembers(tmp_path, inside):
    """A power cut can leave the file empty, and a cloud service can bring only part of it."""
    first, _, file = two_computers(tmp_path)
    correct(first, 5)
    first.save_lyrics("a" * 12, {"lines": [[[0, 1, "la"]]]})
    for name in ("song.json", "lyrics.json"):
        file.with_name(name).write_text(inside)
    again = store.Store(first.root, first.home)
    assert [s["id"] for s in again.list()] == ["a" * 12] and roots(again) == (5, [])
    assert again.lyrics("a" * 12)["lines"] == [[[0, 1, "la"]]]
    file.write_text(inside)
    assert correct(again, 6) and roots(again) == (6, []), "also in the middle of the corrections"


@pytest.mark.parametrize("wrong", ["", "[[0, 1", None])
def test_a_damaged_file_beside_a_song_does_not_hide_the_library(tmp_path, wrong):
    first, _, file = two_computers(tmp_path)
    (first.begin("b" * 12) / "source.mp3").write_bytes(b"sound")
    first.save(shelf_song("b" * 12))
    if wrong is None:
        file.write_text('{"id": "' + "a" * 12 + '", "hands": {"another": 1}, "saved": 9}')  # it can be read and is not a song
        first.memory.forget("a" * 12)
    else:
        file.with_name("voice-3.json").write_text(wrong)
    page = TestClient(create_app(first.root, home=first.home), base_url="http://localhost")
    found = {song["id"]: song["voice"] for song in page.get("/api/songs").json()}
    assert found == {"b" * 12: "none"} | ({} if wrong is None else {"a" * 12: "none"})


def test_what_was_heard_is_heard_again_if_its_file_is_damaged(tmp_path, monkeypatch):
    first, _, file = two_computers(tmp_path)
    for name in ("voice-3.json", "heard.npz"):
        file.with_name(name).write_bytes(b"")
    monkeypatch.setattr(melody, "listen", lambda media: [[0.0, 0.4, 60, 0.0]])
    monkeypatch.setattr(server, "hear_again", lambda media, song, heard: analysis.keep(heard, np.zeros((2, 170)), np.zeros((2, 12))))
    monkeypatch.setattr(server, "options", lambda heard, first, last: [])
    page, url, _, _ = on_the_page(first)
    assert [note["note"] for note in page.get(url + "/melody").json()] == [60]
    assert page.get(url + "/options", params={"start": 0, "end": 1}).status_code == 200


def test_a_damaged_earlier_version_does_not_hide_the_others(tmp_path):
    first, _, file = two_computers(tmp_path)
    for _ in range(2):
        first.set_aside(first.load("a" * 12))
    moments = first.earlier("a" * 12)
    (file.parent / "earlier" / str(moments[0]) / "song.json").write_text("")
    page, url, _, _ = on_the_page(first)
    assert [one["moment"] for one in page.get(url + "/earlier").json()] == moments[1:]


def test_the_last_correction_wins_when_the_cloud_went_back_while_the_app_was_closed(tmp_path):
    first, _, file = two_computers(tmp_path)
    correct(first, 3)
    older = file.read_text("utf-8")
    correct(first, 4)
    file.write_text(older, "utf-8")
    assert roots(store.Store(first.root, first.home)) == (4, [])


def test_a_song_without_its_chart_can_be_deleted(tmp_path):
    first, _, file = two_computers(tmp_path)
    file.unlink()
    first.delete("a" * 12)
    assert first.list() == [] and not file.parent.exists()


def test_a_failure_inside_is_not_told_as_a_song_that_is_no_more(tmp_path):
    first, _, file = two_computers(tmp_path)
    page, url, _, _ = on_the_page(first)
    song = json.loads(file.read_text("utf-8"))
    del song["title"]
    file.write_text(json.dumps(song), "utf-8")
    trouble._happened.clear()
    answer = TestClient(page.app, base_url="http://localhost", raise_server_exceptions=False).get(url + "/text")
    assert answer.status_code == 500 and "KeyError: " in page.get("/api/report").json()["text"]
    trouble._happened.clear()


def test_a_song_that_another_computer_deletes_does_not_come_back(tmp_path):
    first, second, file = two_computers(tmp_path)
    correct(first, 5)
    file.replace(file.with_name("half"))  # the news come in parts
    assert first.list() == []
    with pytest.raises(KeyError):
        first.load("a" * 12)
    file.with_name("half").unlink()
    file.with_name("source.mp3").unlink()
    assert first.list() == [] and not file.exists()


def test_lyrics_that_the_cloud_takes_away_are_put_back(tmp_path):
    first, _, file = two_computers(tmp_path)
    first.save_lyrics("a" * 12, {"source": "written", "lines": [[[0, 1, "uno"]]]})
    file.with_name("lyrics.json").rename(file.with_name("lyrics 2.json"))
    assert first.lyrics("a" * 12)["lines"][0][0][2] == "uno" and not file.with_name("lyrics 2.json").exists()


def test_a_correction_with_the_same_number_does_not_replace_another(tmp_path):
    """The number of the open page is the same on both computers, but it stands for other chords."""
    first, second, file = two_computers(tmp_path)
    page = TestClient(create_app(first.root, home=first.home), base_url="http://localhost")
    url = "/api/songs/" + "a" * 12
    seen = page.get(url).json()
    correct(second, 7)
    change = {k: seen[k] for k in ("title", "keys", "chords")} | {"beatsPerBar": 4, "bars": [0], "revision": seen["revision"]}
    assert page.put(url, json=change).status_code == 409
    now = page.get(url).json()
    assert now["revision"] > seen["revision"] and now["chords"][0]["root"] == 7
    assert page.put(url, json={**change, "revision": now["revision"]}).status_code == 200


def test_lyrics_corrected_on_two_computers_are_both_kept(tmp_path):
    first, second, file = two_computers(tmp_path)
    first.save_lyrics("a" * 12, {"source": "written", "lines": [[[0, 1, "uno"]]]})
    before = (words := file.with_name("lyrics.json")).read_text("utf-8")
    second.lyrics("a" * 12)
    first.save_lyrics("a" * 12, {"source": "written", "lines": [[[0, 1, "dos"]]]})
    words.write_text(before, "utf-8")
    second.save_lyrics("a" * 12, {"source": "written", "lines": [[[0, 1, "tres"]]]})
    assert first.lyrics("a" * 12)["lines"][0][0][2] == "tres" and len(first.crossed("a" * 12)) == 1
    first.bring_back("a" * 12, first.earlier("a" * 12)[0])
    assert second.lyrics("a" * 12)["lines"][0][0][2] == "dos"
    assert json.loads((file.parent / "earlier" / str(second.earlier("a" * 12)[0]) / "lyrics.json").read_text("utf-8"))["lines"][0][0][2] == "tres"


def test_a_song_that_another_computer_is_adding_is_left_alone(tmp_path):
    """The news that it is whole may be on their way. Deleting it here would delete it there."""
    first, second = store.Store(tmp_path / "cloud", tmp_path / "pc"), tmp_path / "mac"
    folder = first.begin("b" * 12)
    os.utime(folder / "half", (0, 0))
    store.Store(tmp_path / "cloud", second)
    assert folder.is_dir()
    store.Store(tmp_path / "cloud", tmp_path / "pc")
    assert not folder.exists()


def test_what_the_cloud_has_not_brought_is_said_and_nothing_breaks(tmp_path, monkeypatch):
    first, _, file = two_computers(tmp_path)
    page = TestClient(create_app(first.root, home=first.home), base_url="http://localhost")
    url = "/api/songs/" + "a" * 12
    shutil.copytree(file.parent, file.parent.with_name("a" * 12 + " 2"))  # a folder that the service repeated
    assert [s["id"] for s in page.get("/api/songs").json()] == ["a" * 12]
    with monkeypatch.context() as cloud:
        whole = Path.open
        cloud.setattr(store, "away", lambda path: path.name == "source.mp3")
        assert page.get("/api/songs").json()[0]["away"]
        assert page.get(url + "/media").content == b"sound"  # reading it brings it

        def offline(path, *how, **more):
            if path.name == "source.mp3":
                raise TimeoutError
            return whole(path, *how, **more)
        cloud.setattr(Path, "open", offline)
        assert page.get(url + "/media").status_code == 503 and page.get(url).status_code == 200
    file.with_name("source.mp3").unlink()
    assert page.get(url + "/sound?rate=8000&start=0&frames=10").status_code == 503
    first.root.rename(tmp_path / "gone")  # the disk was taken out
    for path in ("/api/songs", url):
        assert page.get(path).status_code == 503 and str(first.root) in page.get(path).json()["detail"]


@pytest.fixture
def usual(tmp_path, monkeypatch):
    """The folders that this computer gives to the app, with two songs in the usual place."""
    monkeypatch.delenv("CHORD_MAKER_DATA", raising=False)
    monkeypatch.setattr(place, "own_folder", lambda: tmp_path / "own")
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "person")
    home = place.home()
    app = create_app(home, home=home)
    for name in ("a" * 12, "b" * 12):
        (app.state.store.begin(name) / "source.mp3").write_bytes(b"sound" * 100)
        app.state.store.save(shelf_song(name))
        (home / name / "half").unlink()
    (home / "models" / "writer").mkdir(parents=True)
    return app


def test_the_songs_are_taken_to_the_folder_of_a_cloud_and_a_copy_stays(tmp_path, usual):
    shelf, mover, cloud = usual.state.store, usual.state.mover, tmp_path / "OneDrive"
    (cloud / "Fotos").mkdir(parents=True)
    correct(shelf, 3)
    plan = mover.look(cloud)
    assert (plan["look"], plan["songs"], plan["there"], plan["problem"]) == (str(cloud / "Lunody"), 2, 0, "") and plan["bytes"] > 1000
    assert not (cloud / "Lunody").exists(), "looking changes nothing"
    told = []
    mover.take(cloud / "Lunody", told.append)
    assert told[-1] == 1 and shelf.root == place.library(place.home()) == cloud / "Lunody"
    assert sorted(p.name for p in cloud.iterdir()) == ["Fotos", "Lunody"] and len(shelf.list()) == 2 and roots(shelf) == (3, [])
    assert not list(shelf.root.rglob("half")) and not list(shelf.root.rglob("*.tmp")) and not (shelf.root / "models").exists()
    assert (shelf.home / "models" / "writer").is_dir() and store.songs_in(shelf.home) == []
    assert mover.state()["songs"] == 2 and mover.state()["before"] > 1000
    assert len(list(shelf.home.glob("before/*/*/song.json"))) == 2
    assert mover.look(cloud)["problem"] == "same" and mover.look(shelf.root / ("a" * 12))["problem"] == "inside"
    assert mover.look(Path(place.__file__).parent)["problem"] == "inside" and mover.look(tmp_path / "nowhere")["problem"] == "closed"
    mover.clear()
    assert mover.state()["before"] == 0 and len(shelf.list()) == 2


@pytest.mark.parametrize("remembered", [True, False])
def test_a_song_whose_chart_the_cloud_takes_away_is_not_left_behind_nor_deleted(tmp_path, usual, monkeypatch, remembered):
    shelf, mover, cloud = usual.state.store, usual.state.mover, tmp_path / "cloud"
    cloud.mkdir()
    correct(shelf, 3)
    (shelf.root / ("b" * 12) / "song.json").unlink()  # one before it begins
    assert mover.look(cloud)["songs"] == 2
    whole = mover.bring

    def bring(song, there, copied):
        whole(song, there, copied)
        if song.name == "a" * 12:  # and another once it was copied
            (song / "song.json").unlink(missing_ok=True)
            if not remembered:
                shelf.memory.forget(song.name)
    monkeypatch.setattr(mover, "bring", bring)
    mover.take(cloud, lambda share: None)
    assert shelf.root == cloud and len(shelf.list()) == 2 and roots(shelf) == (3, [])


def test_a_song_deleted_while_the_others_are_copied_does_not_arrive(tmp_path, usual, monkeypatch):
    shelf, mover, cloud = usual.state.store, usual.state.mover, tmp_path / "cloud"
    cloud.mkdir()
    whole = mover.bring

    def bring(song, there, copied):
        whole(song, there, copied)
        for name in ("a" * 12, "b" * 12):
            if (shelf.root / name).exists():
                shelf.delete(name)
    monkeypatch.setattr(mover, "bring", bring)
    mover.take(cloud, lambda share: None)
    assert shelf.root == cloud and shelf.list() == []


def test_one_damaged_song_does_not_stop_the_others_from_being_taken(tmp_path, usual):
    shelf, mover, cloud = usual.state.store, usual.state.mover, tmp_path / "cloud"
    cloud.mkdir()
    mover.take(cloud, lambda share: None)
    correct(shelf, 4)
    mover.take(shelf.home, lambda share: None)
    (shelf.root / ("a" * 12) / "song.json").write_text("")
    mover.take(cloud, lambda share: None)
    assert len(shelf.list()) == 2 and roots(shelf) == (4, [])


def test_the_songs_come_back_and_the_shared_folder_stays_as_it_was(tmp_path, usual):
    shelf, mover, cloud = usual.state.store, usual.state.mover, tmp_path / "cloud"
    cloud.mkdir()
    mover.take(Path(mover.look(cloud)["look"]), lambda share: None)
    assert shelf.root == cloud, "an empty folder is used as it is"
    correct(shelf, 4)
    assert mover.look(shelf.home)["look"] == str(shelf.home)
    mover.take(shelf.home, lambda share: None)
    assert shelf.root == shelf.home == place.library(place.home()) and roots(shelf) == (4, []) and len(store.songs_in(cloud)) == 2
    correct(shelf, 5)  # and the folder is chosen once more: the later correction wins there, and it is not a crossing
    mover.take(cloud, lambda share: None)
    assert roots(shelf) == (5, []) and len(shelf.list()) == 2


def test_going_back_while_the_shared_folder_is_not_there_opens_the_copy_that_stayed(tmp_path, usual):
    shelf, home, cloud = usual.state.store, usual.state.store.home, tmp_path / "cloud"
    cloud.mkdir()
    usual.state.mover.take(cloud, lambda share: None)
    correct(shelf, 4)
    cloud.rename(tmp_path / "gone")
    elsewhere = create_app(tmp_path / "other", home=home).state
    assert elsewhere.mover.state()["before"] == 0, "it is the only copy at hand, so nobody offers to delete it"
    elsewhere.mover.clear()
    told = []
    with pytest.MonkeyPatch.context() as mouth:
        mouth.setattr("chordmaker.window.say", lambda **message: told.append(message))
        assert window.find_songs(io.StringIO(f"songs use {home}\n"), home) == home
    assert told == [{"lost": str(cloud), "usual": str(home)}]
    again = create_app(home, home=home).state
    assert len(again.store.list()) == 2 and again.mover.state()["before"] == 0
    assert roots(again.store) == (0, [4]), "what this computer corrected in that folder is offered too"
    (tmp_path / "gone").rename(cloud)
    again.mover.take(cloud, lambda share: None)
    assert len(again.store.list()) == 2 and roots(again.store)[0] == 4


def test_a_second_computer_joins_the_folder_with_its_own_songs(tmp_path, usual):
    cloud, name = tmp_path / "cloud", "a" * 12
    other = store.Store(cloud, tmp_path / "mac")
    (cloud / name).mkdir()
    (cloud / name / "source.mp3").write_bytes(b"other")
    other.save(shelf_song(name, chord=9))  # both had a copy of the same song, and each corrected its own
    (cloud / ("c" * 12)).mkdir()
    other.save(shelf_song("c" * 12))
    plan = usual.state.mover.look(cloud)
    assert (plan["songs"], plan["there"]) == (2, 2)
    usual.state.mover.take(cloud, lambda share: None)
    assert len(other.list()) == 3 and roots(other) == (9, [0]) == roots(usual.state.store)
    assert (cloud / name / "source.mp3").read_bytes() == b"other"


def test_a_copy_that_fails_changes_nothing(tmp_path, usual, monkeypatch):
    shelf, cloud = usual.state.store, tmp_path / "cloud"
    cloud.mkdir()
    with monkeypatch.context() as broken:
        broken.setattr("chordmaker.moving.filecmp.cmp", lambda *_, **more: False)
        with pytest.raises(OSError):
            usual.state.mover.take(cloud, lambda share: None)
    assert shelf.root == shelf.home == place.library(place.home()) and len(shelf.list()) == 2 and store.songs_in(cloud) == []
    usual.state.mover.take(cloud, lambda share: None)
    assert len(store.Store(cloud, tmp_path / "mac").list()) == 2


def test_what_is_corrected_or_deleted_during_the_copy_counts(tmp_path, usual):
    shelf, cloud = usual.state.store, tmp_path / "cloud"
    cloud.mkdir()

    def meanwhile(share):
        if share == 1 and not (shelf.home / "done").exists():
            (shelf.home / "done").touch()
            correct(shelf, 6)
            shelf.delete("b" * 12)
    usual.state.mover.take(cloud, meanwhile)
    assert roots(shelf) == (6, []) and [s["id"] for s in shelf.list()] == ["a" * 12]


def test_the_window_changes_the_folder_and_says_when_it_is_not_there(tmp_path):
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    env = {**os.environ, "HOME": str(tmp_path / "person"), "XDG_DATA_HOME": str(tmp_path / "own")}
    env.pop("CHORD_MAKER_DATA", None)

    def start():
        return subprocess.Popen([sys.executable, "-m", "chordmaker", "--window", "--no-browser", "--port", str(port)], text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env)

    def ask(app, line, until):
        if line:
            app.stdin.write(line + "\n")
            app.stdin.flush()
        while until not in (said := json.loads(app.stdout.readline())):
            pass
        return said
    disk, app = tmp_path / "Disco ñ", start()
    disk.mkdir()
    usual = ask(app, "", "folder")["usual"]
    assert ask(app, f"songs look {disk}", "look") == {"look": str(disk), "songs": 0, "bytes": 0, "there": 0, "problem": ""}
    assert ask(app, f"songs take {disk}", "folder")["folder"] == str(disk)
    app.stdin.close()
    assert app.wait(10) == 0
    disk.rename(tmp_path / "taken out")
    app = start()
    assert ask(app, "", "lost") == {"lost": str(disk), "usual": usual}
    assert not disk.exists(), "an empty library must not take its place"
    assert ask(app, f"songs use {tmp_path / 'taken out'}", "folder")["folder"] == str(tmp_path / "taken out")
    app.stdin.close()
    app.wait(10)


@pytest.mark.parametrize("folder, book, known, used", [
    ("launcher", "Texts.cs", r"\[%s\] =\s*\(", ".cs"),
    ("mac", "Texts.swift", r"%s:\s*\(", ".swift"),
])
def test_the_programs_that_open_the_app_say_everything_in_three_languages(folder, book, known, used):
    """They have their own texts, because they run before there is any Python."""
    folder = Path(__file__).parents[1] / folder
    text = r'"((?:[^"\\]|\\.)+)"'
    known = set(re.findall(known % text, (folder / book).read_text("utf-8")))
    code = "".join(path.read_text("utf-8") for path in folder.glob("*" + used) if path.name != book)
    assert set(re.findall(r"\bT\(" + text, code)) <= known
    assert not {said for said in known if f'"{said}"' not in code}
    for name in ("REPOSITORY", "DONATIONS", "__version__"):
        assert re.search(rf'\bsaid\("{name}"\)', code, re.I)
        assert re.search(f'^{name} = ".+"$', Path(network.__file__).with_name("__init__.py").read_text("utf-8"), re.M)


def texts_of_the_code():
    """Every text in the program and, apart, the ones it passes to be translated."""
    package = Path(translate.__file__).parent
    every, said = set(), set()

    def constants(node):
        return {n.value for n in ([node.body, node.orelse] if isinstance(node, ast.IfExp) else [node]) if isinstance(n, ast.Constant)}

    for path in package.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text("utf-8"))):
            every |= constants(node)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("tr", "plural", "reply"):
                for given in node.args[1:3] if node.func.id == "plural" else node.args[:1]:
                    said |= constants(given)
    # These are kept in tables and translated when they are used.
    for table in (explain.COLOURS, explain.MOVES):
        said |= {one for row in table.values() for one in row if one}
    said |= {*explain.LEVELS.values(), *explain.TENSIONS.values(), *opportunities.KINDS}
    said |= {model[part] for model in models.MODELS for part in ("use", "what", "note") if part in model}
    return every, said


@pytest.mark.parametrize("code", ["en", "zh"])
def test_every_text_is_translated(code):
    book = translate.BOOKS[code]
    every, said = texts_of_the_code()
    assert not said - book.keys() and not book.keys() - every
    gaps = lambda one: sorted(re.findall(r"{\w*}", one))
    assert [one for one, other in book.items() if gaps(one) != gaps(other) or one.strip() and not other.strip()] == []


def test_the_page_speaks_the_same_languages():
    page = (Path(__file__).parent.parent / "frontend/src/translate.ts").read_text("utf-8")
    assert set(re.findall(r'(\w+): "', re.search("TONGUES = {(.*?)}", page)[1])) == {translate.OWN, *translate.BOOKS}


@pytest.mark.parametrize("tags, code", [(["zh-CN", "en"], "zh"), (["fr-FR", " en;q=0.8"], "en"), (["es_MX.UTF-8"], "es"), (["EN"], "en"), (["fr"], "es"), ([""], "es")])
def test_the_closest_language(tags, code):
    assert translate.closest(tags) == code


@pytest.mark.parametrize("tongue, title, key", [("es", "Título: ", " mayor"), ("en", "Title: ", " major"), ("zh", "歌名：", " 大调")])
def test_each_page_gets_its_language(client, song, tongue, title, key):
    url, headers = f"/api/songs/{song['id']}", {"accept-language": tongue}
    get = lambda path: client.get(path, headers=headers)
    plan = get(url + "/reharmony").json()
    told = json.dumps([plan["answers"], [option for change in plan["changes"] for option in change["options"]]], ensure_ascii=False)
    written = get(url + "/text").text.replace(client.get(url).json()["title"], "")
    refused = get("/api/songs/00000000000000000000000000000000").json()["detail"]
    for one in (told, written, refused):
        assert bool(re.search("[áéíóúñ¿¡]", one)) == (tongue == "es")
        assert bool(re.search("[\u4e00-\u9fff]", one)) == (tongue == "zh")
    assert title in written and key in written
    assert (b"NotoSansSC" in get(url + "/pdf").content) == (tongue == "zh")


@pytest.mark.skipif(sys.platform == "win32", reason="Lunody.exe does this on Windows")
@pytest.mark.parametrize("version, fits", [("3.9", False), ("3.10", True), ("3.13", True), ("3.15", False)])
def test_the_script_only_starts_with_a_python_that_has_the_packages(tmp_path, version, fits):
    root = Path(__file__).parent.parent
    for name in ("iniciar.sh", "pyproject.toml"):
        (tmp_path / name).write_bytes((root / name).read_bytes())
    tools = tmp_path / "tools"
    tools.mkdir()
    for name in ("cat", "cksum", "dirname", "sed", "uname"):
        (tools / name).symlink_to(shutil.which(name))
    fake = tools / "python3"  # answers as that version, and only notes down what it is asked to install
    fake.write_text(f'''#!{sys.executable}
import sys
sys.version_info = ({version.replace(".", ", ")}, 0)
if sys.argv[1] == "-c":
    sys.platform = "linux"
    exec(sys.argv[2])
sys.exit("asked for " + " ".join(sys.argv[1:]))
''', "utf-8")
    fake.chmod(0o755)
    said = subprocess.run([shutil.which("sh"), str(tmp_path / "iniciar.sh")], env={"PATH": str(tools)}, capture_output=True, text=True)
    assert said.returncode == 1
    assert ("asked for -m venv" in said.stderr) == fits and ("Python 3.13" in said.stdout) != fits


@pytest.fixture
def releases(monkeypatch):
    """A GitHub that answers whatever the test puts in `answer`, and keeps what it was asked."""
    answer, asked = {}, []

    class GitHub(BaseHTTPRequestHandler):
        def do_GET(self):
            asked.append((self.path, dict(self.headers)))
            status, body = answer["now"]
            self.send_response(status)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), GitHub)
    Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(updates, "SITE", f"http://127.0.0.1:{server.server_port}")
    monkeypatch.setattr(updates, "__version__", "0.46.0")
    yield answer, asked
    server.shutdown()


@pytest.mark.parametrize("tag, version", [("0.47.0", "0.47.0"), ("v0.46.1", "0.46.1"), ("0.100.0", "0.100.0"), ("0.46.0", None), ("v0.46.0", None), ("0.9.9", None), ("prueba", None), ("0.47", None)])
def test_a_newer_version_is_told(releases, tmp_path, tag, version):
    answer, asked = releases
    answer["now"] = 200, json.dumps({"tag_name": tag}).encode()
    app = TestClient(create_app(tmp_path), base_url="http://localhost")
    for _ in range(2):
        assert app.get("/api/update").json() == {"version": version, "page": f"https://{REPOSITORY}/releases/latest"}
    assert [path for path, _ in asked] == ["/repos/EdgarConD/lunody/releases/latest"]  # one answer is good for the whole day


@pytest.mark.parametrize("bad", [(404, b'{"message": "Not Found"}'), (403, b"{}"), (200, b"<html>"), (200, b"[]"), (200, b"{}"), (200, b'{"tag_name": null}')])
def test_without_an_answer_about_versions_nothing_is_told(releases, bad):
    answer, asked = releases
    news = updates.Updates()
    answer["now"] = bad
    assert news.newer() is None
    answer["now"] = 200, b'{"tag_name": "0.47.0"}'  # and it asks again the next time
    assert news.newer() == "0.47.0"


def test_without_internet_no_version_is_told(monkeypatch):
    with socket.socket() as nobody:
        nobody.bind(("127.0.0.1", 0))
        monkeypatch.setattr(updates, "SITE", f"http://127.0.0.1:{nobody.getsockname()[1]}")
        assert updates.Updates().newer() is None


# When something fails

FULL = OSError(errno.ENOSPC, "No space left on device")


def raising(problem):
    def fail(*_, **__):
        raise problem
    return fail


@pytest.fixture
def shelf(tmp_path):
    """An app that answers its failures, as the page sees them."""
    return TestClient(create_app(tmp_path / "library"), base_url="http://localhost", raise_server_exceptions=False, headers={"accept-language": "es"})


@pytest.fixture(scope="module")
def tune(tmp_path_factory):
    folder = tmp_path_factory.mktemp("tune")
    samples = song_samples([C, AM, F, G] * 3)
    for name in ("a.mp3", "a.m4a", "a.flac"):
        encode(samples, str(folder / name))
    return folder


@pytest.mark.parametrize("name, told", [
    ("empty.mp3", "está vacío"), ("noise.mp3", "está dañado"), ("page.mp3", "está dañado"), ("half.m4a", "está dañado"), ("short.wav", "menos de un segundo"), ("mute.mp4", "no tiene sonido"), ("song.m4p", "protegido"),
])
def test_a_file_that_cannot_be_opened_says_why(shelf, tune, tmp_path, name, told):
    path = tmp_path / name
    if name == "short.wav":
        encode(song_samples([C])[:RATE // 2], str(path))
    elif name == "mute.mp4":
        subprocess.run([FFMPEG, "-v", "error", "-f", "lavfi", "-i", "color=c=red:s=64x64:r=5", "-t", "3", str(path)], check=True)
    else:
        whole = (tune / "a.m4a").read_bytes()
        path.write_bytes({"empty.mp3": b"", "noise.mp3": np.random.default_rng(0).bytes(90000), "page.mp3": b"<html>no</html>" * 90,
                          "half.m4a": whole[:len(whole) // 2], "song.m4p": whole.replace(b"mp4a", b"drms")}[name])
    reply = shelf.post("/api/songs", files={"file": (name, path.read_bytes())})
    assert reply.status_code == 422 and told in reply.json()["detail"]
    assert shelf.get("/api/songs").json() == [] and not list((tmp_path / "library").glob("*/half"))


def test_a_recording_that_came_cut_short_is_told(shelf, tune):
    for name, lacks in (("a.mp3", 0), ("a.flac", 0), ("a.mp3", 12), ("a.flac", 12)):
        whole = (tune / name).read_bytes()
        shelf.post("/api/songs", files={"file": (name, whole[:len(whole) // 2] if lacks else whole)})
        assert abs(shelf.get("/api/songs").json()[0]["lacks"] - lacks) <= 1


def test_a_recording_that_does_not_fit_in_the_memory_is_refused(shelf, tune, monkeypatch):
    monkeypatch.setattr(trouble, "longest", lambda: 0.2)  # minutes
    reply = shelf.post("/api/songs", files={"file": ("a.mp3", (tune / "a.mp3").read_bytes())})
    assert reply.status_code == 422 and "muy larga" in reply.json()["detail"]


@pytest.mark.parametrize("memory, minutes", [(2e9, 10), (5.85e9, 17), (16e9, 48), (64e9, 60), (None, 20)])
def test_the_longest_song_goes_by_the_memory(monkeypatch, memory, minutes):
    monkeypatch.setattr(trouble, "memory", lambda: memory)
    assert trouble.longest() == minutes


def test_this_computer_says_its_memory():
    assert trouble.memory() > 5e8


def test_with_the_disk_full_the_person_knows_and_nothing_is_left_halfway(shelf, tune, tmp_path, monkeypatch):
    song = {"file": ("a.mp3", (tune / "a.mp3").read_bytes())}
    saved = shelf.post("/api/songs", files=song).json()
    url = f"/api/songs/{saved['id']}"
    before = shelf.get(url).json()
    with monkeypatch.context() as patch:
        patch.setattr(store, "write", raising(FULL))
        for reply in (shelf.post("/api/songs", files=song), shelf.put(url, json={**edits(saved), "title": "Otra"}), shelf.put(url + "/details", json={"title": "Otra"})):
            assert reply.status_code == 507 and "disco está lleno" in reply.json()["detail"]
    with monkeypatch.context() as patch:
        patch.setattr(Path, "write_text", raising(FULL))
        assert shelf.post("/api/songs", files=song).status_code == 507
    with monkeypatch.context() as patch:  # where a file waits while it is received
        patch.setattr("starlette.formparsers.SpooledTemporaryFile", raising(FULL))
        assert shelf.post("/api/songs", files=song).status_code == 507
    assert [path.name for path in (tmp_path / "library").iterdir() if store.is_name(path.name)] == [saved["id"]]
    assert shelf.get(url).json() == before


@pytest.mark.parametrize("problem, told", [
    (FULL, "disco"), (subprocess.CalledProcessError(1, ["ffmpeg"], stderr=b"x: No space left on device"), "disco"), (MemoryError(), "memoria"), (RuntimeError("std::bad_alloc"), "memoria"),
    (RuntimeError("Failed to allocate memory for requested buffer of size 1024"), "memoria"), (PermissionError(errno.EACCES, "Permission denied", "song.json"), "antivirus"), (ValueError("x"), None),
])
def test_what_the_person_can_mend(problem, told):
    said = trouble.reason(problem)
    assert told in said if told else said is None
    try:
        raise RuntimeError("the next one") from problem
    except RuntimeError as after:
        assert trouble.reason(after) == said


def test_the_voice_that_cannot_be_heard_says_why(shelf, tune, monkeypatch):
    song = shelf.post("/api/songs", files={"file": ("a.mp3", (tune / "a.mp3").read_bytes())}).json()
    monkeypatch.setattr(melody, "listen", raising(MemoryError()))
    reply = shelf.get(f"/api/songs/{song['id']}/melody")
    assert reply.status_code == 500 and "memoria" in reply.json()["detail"]


def test_the_report_has_the_failure_and_nothing_of_the_person(shelf, tmp_path, monkeypatch):
    home, songs = tmp_path / "library", tmp_path / "Música de Ana"
    trouble._happened.clear()
    assert "No failures" in shelf.get("/api/report").json()["text"]

    def bad(_):
        raise ValueError(f"bad {home / 'x.json'} and {str(Path.home() / 'y')!r}")
    monkeypatch.setattr(store.Store, "list", bad)
    for _ in range(2):
        reply = shelf.get("/api/songs")
        assert reply.status_code == 500 and "Algo falló" in reply.json()["detail"]
    said = shelf.get("/api/report").json()["text"]
    assert "ValueError: bad <songs>/x.json and '~/y'" in said.replace("\\", "/") and "chordmaker/library.py:" in said and ", 2 times" in said
    assert str(tmp_path) not in said and str(Path.home()) not in said.replace("<", "")
    trouble._happened.clear()
    trouble.keep(OSError(f"{songs / 'z'}"))
    assert "OSError: <songs>" in trouble.report(home, songs) and "Ana" not in trouble.report(home, songs)
    trouble._happened.clear()


def test_a_path_of_windows_is_hidden_too():
    from pathlib import PureWindowsPath
    person = PureWindowsPath(r"C:\Users\Ana Paz\AppData\Local\Lunody\library")
    for said in (f"bad {person}\\x", f"bad {str(person)!r}", f"bad {person.as_posix()}", f"bad {str(person).lower()}"):
        assert "ana" not in trouble.clean(said, person, person).lower()


def test_a_full_disk_is_not_taken_for_a_cut_in_the_download(shop, tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "open", raising(FULL))
    with pytest.raises(OSError) as full:
        weights.bring(f"{weights.SITE}/a.onnx", tmp_path / "x.part", 10, lambda got: None)
    assert trouble.no_space(full.value)


def test_a_site_that_cannot_be_reached_is_named(tmp_path, monkeypatch):
    monkeypatch.setattr(weights.urllib.request, "urlopen", raising(weights.urllib.error.URLError("no route")))
    with pytest.raises(weights.NoWeights, match="huggingface.co"):
        weights.bring("https://huggingface.co/x", tmp_path / "x.part", 10, lambda got: None)


def test_the_window_knows_why_the_app_does_not_open(tmp_path, monkeypatch, capsys):
    from chordmaker import __main__ as start
    monkeypatch.setattr(sys, "argv", ["chordmaker", "--window", "--no-browser", "--port", "1"])
    monkeypatch.setattr(window, "own_input", lambda: None)
    monkeypatch.setattr(place, "home", raising(FULL))
    with pytest.raises(SystemExit):
        start.main()
    assert list(json.loads(capsys.readouterr().out)) == ["failed"]
    root = Path(__file__).parent.parent
    assert '"failed"' in (root / "launcher/Server.cs").read_text("utf-8") and '"failed"' in (root / "mac/Server.swift").read_text("utf-8")


def test_the_uninstaller_knows_all_that_comes_with_the_app():
    """Whoever downloads the project has all that git has. What is not in the list would stay in the folder."""
    root = Path(__file__).parent.parent
    if not (root / ".git").exists():
        pytest.skip("only where the code is kept with git")
    comes = {one.split("/")[0] for one in subprocess.run(["git", "ls-files"], cwd=root, capture_output=True, text=True, check=True).stdout.splitlines()}
    listed = re.search(r"Shipped = \[(.*?)\];", (root / "launcher/Uninstaller.cs").read_text("utf-8"))[1]
    assert comes <= set(re.findall(r'"(.*?)"', listed))


def test_reports_go_to_the_repository():
    page = (Path(__file__).parent.parent / "frontend/src/reporting.ts").read_text("utf-8")
    assert f'"https://{REPOSITORY}/issues/new"' in page


def test_onnxruntime_tells_nobody_that_it_is_used(tmp_path):
    """When it may tell, it first leaves a number for this computer in the folders of the person."""
    clean = {name: value for name, value in os.environ.items() if name not in ("ORT_DISABLE_TELEMETRY", "XDG_CACHE_HOME", "XDG_DATA_HOME")}
    subprocess.run([sys.executable, "-c", "from chordmaker import nets; nets.load('beat_this_pieces')"], env=clean | {"HOME": str(tmp_path), "LOCALAPPDATA": str(tmp_path)}, check=True)
    assert not list(tmp_path.iterdir())
