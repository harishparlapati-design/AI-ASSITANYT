"""Verify a GitHub link shared in normal chat reaches the answer task context."""
import os
import sys
import unittest
from unittest import mock
from contextlib import ExitStack

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from harry_core import brain as brain_module

class _Conversation:
    def __init__(self):
        self.items = []
    def add(self, role, text, meta=None):
        self.items.append((role, text, meta or {}))

class _Memory:
    def __init__(self):
        self.conversation = _Conversation()

class _Engine:
    def __init__(self):
        self.created_title = None
    def create_task(self, title, **kwargs):
        self.created_title = title
        return {"id": "chat-learning-test"}
    def run_task(self, task_id, on_delta=None):
        return {"status": "COMPLETED", "answer": "Repository summary from its files."}

class ChatGitHubLearningTests(unittest.TestCase):
    def test_github_link_context_is_added_to_the_normal_chat_task(self):
        memory = _Memory()
        engine = _Engine()
        context = "[REPOSITORY CONTENT] documented feature: safe file indexing"
        understanding = {"intent": "QUESTION", "human": {}}
        with ExitStack() as stack:
            stack.enter_context(mock.patch.object(brain_module, "get_memory", return_value=memory))
            stack.enter_context(mock.patch.object(brain_module, "get_speaker", return_value=mock.Mock()))
            stack.enter_context(mock.patch.object(brain_module, "get_engine", return_value=engine))
            stack.enter_context(mock.patch("harry_core.intelligence.understand", return_value=understanding))
            stack.enter_context(mock.patch("harry_core.intelligence.route", return_value={"why": "test"}))
            stack.enter_context(mock.patch("harry_core.intelligence.start_run", return_value=None))
            stack.enter_context(mock.patch("harry_core.intelligence.instructions", return_value=""))
            stack.enter_context(mock.patch("harry_core.intelligence.plan_contract", return_value={}))
            stack.enter_context(mock.patch("harry_core.communication.shape_answer", side_effect=lambda answer, *_: answer))
            stack.enter_context(mock.patch("harry_core.admin_commands.handle", return_value=None))
            ingest = stack.enter_context(mock.patch(
                "harry_core.learning_hub.ingest_chat_github_link",
                return_value={"ok": True, "context": context}))
            brain = brain_module.Brain()
            brain.say = lambda *args, **kwargs: None
            answer = brain.handle_input(
                "Please explain this repository https://github.com/octocat/Hello-World",
                source="ui")
        ingest.assert_called_once()
        self.assertIn("https://github.com/octocat/Hello-World", ingest.call_args.args[0])
        self.assertIn(context, engine.created_title)
        self.assertEqual(answer, "Repository summary from its files.")
if __name__ == "__main__":
    unittest.main()