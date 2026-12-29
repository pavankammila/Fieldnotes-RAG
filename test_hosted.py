import os
import unittest
from unittest.mock import patch

import httpx

import app


@unittest.skipIf(app.local, "Hosted mode only")
class HostedTests(unittest.TestCase):
    question = app.Query(question=app.QUESTION, compare=True)

    @patch.dict(os.environ, GROQ_API_KEY="")
    @patch("app.httpx.post")
    def test_search_only(self, post):
        result = app.ask(self.question)
        post.assert_not_called()
        self.assertIsNone(result["answer"])
        self.assertEqual(result["sources"][0]["id"], "guide-01")
        self.assertIn("GROQ_API_KEY", result["warning"])

    @patch.dict(os.environ, GROQ_API_KEY="test-only")
    @patch("app.httpx.post")
    def test_compare(self, post):
        post.return_value = httpx.Response(
            200, request=httpx.Request("POST", "https://example.org"),
            json={"choices": [{"message": {"content": "test response"}}]},
        )
        result = app.ask(self.question)
        self.assertIsNone(result["warning"])
        grounded, plain = (call.kwargs["json"] for call in post.call_args_list)
        self.assertEqual(grounded["model"], plain["model"])
        for hit in result["sources"]:
            self.assertIn(hit["text"], grounded["messages"][1]["content"])
        self.assertNotIn("MOSS-7319", str(plain))
        self.assertEqual(result["baseline"], "test response")

    @patch.dict(os.environ, GROQ_API_KEY="test-only")
    @patch("app.httpx.post", return_value=httpx.Response(429))
    def test_rate_limit(self, post):
        result = app.ask(self.question)
        self.assertIn("rate limit", result["warning"])
        self.assertEqual(len(result["sources"]), 3)
        self.assertIsNone(result["answer"])
