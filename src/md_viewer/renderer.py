"""Markdown -> HTML. Pure functions, no Qt, so it stays trivially testable."""
import re

import markdown
from pygments.formatters import HtmlFormatter

_EXTENSIONS = ["extra", "sane_lists", "toc", "codehilite"]
_EXTENSION_CONFIG = {"codehilite": {"guess_lang": False, "css_class": "codehilite"}}
_TASK_OPEN = re.compile(r"<li>\[ \]")
_TASK_DONE = re.compile(r"<li>\[[xX]\]")


def render_markdown(text: str) -> str:
    body = markdown.markdown(text, extensions=_EXTENSIONS, extension_configs=_EXTENSION_CONFIG)
    body = _TASK_OPEN.sub("<li class='task'><input type='checkbox' disabled> ", body)
    return _TASK_DONE.sub("<li class='task'><input type='checkbox' checked disabled> ", body)


def code_css() -> str:
    return HtmlFormatter(style="github-dark").get_style_defs(".codehilite")
