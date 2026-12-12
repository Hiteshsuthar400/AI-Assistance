import json
import os
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import URLError

import server


class AssistantServerTests(unittest.TestCase):
    def test_provider_settings_use_openai_compatible_defaults(self):
        with patch.dict(os.environ, {}, clear=True):
            settings = server.provider_settings()
        self.assertEqual(settings["base_url"], "https://api.openai.com/v1")
        self.assertEqual(settings["model"], "gpt-4o-mini")
        self.assertEqual(settings["api_key"], "")

    def test_local_provider_does_not_require_api_key(self):
        with patch.dict(
            os.environ,
            {"AI_BASE_URL": "http://localhost:11434/v1", "AI_MODEL": "llama3"},
            clear=True,
        ), patch.object(server.urllib.request, "urlopen") as urlopen:
            urlopen.return_value.__enter__.return_value.read.return_value = json.dumps(
                {"choices": [{"message": {"content": "Hello"}}]}
            ).encode()
            answer = server._chat_completion(
                [{"role": "user", "content": "Hi"}], "general"
            )
        self.assertEqual(answer, "Hello")
        request = urlopen.call_args.args[0]
        self.assertNotIn("Authorization", request.headers)

    def test_provider_errors_are_reported(self):
        with patch.dict(
            os.environ,
            {
                "AI_BASE_URL": "http://localhost:11434/v1",
                "AI_MODEL": "llama3",
            },
            clear=True,
        ), patch.object(
            server.urllib.request, "urlopen", side_effect=URLError("offline")
        ):
            with self.assertRaisesRegex(RuntimeError, "Could not reach AI provider"):
                server._chat_completion(
                    [{"role": "user", "content": "Hi"}], "general"
                )

    def test_conversation_store_round_trips(self):
        with tempfile.TemporaryDirectory() as temporary:
            with patch.object(server, "DATA_DIR", server.Path(temporary)), patch.object(
                server, "CONVERSATIONS_FILE", server.Path(temporary) / "conversations.json"
            ):
                server._write_store({"example": {"title": "Saved"}})
                self.assertEqual(server._read_store(), {"example": {"title": "Saved"}})


if __name__ == "__main__":
    unittest.main()
