"""Pruebas locales. Las llamadas a Buffer se simulan siempre."""
from datetime import datetime, date, timedelta, timezone
import shutil
import unittest
from unittest.mock import patch

from actualizar_voz import eligible, replace, refresh
from reto import challenge
from voz_a2 import narrate, parts, VERSION


class A2Tests(unittest.TestCase):
    def setUp(self):
        self.now = datetime.now(timezone.utc)
        self.post = dict(id="test", status="scheduled", text="Reto 015 | Memoria",
                         schedulingType="automatic", externalLink=None,
                         dueAt=(self.now+timedelta(days=1)).isoformat(),
                         assets=[{"type": "video", "source": "primero"}])

    def test_calendar(self):
        samples = {}
        for n in range(366):
            item = challenge(date(2026, 12, 13) + timedelta(days=n))
            samples[parts(item)] = item
        self.assertEqual(len(samples), 7)
        for item in samples.values():
            track, marks = narrate(shutil.which("ffmpeg"), item, 44100, 25, 30)
            self.assertEqual(len(track), 3)
            self.assertEqual(track[2][0], 25)
            self.assertTrue(25 < marks["question"] < marks["comments"] < 30)

    def test_locked(self):
        for changes in (dict(status="draft"), dict(externalLink="enviado"), dict(status="sending"),
                        dict(status="sent"), dict(status="error"), dict(assets=[]),
                        dict(schedulingType="notification"), dict(text="Otro"),
                        dict(dueAt=self.now.isoformat())):
            self.assertFalse(eligible(self.post | changes, "Reto 015 | ", self.now))
        self.assertTrue(eligible(self.post, "Reto 015 | ", self.now))

    @patch("actualizar_voz.get_post")
    @patch("actualizar_voz.buffer.api")
    def test_edit_media_only(self, api, read):
        api.return_value = {"editPost": {"post": {"id": "test"}}}
        read.return_value = self.post | {"assets": [{"type":"video", "source":"segundo"}]}
        replace(self.post, "https://example.org/a2.mp4")
        api.assert_called_once()
        query = api.call_args[0][0]
        self.assertIn("editPost", query)
        self.assertIn("a2.mp4", query)
        for word in ("text:", "dueAt:", "mode:", "schedulingType:", "createPost", "deletePost", "publishPostNow"):
            self.assertNotIn(word, query)
        read.return_value = read.return_value | {"dueAt": self.now.isoformat()}
        with self.assertRaises(RuntimeError):
            replace(self.post, "https://example.org/a2.mp4")

    @patch("actualizar_voz.buffer.matching_posts")
    @patch("actualizar_voz.buffer.api")
    def test_missing_or_duplicate(self, api, matches):
        day = date(2026,12,13)
        data = challenge(day) | dict(voice_version=VERSION, narrated=True, video=f"./videos/reto-{day}.mp4")
        args = ("org", {"service":"instagram","id":"test"},data,"a"*64,"https://example.org")
        for value in ([], [self.post | {"status":"sent"}]):
            matches.return_value=value
            refresh(*args)
        matches.return_value=[self.post,self.post]
        with self.assertRaises(RuntimeError):
            refresh(*args)
        api.assert_not_called()
