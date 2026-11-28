from unittest.mock import MagicMock
from django.test import RequestFactory, TestCase

from wagtail.models import Page, Site

from waggylabs.blocks.accordion import AccordionBlock
from waggylabs.blocks.base_body import BaseBodyBlock
from waggylabs.blocks.blockquote import BlockQuoteBlock
from waggylabs.blocks.citation import CitationBlock
from waggylabs.blocks.code import CodeBlock
from waggylabs.blocks.collapse import CollapseBlock
from waggylabs.blocks.equation import EquationBlock
from waggylabs.blocks.icon import IconBlock
from waggylabs.blocks.markdown import MarkdownBlock
from waggylabs.blocks.post_archive import PostArchiveItemBlock
from waggylabs.blocks.post_category_list import PostCategoryListItemBlock
from waggylabs.blocks.post_highlights import PostHighlightsItemBlock
from waggylabs.blocks.post_tag_list import PostTagListItemBlock
from waggylabs.models.post_category import PostCategory, PostPagePostCategory
from waggylabs.models.post_list_page import PostListPage
from waggylabs.models.post_page import PostPage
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

    def test_citation_block_placeholders(self):
        """CitationBlock configures expected child blocks and placeholders."""
        block = CitationBlock()
        self.assertIn('citation', block.child_blocks)
        self.assertIn('link', block.child_blocks)
        self.assertIn('label', block.child_blocks)
        self.assertIn('Author A', block.child_blocks['citation'].field.widget.attrs['placeholder'])
        self.assertEqual(block.child_blocks['link'].field.widget.attrs['placeholder'], 'https://example.com')

    def test_equation_block_render_normal_and_sidebar(self):
        """EquationBlock appends page pk to label in normal mode and strips label/adds * in sidebar mode."""
        block = EquationBlock()
        mock_page = MagicMock()
        mock_page.pk = 42

        value = {
            'equation': r'\begin{equation}E = mc^2\end{equation}',
            'caption': 'Mass-energy equivalence',
            'label': 'eq:emc2',
        }
        block.render(dict(value), context={'page': mock_page})
        # Re-run on fresh dict to inspect mutated value passed to template
        normal_val = dict(value)
        block.render(normal_val, context={'page': mock_page})
        self.assertIn(r'\label{eq:emc2-42}', normal_val['equation'])
        self.assertIn(r'\begin{equation}', normal_val['equation'])

        sidebar_val = dict(value)
        block.render(sidebar_val, context={'page': mock_page, 'sidebar': True})
        self.assertNotIn(r'\label{', sidebar_val['equation'])
        self.assertIn(r'\begin{equation*}', sidebar_val['equation'])
        self.assertIn(r'\end{equation*}', sidebar_val['equation'])

    def test_equation_block_wraps_plain_equation_without_begin(self):
        """EquationBlock strips surrounding $ and wraps plain equations in equation environment."""
        block = EquationBlock()
        mock_page = MagicMock()
        mock_page.pk = 7
        value = {'equation': '$a^2 + b^2 = c^2$', 'caption': '', 'label': 'eq:pyth'}
        block.render(value, context={'page': mock_page})
        self.assertNotIn('$', value['equation'])
        self.assertIn(r'\begin{equation}', value['equation'])
        self.assertIn(r'\label{eq:pyth-7}', value['equation'])
        self.assertIn(r'\end{equation}', value['equation'])


