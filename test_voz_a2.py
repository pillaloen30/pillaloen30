"""Pruebas locales. Las llamadas a Buffer se simulan siempre."""

from datetime import datetime, date, timedelta, timezone
import shutil
import unittest
from unittest.mock import patch

from actualizar_voz import eligible, replace, refresh
from reto import challenge, legacy_challenge, public_item, COMMENT_PROMPT
from voz_a2 import narrate, parts
from relatos import VERSION, TITULOS, tracks, load, mix, FPS, SR, overlay
from casos import START, CAT, LEVELS, CODES, score, rotations, ABCD, story
import extremo
from buffer_post import caption_for
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory


class A2Tests(unittest.TestCase):
    def setUp(self):
        self.now = datetime.now(timezone.utc)
        self.post = dict(
            id="test",
            status="scheduled",
            text="Reto 015 | Memoria",
            schedulingType="automatic",
            externalLink=None,
            dueAt=(self.now + timedelta(days=1)).isoformat(),
            assets=[{"type": "video", "source": "primero"}],
        )

    def test_calendar(self):
        samples = {}
        for n in range(366):
            item = legacy_challenge(date(2026, 12, 13) + timedelta(days=n))
            samples[parts(item)] = item
        self.assertEqual(len(samples), 7)
        for item in samples.values():
            track, marks = narrate(shutil.which("ffmpeg"), item, 44100, 25, 30)
            self.assertEqual(len(track), 3)
            self.assertEqual(track[2][0], 25)
            self.assertTrue(25 < marks["question"] < marks["comments"] < 30)

    def test_locked(self):
        for changes in (
            dict(status="draft"),
            dict(externalLink="enviado"),
            dict(status="sending"),
            dict(status="sent"),
            dict(status="error"),
            dict(assets=[]),
            dict(schedulingType="notification"),
            dict(text="Otro"),
            dict(dueAt=self.now.isoformat()),
        ):
            self.assertFalse(eligible(self.post | changes, "Reto 015 | ", self.now))
        self.assertTrue(eligible(self.post, "Reto 015 | ", self.now))

    @patch("actualizar_voz.get_post")
    @patch("actualizar_voz.buffer.api")
    def test_edit_media_only(self, api, read):
        api.return_value = {"editPost": {"post": {"id": "test"}}}
        read.return_value = self.post | {"assets": [{"type": "video", "source": "segundo"}]}
        replace(self.post, "https://example.org/a2.mp4")
        api.assert_called_once()
        query = api.call_args[0][0]
        self.assertIn("editPost", query)
        self.assertIn("a2.mp4", query)
        for word in (
            "text:",
            "dueAt:",
            "mode:",
            "schedulingType:",
            "createPost",
            "deletePost",
            "publishPostNow",
        ):
            self.assertNotIn(word, query)
        read.return_value = read.return_value | {"dueAt": self.now.isoformat()}
        with self.assertRaises(RuntimeError):
            replace(self.post, "https://example.org/a2.mp4")

    @patch("actualizar_voz.buffer.matching_posts")
    @patch("actualizar_voz.buffer.api")
    def test_missing_or_duplicate(self, api, matches):
        day = date(2026, 12, 13)
        data = public_item(challenge(day)) | dict(
            voice_version=VERSION, narrated=True, video=f"./videos/reto-{day}.mp4"
        )
        args = ("org", {"service": "instagram", "id": "test"}, data, "a" * 64, "https://example.org")
        for value in ([], [self.post | {"status": "sent"}]):
            matches.return_value = value
            refresh(*args)
        matches.return_value = [self.post, self.post]
        with self.assertRaises(RuntimeError):
            refresh(*args)
        api.assert_not_called()

    @patch("actualizar_voz.get_post")
    @patch("actualizar_voz.buffer.api")
    def test_story_edit(self, api, read):
        caption = caption_for(challenge(START))
        api.return_value = {"editPost": {"post": {"id": "test"}}}
        read.return_value = self.post | dict(text=caption, assets=[dict(type="video", source="nuevo")])
        replace(self.post, "https://example.org/historia.mp4", caption)
        request = api.call_args[0][0]
        self.assertIn("editPost", request)
        self.assertIn(json.dumps(caption, ensure_ascii=False), request)
        for word in ("dueAt:", "mode:", "schedulingType:", "createPost", "deletePost", "publishPostNow"):
            self.assertNotIn(word, request)
        read.return_value["text"] = "Reto equivocado"
        with self.assertRaises(RuntimeError):
            replace(self.post, "https://example.org/historia.mp4", caption)

    def test_variety(self):
        seen = set()
        for block in range(20):
            # Probar el catálogo original completo aunque las fechas futuras
            # pasen al generador extremo.
            entries = []
            for i in range(20):
                day = START + timedelta(days=i + block * 20)
                entries.append(dict(story(day), number=(day-date(2026,11,29)).days+1))
            self.assertEqual(set(CAT), {q["scene"] for q in entries})
            self.assertEqual(Counter(q["difficulty"] for q in entries), dict(zip(LEVELS, [2, 5, 9, 4])))
            self.assertFalse(any(q["show_solution"] for q in entries))
            for q in entries:
                self.assertEqual(json.loads(json.dumps(q)), q)
                self.assertTrue(q["solution"])
                self.assertFalse(caption_for(q).startswith(f"Reto {q['number']:03d} | "))
                self.assertIn(q["opening"], caption_for(q))
                self.assertTrue(not q["choices"] or q["choices"].count(q["solution"]) == 1)
                board = (q["scene"], json.dumps(q["board"], sort_keys=True))
                self.assertNotIn(board, seen)
                seen.add(board)
                if q["scene"] == "caja":
                    clues = q["board"]["clues"]
                    self.assertEqual(
                        [q["solution"]],
                        [s for s in CODES if all(score(s, g) == (a, b) for g, a, b in clues)],
                    )
                if q["scene"] == "astro":
                    ref = q["board"]["ref"]
                    forms = q["board"]["forms"]
                    self.assertEqual(4, len(set(map(str, forms))))
                    for points in [ref] + forms:
                        self.assertEqual(8, len(set(map(tuple, points))))
                    self.assertEqual(
                        [q["solution"]],
                        [ABCD[i] for i, f in enumerate(forms) if f in list(rotations(ref))],
                    )

    def test_montage(self):
        from escenas import base

        for key in list(TITULOS) + ["fin1", "fin2", "fin3", "fin4"]:
            self.assertGreater(len(load(key)), SR * 2.5)
        with TemporaryDirectory() as tmp:
            for i in range(31):
                item = challenge(START + timedelta(days=i))
                key, ending = tracks(item)
                with self.subTest(key=key):
                    board = base(item)
                    a, b = load(key), load(ending)
                    start, stop, total = mix(item, a, b, Path(tmp) / "test.wav")
                    self.assertGreater(start / FPS, len(a) / SR)
                    self.assertEqual(stop - start, 30 * FPS)
                    self.assertGreater((total - stop) / FPS, len(b) / SR)
                    self.assertEqual(ending, "comentarios")
                    with patch("escenas.Stage.txt") as txt:
                        stale = item | {"show_solution": True, "solution":"SPOILER", "explanation":"SPOILER"}
                        overlay(board.copy(), stale, key, total-1, start, stop, a)
                        lines = [call.args[2] for call in txt.call_args_list]
                        self.assertIn(COMMENT_PROMPT, lines)
                        self.assertFalse(any("SPOILER" in str(line) for line in lines))
                    for frame in (0, start - 1, start, stop - 1, stop, total - 1):
                        self.assertEqual(
                            overlay(board.copy(), item, key, frame, start, stop, a).size, (720, 1280)
                        )


