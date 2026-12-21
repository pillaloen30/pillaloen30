import unittest
from datetime import datetime, timezone
from unittest.mock import patch
from buffer_post import caption_for, matching_posts

class CaptionIdentityTests(unittest.TestCase):
    @patch("buffer_post.api")
    def test_existing_and_clean_posts_are_matched_without_partial_matches(self, api):
        item = {"number": 22, "type": "story", "opening": "Las entradas están mezcladas.", "tag": "Pistas"}
        text = caption_for(item)
        self.assertTrue(text.startswith(item["opening"]))
        self.assertNotIn("Reto 022", text)
        url = "https://pillalo.example/videos/reto-2026-12-20.mp4"
        posts = [{"id": "old", "text": "Reto 022 | " + text},
                 {"id": "clean", "text": text.replace("\n\n", " "), "assets": [{"type":"video", "source":url}]},
                 {"id":"previous-day", "text":text, "assets":[{"type":"video", "source":url.replace("12-20", "12-19")}]},
                 {"id": "different", "text": item["opening"] + " otro texto"}]
        api.return_value = {"posts": {"edges": [{"node": post} for post in posts],
                                     "pageInfo": {"hasNextPage": False}}}
        matched = matching_posts("org", "chan", item, datetime.now(timezone.utc), url)
        self.assertEqual(["old", "clean"], [post["id"] for post in matched])
        api.return_value["posts"]["edges"] = [{"node": posts[2]}]
        with self.assertRaises(RuntimeError):
            matching_posts("org", "chan", item, datetime.now(timezone.utc), url)
