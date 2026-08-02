from unittest.mock import MagicMock
from django.test import TestCase

from waggylabs.blocks.accordion import AccordionBlock
from waggylabs.blocks.base_body import BaseBodyBlock
from waggylabs.blocks.blockquote import BlockQuoteBlock
from waggylabs.blocks.code import CodeBlock
from waggylabs.blocks.collapse import CollapseBlock
from waggylabs.blocks.icon import IconBlock
from waggylabs.blocks.markdown import MarkdownBlock
from waggylabs.models.site_page import SitePage


class BlocksTests(TestCase):
    def test_markdown_block_get_searchable_content(self):
        """MarkdownBlock returns text list for non-empty content and empty list for empty content."""
        block = MarkdownBlock()
        self.assertEqual(block.get_searchable_content("Hello Markdown World"), ["Hello Markdown World"])
        self.assertEqual(block.get_searchable_content(""), [])
        self.assertEqual(block.get_searchable_content(None), [])

    def test_markdown_block_render_basic_without_page(self):
        """MarkdownBlock.render_basic converts markdown string into HTML."""
        block = MarkdownBlock()
        html = block.render_basic("**Hello** World", context={})
        self.assertIn("<strong>Hello</strong> World", html)

    def test_markdown_block_render_basic_with_page(self):
        """MarkdownBlock.render_basic rewrites label references with page pk when page is in context."""
        block = MarkdownBlock()
        mock_page = MagicMock()
        mock_page.pk = 100
        html = block.render_basic(r"\ref{fig1}", context={'page': mock_page})
        self.assertIn(r"\ref{fig1-100}", html)

    def test_blockquote_block(self):
        """BlockQuoteBlock initializes child fields correctly."""
        block = BlockQuoteBlock()
        self.assertIn('quote', block.child_blocks)
        self.assertIn('author', block.child_blocks)
        self.assertIn('source', block.child_blocks)

    def test_code_block(self):
        """CodeBlock initializes language choice and text block correctly."""
        block = CodeBlock()
        self.assertIn('mode', block.child_blocks)
        self.assertIn('code', block.child_blocks)

    def test_icon_block(self):
        """IconBlock initializes widget field with placeholder."""
        block = IconBlock()
        field = block.field
        self.assertEqual(field.widget.attrs['placeholder'], 'Icon - start typing')

    def test_base_body_block_blocks_by_types(self):
        """BaseBodyBlock.blocks_by_types filters StreamField blocks by type."""
        site_page = SitePage(
            title="Sample Page",
            slug="sample-page",
            body=[
                ('text', 'Paragraph text'),
                ('blockquote', {'quote': 'Famous quote', 'author': 'Author'}),
            ]
        )
        text_blocks = BaseBodyBlock.blocks_by_types(site_page.body, ['text'])
        self.assertEqual(len(text_blocks), 1)
        self.assertEqual(text_blocks[0].block_type, 'text')

    def test_nested_accordion_blocks_by_types(self):
        """BaseBodyBlock.blocks_by_types recursively collects specified block types nested in accordion blocks."""
        site_page = SitePage(
            title="Accordion Page",
            slug="accordion-page",
            body=[
                ('accordion', {
                    'style': 'collapsible',
                    'items': [
                        {
                            'heading': 'Section 1',
                            'body': [('citation', {'citation': 'Nested Citation', 'link': 'https://example.com'})]
                        }
                    ]
                })
            ]
        )
        citations = BaseBodyBlock.blocks_by_types(site_page.body, ['citation'])
        self.assertEqual(len(citations), 1)
        self.assertEqual(citations[0].block_type, 'citation')

    def test_nested_collapse_blocks_by_types(self):
        """BaseBodyBlock.blocks_by_types recursively collects specified block types nested in collapse blocks."""
        site_page = SitePage(
            title="Collapse Page",
            slug="collapse-page",
            body=[
                ('collapse', {
                    'text': 'Spoiler',
                    'body': [('document', {'document': None})]
                })
            ]
        )
        docs = BaseBodyBlock.blocks_by_types(site_page.body, ['document'])
        self.assertEqual(len(docs), 1)
        self.assertEqual(docs[0].block_type, 'document')

    def test_nested_columns_blocks_by_types(self):
        """ColumnsBlock.blocks_by_types recursively collects specified block types nested in columns."""
        from waggylabs.blocks.columns import ColumnsBlock

        site_page = SitePage(
            title="Columns Page",
            slug="columns-page",
            body=[
                ('columns', {
                    'items': [
                        {
                            'vertical_align': 'align-self-start',
                            'body': [('citation', {'citation': 'Column Citation', 'link': 'https://example.com'})]
                        }
                    ]
                })
            ]
        )
        column_block = site_page.body[0]
        citations = ColumnsBlock.blocks_by_types(column_block, ['citation'])
        self.assertEqual(len(citations), 1)
        self.assertEqual(citations[0].block_type, 'citation')
