from markdown import Markdown
from markdown.test_tools import TestCase


class TestExtensionLogging(TestCase):
    def test_loading_extension_does_not_log_success_messages(self):
        with self.assertNoLogs("MARKDOWN", level="DEBUG"):
            Markdown(extensions=["toc"])