class ListingBlocksTests(TestCase):
    def setUp(self):
        self.root_page = Page.get_first_root_node()
        site = Site.objects.first()
        if site:
            site.root_page = self.root_page
            site.save()
        else:
            Site.objects.create(
                hostname='testserver',
                port=80,
                root_page=self.root_page,
                is_default_site=True,
            )
        self.factory = RequestFactory()
        self.request = self.factory.get('/')

        self.post_list_page = PostListPage(title="Science Blog", slug="science-blog")
        self.root_page.add_child(instance=self.post_list_page)
        self.post_list_page.save_revision().publish()

        self.post1 = PostPage(title="Alpha Post", slug="alpha-post")
        self.post_list_page.add_child(instance=self.post1)
        self.post1.tags.add("physics", "quantum")
        self.post1.save_revision().publish()

        self.post2 = PostPage(title="Beta Post", slug="beta-post")
        self.post_list_page.add_child(instance=self.post2)
        self.post2.tags.add("physics")
        self.post2.save_revision().publish()

        self.cat = PostCategory.objects.create(name="Optics", slug="optics")
        PostPagePostCategory.objects.create(post_page=self.post1, post_category=self.cat)

    def test_post_archive_item_block_render(self):
        """PostArchiveItemBlock populates archive dates from context PostListPage."""
        block = PostArchiveItemBlock()
        value = {
            'post_list_page': None,
            'list_style': '',
            'archives_number': 0,
            'list_item_style': '',
            'text_wrap': '',
            'archive_period': 'month',
            'order_by': 'DESC',
            'more_archive_text': '',
        }
        block.render(value, context={'page': self.post_list_page, 'request': self.request})
        self.assertEqual(value['post_list_page'], self.post_list_page)
        self.assertGreaterEqual(len(list(value['archives'])), 1)

    def test_post_highlights_item_block_render(self):
        """PostHighlightsItemBlock orders and limits live posts."""
        block = PostHighlightsItemBlock()
        value = {
            'post_list_page': self.post_list_page,
            'posts_style': '',
            'posts_number': 1,
            'post_style': '',
            'text_wrap': '',
            'order_by': 'title',
        }
        block.render(value, context={'page': self.post_list_page, 'request': self.request})
        posts = list(value['posts'])
        self.assertEqual(len(posts), 1)
        self.assertEqual(posts[0].pk, self.post1.pk)

    def test_post_category_list_item_block_render(self):
        """PostCategoryListItemBlock queries categories with post count badges."""
        block = PostCategoryListItemBlock()
        value = {
            'post_list_page': None,
            'categories_style': '',
            'categories_number': 10,
            'category_style': '',
            'order_by': 'slug',
            'show_badges': True,
            'badge_style': '',
            'badge_location': '',
        }
        block.render(value, context={'page': self.post_list_page, 'request': self.request})
        categories = list(value['categories'])
        self.assertEqual(len(categories), 1)
        self.assertEqual(categories[0].slug, 'optics')
        self.assertEqual(categories[0].num_posts, 1)

    def test_post_tag_list_item_block_render(self):
        """PostTagListItemBlock queries tags with post count badges and respects limit."""
        block = PostTagListItemBlock()
        value = {
            'post_list_page': None,
            'tags_style': '',
            'tags_number': 1,
            'order_by': 'slug',
            'show_badges': True,
            'badge_style': '',
            'badge_location': '',
        }
        block.render(value, context={'page': self.post_list_page, 'request': self.request})
        tags = list(value['tags'])
        self.assertEqual(len(tags), 1)
        self.assertEqual(tags[0]['tag__slug'], 'physics')
        self.assertEqual(tags[0]['tag__num_posts'], 2)

    def test_post_highlights_filters_by_post_list_page(self):
        """PostHighlightsItemBlock restricts posts to descendants of the chosen post_list_page."""
        other_list = PostListPage(title="Other Blog", slug="other-blog")
        self.root_page.add_child(instance=other_list)
        other_list.save_revision().publish()

        other_post = PostPage(title="AAA Other Post", slug="aaa-other-post")
        other_list.add_child(instance=other_post)
        other_post.save_revision().publish()

        block = PostHighlightsItemBlock()
        value = {
            'post_list_page': self.post_list_page,
            'posts_style': '',
            'posts_number': 10,
            'post_style': '',
            'text_wrap': '',
            'order_by': 'title',
        }
        block.render(value, context={'page': self.post_list_page, 'request': self.request})
        pks = [p.pk for p in value['posts']]
        self.assertNotIn(other_post.pk, pks)
        self.assertEqual(pks, [self.post1.pk, self.post2.pk])

    def test_post_archive_splits_more_archives(self):
        """PostArchiveItemBlock populates more_archives when total archives exceed archives_number."""
        from datetime import datetime, timezone

        PostPage.objects.filter(pk=self.post1.pk).update(
            first_published_at=datetime(2025, 1, 15, tzinfo=timezone.utc)
        )
        PostPage.objects.filter(pk=self.post2.pk).update(
            first_published_at=datetime(2025, 2, 15, tzinfo=timezone.utc)
        )

        block = PostArchiveItemBlock()
        value = {
            'post_list_page': self.post_list_page,
            'list_style': '',
            'archives_number': 1,
            'list_item_style': '',
            'text_wrap': '',
            'archive_period': 'month',
            'order_by': 'DESC',
            'more_archive_text': 'More',
        }
        block.render(value, context={'page': self.post_list_page, 'request': self.request})
        self.assertEqual(len(list(value['archives'])), 1)
        self.assertEqual(len(list(value['more_archives'])), 1)
