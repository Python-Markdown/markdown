# Fenced Code Extension for Python Markdown
# =========================================

# This extension adds Fenced Code Blocks to Python-Markdown.

# See https://Python-Markdown.github.io/extensions/fenced_code_blocks
# for documentation.

# Original code Copyright 2007-2008 [Waylan Limberg](https://github.com/waylan).

# All changes Copyright 2008-2014 The Python Markdown Project

# License: [BSD](https://opensource.org/licenses/bsd-license.php)

"""
This extension adds Fenced Code Blocks to Python-Markdown.

See the [documentation](https://Python-Markdown.github.io/extensions/fenced_code_blocks)
for details.
"""

from __future__ import annotations

from bisect import bisect_right
from textwrap import dedent
from . import Extension
from ..preprocessors import Preprocessor
from .codehilite import CodeHilite, CodeHiliteExtension, parse_hl_lines
from .attr_list import get_attrs_and_remainder, sanitize_name, AttrListExtension
from ..util import parseBoolValue
from ..serializers import _escape_attrib_html, BOOLEAN_ATTRIBUTES
import re
from typing import TYPE_CHECKING, Any, Iterable

if TYPE_CHECKING:  # pragma: no cover
    from markdown import Markdown


class FencedCodeExtension(Extension):
    def __init__(self, **kwargs):
        self.config = {
            'lang_prefix': ['language-', 'Prefix prepended to the language. Default: "language-"']
        }
        """ Default configuration options. """
        super().__init__(**kwargs)

    def extendMarkdown(self, md):
        """
        Register the processor.

        | Class Instance                                                              | Registry                                                         | Name   | Priority |
        | --------------------------------------------------------------------------- | ---------------------------------------------------------------- | ------ | :------: |
        | [`FencedBlockPreprocessor`][markdown.extensions.fenced_code.FencedBlockPreprocessor] | [`blockprocessors`][markdown.blockprocessors.build_block_parser] | `fenced_code_block` | `25` |

        """
        # flake8: noqa: E501 50-52
        md.registerExtension(self)

        md.preprocessors.register(FencedBlockPreprocessor(md, self.getConfigs()), 'fenced_code_block', 25)