class ExtremeTests(unittest.TestCase):
    def test_cutover_and_rotation(self):
        for day, scene, solution in [(1,"espejo","9:55"), (2,"caja","023")]:
            old = challenge(date(2027,1,day))
            self.assertNotIn("extreme", old)
            self.assertEqual((old["scene"],old["solution"]), (scene,solution))
        seen = set()
        for block in range(3):
            batch = [challenge(extremo.START + timedelta(days=10*block+i)) for i in range(10)]
            self.assertEqual({q["scene"] for q in batch},set(extremo.CATALOG))
            self.assertFalse(any(q["show_solution"] for q in batch))
            for q in batch:
                self.assertEqual(q["difficulty"],"EXTREMO")
                self.assertIn(COMMENT_PROMPT, caption_for(public_item(q)))
                self.assertFalse({"solution","explanation","board","answer"} & public_item(q).keys())
                self.assertEqual(tracks(q)[1], "comentarios")
                self.assertEqual(q,json.loads(json.dumps(q)))
                self.assertTrue(q["solution"])
                self.assertTrue(not q["choices"] or q["choices"].count(q["solution"]) == 1)
                self.assertFalse(caption_for(q).startswith("Reto "))
                board = json.dumps(q["board"],sort_keys=True)
                self.assertNotIn(board,seen)
                seen.add(board)

    def test_cinema_from_visible_text(self):
        from itertools import permutations
        item = challenge(extremo.START)
        board = item["board"]
        orders = list(permutations(board["names"]))

        def fits(order,rule):
            words = rule.split()
            if "entre" in words:
                return abs(order.index(words[2])-order.index(words[4])) == int(words[0])+1
            gap = order.index(words[-1])-order.index(words[0])
            return abs(gap)==1 if "junto" in words else gap>0

        sets = [{p for p in orders if fits(p,rule)} for rule in board["rows"]]
        (only_order,) = set.intersection(*sets)
        self.assertEqual(only_order[board["seat"]],item["solution"])
        for i in range(6):
            remaining = set.intersection(*(sets[:i]+sets[i+1:]))
            self.assertGreater(len({p[board["seat"]] for p in remaining}),1)

    def test_five_digits(self):
        item = challenge(extremo.START+timedelta(days=2))
        clues = item["board"]["clues"]
        self.assertEqual(len(extremo.codes()),30240)
        candidates = [s for s,_ in extremo.codes()]
        valid = [{s for s in candidates if score(s,guess)==(hits,exact)}
                 for guess,hits,exact in clues]
        self.assertEqual(set.intersection(*valid),{item["solution"]})
        for i in range(5):
            self.assertGreaterEqual(len(set.intersection(*(valid[:i]+valid[i+1:]))),3)

    def test_spatial(self):
        from random import Random
        for n in range(20):
            stars,answer,_ = extremo.stars(Random(n))
            rotations = [extremo.spin(stars["ref"],i) for i in range(12)]
            self.assertEqual([ABCD[j] for j,f in enumerate(stars["forms"]) if f in rotations],[answer])
            cube,answer,_ = extremo.cube(Random(n))
            views = list(extremo.views(cube["arrows"]))
            self.assertEqual(len(views),24)
            self.assertEqual([ABCD[j] for j,f in enumerate(cube["forms"]) if f in views],[answer])

    def test_piles(self):
        for p in extremo.pile_bank():
            self.assertEqual(len(extremo.moves(p,0)),1)
        self.assertFalse(extremo.moves([0,0,1],1))
        self.assertEqual(extremo.moves([0,0,2],0),[(2,1)])
