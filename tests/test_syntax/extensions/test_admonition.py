"""
Python Markdown

A Python implementation of John Gruber's Markdown.

Documentation: https://python-markdown.github.io/
GitHub: https://github.com/Python-Markdown/markdown/
PyPI: https://pypi.org/project/Markdown/

Started by Manfred Stienstra (http://www.dwerg.net/).
Maintained for a few years by Yuri Takhteyev (http://www.freewisdom.org).
Currently maintained by Waylan Limberg (https://github.com/waylan),
Dmitry Shachnev (https://github.com/mitya57) and Isaac Muse (https://github.com/facelessuser).

Copyright 2007-2019 The Python Markdown Project (v. 1.7 and later)
Copyright 2004, 2005, 2006 Yuri Takhteyev (v. 0.2-1.6b)
Copyright 2004 Manfred Stienstra (the original version)

License: BSD (see LICENSE.md for details).
"""

from markdown.test_tools import TestCase


class TestAdmonition(TestCase):

    def test_with_lists(self):
        self.assertMarkdownRenders(
            self.dedent(
                '''
                - List

                    !!! note "Admontion"

                        - Paragraph

                            Paragraph
                '''
            ),
            self.dedent(
                '''
                <ul>
                <li>
                <p>List</p>
                <div class="admonition note">
                <p class="admonition-title">Admontion</p>
                <ul>
                <li>
                <p>Paragraph</p>
                <p>Paragraph</p>
                </li>
                </ul>
                </div>
                </li>
                </ul>
                '''
            ),
            extensions=['admonition']
        )

    def test_with_big_lists(self):
        self.assertMarkdownRenders(
            self.dedent(
                '''
                - List

                    !!! note "Admontion"

                        - Paragraph

                            Paragraph

                        - Paragraph

                            paragraph
                '''
            ),
            self.dedent(
                '''
                <ul>
                <li>
                <p>List</p>
                <div class="admonition note">
                <p class="admonition-title">Admontion</p>
                <ul>
                <li>
                <p>Paragraph</p>
                <p>Paragraph</p>
                </li>
                <li>
                <p>Paragraph</p>
                <p>paragraph</p>
                </li>
                </ul>
                </div>
                </li>
                </ul>
                '''
            ),
            extensions=['admonition']
        )

    def test_with_complex_lists(self):
        self.assertMarkdownRenders(
            self.dedent(
                '''
                - List

                    !!! note "Admontion"

                        - Paragraph

                            !!! note "Admontion"

                                1. Paragraph

                                    Paragraph
                '''
            ),
            self.dedent(
                '''
                <ul>
                <li>
                <p>List</p>
                <div class="admonition note">
                <p class="admonition-title">Admontion</p>
                <ul>
                <li>
                <p>Paragraph</p>
                <div class="admonition note">
                <p class="admonition-title">Admontion</p>
                <ol>
                <li>
                <p>Paragraph</p>
                <p>Paragraph</p>
                </li>
                </ol>
                </div>
                </li>
                </ul>
                </div>
                </li>
                </ul>
                '''
            ),
            extensions=['admonition']
        )

    def test_definition_list(self):
        self.assertMarkdownRenders(
            self.dedent(
                '''
                - List

                    !!! note "Admontion"

                        Term

                        :   Definition

                            More text

                        :   Another
                            definition

                            Even more text
                '''
            ),
            self.dedent(
                '''
                <ul>
                <li>
                <p>List</p>
                <div class="admonition note">
                <p class="admonition-title">Admontion</p>
                <dl>
                <dt>Term</dt>
                <dd>
                <p>Definition</p>
                <p>More text</p>
                </dd>
                <dd>
                <p>Another
                definition</p>
                <p>Even more text</p>
                </dd>
                </dl>
                </div>
                </li>
                </ul>
                '''
            ),
            extensions=['admonition', 'def_list']
        )

    def test_with_preceding_text(self):
        self.assertMarkdownRenders(
            self.dedent(
                '''
                foo
                **foo**
                !!! note "Admonition"
                '''
            ),
            self.dedent(
                '''
                <p>foo
                <strong>foo</strong></p>
                <div class="admonition note">
                <p class="admonition-title">Admonition</p>
                </div>
                '''
            ),
            extensions=['admonition']
        )

    def test_admontion_detabbing(self):
        self.assertMarkdownRenders(
            self.dedent(
                '''
                !!! note "Admonition"
                    - Parent 1

                        - Child 1
                        - Child 2
                '''
            ),
            self.dedent(
                '''
                <div class="admonition note">
                <p class="admonition-title">Admonition</p>
                <ul>
                <li>
                <p>Parent 1</p>
                <ul>
                <li>Child 1</li>
                <li>Child 2</li>
                </ul>
                </li>
                </ul>
                </div>
                '''
            ),
            extensions=['admonition']
        )

    def test_admonition_first_indented(self):
        self.assertMarkdownRenders(
            self.dedent(
                '''
                !!! danger "This is not"
                        one long admonition title
                '''
            ),
            self.dedent(
                '''
                <div class="admonition danger">
                <p class="admonition-title">This is not</p>
                <pre><code>one long admonition title
                </code></pre>
                </div>
                '''
            ),
            extensions=['admonition']
        )

    def test_many_lines_in_one_block(self):
        """
        Each header returns the rest of the block to be parsed again, so testing
        the rest of the block for an admonition should not rescan it.
        """
        count = 3000
        self.assertMarkdownRenders(
            '# Header\n' * count,
            '<h1>Header</h1>\n' * (count - 1) + '<h1>Header</h1>',
            extensions=['admonition']
        )

    def test_non_admonition_div_partial_class(self):
        """
        A preceding `<div>` whose class only contains `admonition` as part
        of another class name should not absorb a following indented block.
        """
        self.assertMarkdownRenders(
            self.dedent(
                '''
                <div class="not-admonition" markdown="1">
                hello
                </div>

                    code block
                '''
            ),
            self.dedent(
                '''
                <div class="not-admonition">
                <p>hello</p>
                </div>
                <pre><code>code block
                </code></pre>
                '''
            ),
            extensions=['admonition', 'md_in_html']
        )

    def test_admonition_div_exact_class_token(self):
        """
        A preceding `<div>` that includes `admonition` as a separate class
        token should still accept a following indented block.
        """
        self.assertMarkdownRenders(
            self.dedent(
                '''
                <div class="custom admonition note" markdown="1">
                hello
                </div>

                    continued
                '''
            ),
            self.dedent(
                '''
                <div class="custom admonition note">
                <p>hello</p>
                <p>continued</p>
                </div>
                '''
            ),
            extensions=['admonition', 'md_in_html']
        )

    def test_list_item_with_sublist_and_continuation(self):
        """
        Wrapping a list item's text in `<p>` on a continuation paragraph must
        insert the `<p>` before any existing nested sub-list.
        """
        self.assertMarkdownRenders(
            self.dedent(
                '''
                !!! note
                    - item 1
                        - nested 1

                        continuation
                '''
            ),
            self.dedent(
                '''
                <div class="admonition note">
                <p class="admonition-title">Note</p>
                <ul>
                <li>
                <p>item 1</p>
                <ul>
                <li>nested 1</li>
                </ul>
                <p>continuation</p>
                </li>
                </ul>
                </div>
                '''
            ),
            extensions=['admonition']
        )

    def test_nested_list_item_with_sublist_and_continuation(self):
        self.assertMarkdownRenders(
            self.dedent(
                '''
                !!! note
                    - level 1
                        - level 2
                            - level 3

                            continuation of level 2
                '''
            ),
            self.dedent(
                '''
                <div class="admonition note">
                <p class="admonition-title">Note</p>
                <ul>
                <li>level 1<ul>
                <li>
                <p>level 2</p>
                <ul>
                <li>level 3</li>
                </ul>
                <p>continuation of level 2</p>
                </li>
                </ul>
                </li>
                </ul>
                </div>
                '''
            ),
            extensions=['admonition']
        )