class FencedBlockPreprocessor(Preprocessor):
    """ Find and extract fenced code blocks. """

    FENCED_BLOCK_RE = re.compile(
        dedent(r'''
            (?P<fence>^(?:~{3,}+|`{3,}+))[ ]*+                       # opening fence
            ((\{(?P<attrs>[^\n]*)\})|                                # (optional {attrs} or
            (\.?(?P<lang>[\w#.+-]*+)[ ]*+)?                          # optional (.)lang
            (hl_lines=(?P<quot>"|')(?P<hl_lines>[^\n]*?)(?P=quot)[ ]*+)?) # optional hl_lines)
            \n                                                       # newline (end of opening fence)
            (?P<code>.*?)(?<=\n)                                     # the code block
            (?P=fence)[ ]*$                                          # closing fence
        '''),
        re.MULTILINE | re.DOTALL | re.VERBOSE
    )
    OPENING_FENCE_RE = re.compile(
        dedent(r'''
            ^(?P<fence>~{3,}+|`{3,}+)[ ]*+                           # opening fence
            (?:
                \{(?P<attrs>[^\n]*)\}|                               # optional {attrs} or
                (?:\.?(?P<lang>[\w#.+-]*+)[ ]*+)?                    # optional (.)lang
                (?:hl_lines=(?P<quot>"|')(?P<hl_lines>[^\n]*?)(?P=quot)[ ]*+)? # optional hl_lines
            )$
        '''),
        re.VERBOSE
    )

    def __init__(self, md: Markdown, config: dict[str, Any]):
        super().__init__(md)
        self.config = config
        self.checked_for_deps = False
        self.codehilite_conf: dict[str, Any] = {}
        self.use_attr_list = False
        # List of options to convert to boolean values
        self.bool_options = [
            'linenums',
            'guess_lang',
            'noclasses',
            'use_pygments'
        ]

    def run(self, lines: list[str]) -> list[str]:
        """ Match and store Fenced Code Blocks in the `HtmlStash`. """

        # Check for dependent extensions
        if not self.checked_for_deps:
            for ext in self.md.registeredExtensions:
                if isinstance(ext, CodeHiliteExtension):
                    self.codehilite_conf = ext.getConfigs()
                if isinstance(ext, AttrListExtension):
                    self.use_attr_list = True

            self.checked_for_deps = True

        if self.FENCED_BLOCK_RE is FencedBlockPreprocessor.FENCED_BLOCK_RE:
            return self._run_indexed(lines)

        text = "\n".join(lines)
        # Collect the output in pieces, as rebuilding the full text after each block is quadratic.
        pieces: list[str] = []
        last = 0
        index = 0
        while 1:
            m = self.FENCED_BLOCK_RE.search(text, index)
            if m:
                parsed = self._parse_opening_fence(m)
                if parsed is None:  # Invalid `{attrs}` syntax (unmatched curly braces).
                    index = m.end('attrs')  # Explicitly skip over this, to prevent an infinite loop.
                    continue
                code = self._render_code_block(*parsed, m.group('code'))
                placeholder = self.md.htmlStash.store(code)
                pieces.append(f'{text[last:m.start()]}\n{placeholder}\n')
                # Continue from after the replaced text in the next iteration.
                index = last = m.end()
            else:
                break
        pieces.append(text[last:])
        return "".join(pieces).split("\n")

    def _run_indexed(self, lines: list[str]) -> list[str]:
        """ Match fenced code blocks in linear time using indexed closing fences. """
        lines = "\n".join(lines).split("\n")

        closing_fences: dict[str, list[int]] = {}
        for idx, line in enumerate(lines):
            if len(line) >= 3 and line[0] in ('`', '~'):
                stripped = line.rstrip(' ')
                if len(stripped) >= 3 and not stripped.strip(stripped[0]):
                    closing_fences.setdefault(stripped, []).append(idx)

        if not closing_fences:
            return lines

        output: list[str] = []
        i = 0
        num_lines = len(lines)
        while i < num_lines:
            line = lines[i]
            if len(line) >= 3 and line[0] in ('`', '~'):
                m = self.OPENING_FENCE_RE.match(line)
                if m:
                    positions = closing_fences.get(m.group('fence'))
                    if positions:
                        pos_idx = bisect_right(positions, i)
                        if pos_idx < len(positions):
                            parsed = self._parse_opening_fence(m)
                            if parsed is not None:
                                close_idx = positions[pos_idx]
                                code_str = "\n".join(lines[i + 1:close_idx]) + "\n" if close_idx > i + 1 else ""
                                code = self._render_code_block(*parsed, code_str)
                                placeholder = self.md.htmlStash.store(code)
                                output.extend(("", placeholder, ""))
                                i = close_idx + 1
                                continue
            output.append(line)
            i += 1
        return output

    def _parse_opening_fence(
        self, m: re.Match[str]
    ) -> tuple[str | None, str, list[str], dict[str, Any]] | None:
        """ Parse opening fence metadata, or return `None` if `{attrs}` has unmatched braces. """
        lang, id, classes, config = None, '', [], {}
        if m.group('attrs'):
            attrs, remainder = get_attrs_and_remainder(m.group('attrs'))
            if remainder:  # Does not have correctly matching curly braces, so the syntax is invalid.
                return None
            id, classes, config = self.handle_attrs(attrs)
            if len(classes):
                lang = classes.pop(0)
        else:
            if m.group('lang'):
                lang = m.group('lang')
            if m.group('hl_lines'):
                # Support `hl_lines` outside of `attrs` for backward-compatibility
                config['hl_lines'] = parse_hl_lines(m.group('hl_lines'))
        return lang, id, classes, config

    def _render_code_block(
        self,
        lang: str | None,
        id: str,
        classes: list[str],
        config: dict[str, Any],
        code_str: str,
    ) -> str:
        """ Format a parsed fenced code block as HTML. """
        # If `config` is not empty, then the `codehighlite` extension
        # is enabled, so we call it to highlight the code
        if self.codehilite_conf and self.codehilite_conf['use_pygments'] and config.get('use_pygments', True):
            local_config = self.codehilite_conf.copy()
            local_config.update(config)
            # Combine classes with `cssclass`. Ensure `cssclass` is at end
            # as Pygments appends a suffix under certain circumstances.
            # Ignore ID as Pygments does not offer an option to set it.
            if classes:
                local_config['css_class'] = '{} {}'.format(
                    ' '.join(classes),
                    local_config['css_class']
                )
            highliter = CodeHilite(
                code_str,
                lang=lang,
                style=local_config.pop('pygments_style', 'default'),
                **local_config
            )

            return highliter.hilite(shebang=False)

        id_attr = lang_attr = class_attr = kv_pairs = ''
        if lang:
            prefix = self.config.get('lang_prefix', 'language-')
            lang_attr = f' class="{prefix}{_escape_attrib_html(lang)}"'
        if classes:
            class_attr = f' class="{_escape_attrib_html(" ".join(classes))}"'
        if id:
            id_attr = f' id="{_escape_attrib_html(id)}"'
        if self.use_attr_list and config and not config.get('use_pygments', False):
            # Only assign key/value pairs to code element if `attr_list` extension is enabled, key/value
            # pairs were defined on the code block, and the `use_pygments` key was not set to `True`. The
            # `use_pygments` key could be either set to `False` or not defined. It is omitted from output.
            kv_pairs = ''.join(
                self._format_attr(k, v)
                for k, v in config.items() if k != 'use_pygments'
            )
        code = self._escape(code_str)
        return f'<pre{id_attr}{class_attr}><code{lang_attr}{kv_pairs}>{code}</code></pre>'

    def _format_attr(self, key: str, value: Any) -> str:
        """ Serialize a key/value pair for the `code` element as the serializer would. """
        key = sanitize_name(key)
        if value is None:
            return f' {key}'
        if value is True:
            if self.md.output_format == 'html' and key in BOOLEAN_ATTRIBUTES['html']:
                return f' {key}'
            return f' {key}="{key}"'
        if value is False:
            return ''
        return f' {key}="{_escape_attrib_html(value)}"'

    def handle_attrs(
        self, attrs: Iterable[tuple[str, str | None]]
    ) -> tuple[str, list[str], dict[str, Any]]:
        """ Return tuple: `(id, [list, of, classes], {configs})` """
        id = ''
        classes = []
        configs = {}
        for k, v in attrs:
            if v is None:
                # A valueless attribute is a flag: preserve the
                # historic behavior of using the key as its own value.
                v = k
            if k == 'id':
                id = v
            elif k == '.':
                classes.append(v)
            elif k == 'hl_lines':
                configs[k] = parse_hl_lines(v)
            elif k in self.bool_options:
                configs[k] = parseBoolValue(v, fail_on_errors=False, preserve_none=True)
            else:
                configs[k] = v
        return id, classes, configs

    def _escape(self, txt: str) -> str:
        """ basic html escaping """
        txt = txt.replace('&', '&amp;')
        txt = txt.replace('<', '&lt;')
        txt = txt.replace('>', '&gt;')
        txt = txt.replace('"', '&quot;')
        return txt


def makeExtension(**kwargs):  # pragma: no cover
    return FencedCodeExtension(**kwargs)
