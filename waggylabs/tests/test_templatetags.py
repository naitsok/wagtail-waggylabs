import uuid
from django.test import TestCase
from wagtail.models import Page

from waggylabs.models import SitePage, WaggyLabsSettings
from waggylabs.templatetags.waggylabs_filters import (
    is_icon,
    icon_class,
    link_https,
    link_domain,
    col_class,
    markdown as markdown_filter,
)
from waggylabs.templatetags.waggylabs_tags import (
    random_uuid,
    navbar_class,
    main_class,
    sidebar_class,
    search_results_title,
    search_results_body,
)


class TemplateTagsTests(TestCase):
    def setUp(self):
        self.root_page = Page.get_first_root_node()

    def test_random_uuid(self):
        """random_uuid returns valid 36-character UUID string."""
        val = random_uuid()
        self.assertEqual(len(val), 36)
        parsed_uuid = uuid.UUID(val)
        self.assertEqual(str(parsed_uuid), val)

    def test_navbar_class_default_settings(self):
        """navbar_class generates correct classes for default site settings."""
        settings = WaggyLabsSettings()
        css = navbar_class(settings)
        self.assertIn('navbar navbar-expand-lg', css)
        self.assertIn('bg-body-tertiary', css)
        self.assertIn(settings.navbar_placement, css)

    def test_navbar_class_no_color_mode_support(self):
        """navbar_class incorporates navbar_theme when theme_supports_color_mode is False."""
        settings = WaggyLabsSettings(
            theme_supports_color_mode=False,
            navbar_color=''
        )
        settings.navbar_theme = 'dark'
        css = navbar_class(settings)
        self.assertIn('navbar-dark bg-dark', css)

    def test_main_class_without_sidebar(self):
        """main_class generates grid layout classes without sidebar."""
        settings = WaggyLabsSettings(content_width='narrow')
        page = SitePage(title="Test Page", slug="test-page", show_sidebar=False)
        self.assertEqual(main_class(settings, page), 'col-md-8 offset-md-2')

        settings.content_width = 'medium'
        self.assertEqual(main_class(settings, page), 'col-md-10 offset-md-1')

        settings.content_width = 'wide'
        self.assertEqual(main_class(settings, page), 'col-md-12')

    def test_main_class_with_sidebar(self):
        """main_class generates grid layout classes with sidebar enabled."""
        settings = WaggyLabsSettings(content_width='narrow', constant_content_width=False)
        page = SitePage(title="Test Page", slug="test-page", show_sidebar=True)
        self.assertEqual(main_class(settings, page), 'col-md-5 offset-md-2')

        settings.content_width = 'medium'
        self.assertEqual(main_class(settings, page), 'col-md-6 offset-md-1')

        settings.content_width = 'wide'
        self.assertEqual(main_class(settings, page), 'col-md-8')

    def test_sidebar_class(self):
        """sidebar_class generates correct column classes based on page and content_width."""
        settings = WaggyLabsSettings(content_width='narrow')
        page_hidden = SitePage(title="Page Hidden", slug="page-hidden", show_sidebar=False)
        page_shown = SitePage(title="Page Shown", slug="page-shown", show_sidebar=True)

        self.assertEqual(sidebar_class(settings, page_hidden), 'col-md-3 d-none')
        self.assertEqual(sidebar_class(settings, page_shown), 'col-md-3')

        settings.content_width = 'medium'
        self.assertEqual(sidebar_class(settings, page_hidden), 'col-md-4 d-none')
        self.assertEqual(sidebar_class(settings, page_shown), 'col-md-4')

        self.assertEqual(sidebar_class(settings, None), 'col-md-4 d-none')

    def test_search_results_title(self):
        """search_results_title wraps matching tokens in <mark> tags."""
        page = SitePage(title="Quantum Physics and Optics", slug="quantum-physics")
        highlighted = search_results_title(page, ['quantum', 'optics'])
        self.assertIn('<mark>Quantum</mark>', highlighted)
        self.assertIn('<mark>Optics</mark>', highlighted)

    def test_search_results_body(self):
        """search_results_body highlights body StreamField text matching tokens."""
        site_page = SitePage(
            title="General Relativity",
            slug="general-relativity",
            body=[('text', 'Einstein published space time gravity field equations in general relativity.')]
        )
        self.root_page.add_child(instance=site_page)

        highlighted = search_results_body(site_page, ['gravity', 'relativity'])
        self.assertIn('<mark>gravity</mark>', highlighted)
        self.assertIn('<mark>relativity</mark>', highlighted)

    def test_search_results_body_no_matches(self):
        """search_results_body returns truncated body when no tokens match."""
        site_page = SitePage(
            title="Thermodynamics",
            slug="thermodynamics",
            body=[('text', 'First law of thermodynamics conserves internal energy.')]
        )
        self.root_page.add_child(instance=site_page)

        snippet = search_results_body(site_page, ['nonexistent'])
        self.assertTrue(snippet.endswith('...'))
        self.assertIn('First law', snippet)

    def test_is_icon_filter(self):
        """is_icon filter checks if string is a key in BOOTSTRAP_ICONS."""
        self.assertTrue(is_icon('alarm'))
        self.assertFalse(is_icon('invalid_icon_name_xyz'))

    def test_icon_class_filter(self):
        """icon_class filter retrieves CSS icon class name from BOOTSTRAP_ICONS."""
        self.assertEqual(icon_class('alarm'), 'bi bi-alarm')

    def test_link_https_filter(self):
        """link_https filter prepends https:// if protocol is missing."""
        self.assertEqual(link_https('example.com'), 'https://example.com')
        self.assertEqual(link_https('http://example.com'), 'http://example.com')
        self.assertEqual(link_https('https://example.com'), 'https://example.com')

    def test_link_domain_filter(self):
        """link_domain filter extracts capitalized main domain name."""
        self.assertEqual(link_domain('https://github.com/torchbox/wagtail'), 'Github')
        self.assertEqual(link_domain('http://docs.wagtail.org/en/stable/'), 'Docs')

    def test_col_class_filter(self):
        """col_class filter computes Bootstrap grid column count based on bound_blocks length."""
        class MockValue:
            bound_blocks = [1, 2, 3]

        self.assertEqual(col_class(MockValue()), 4)

    def test_markdown_filter(self):
        """markdown filter renders markdown string into HTML."""
        rendered = markdown_filter('**Bold Text**')
        self.assertIn('<strong>Bold Text</strong>', rendered)

    def test_markdown_filter_with_page_pk_arg(self):
        """markdown filter replaces LaTeX label/ref syntax with page pk suffix when arg is provided."""
        rendered = markdown_filter(r'\ref{sec1}', arg=42)
        self.assertIn(r'\ref{sec1-42}', rendered)

    def test_search_results_body_long_text(self):
        """search_results_body handles long text snippets with ellipsis prefix and suffix."""
        long_prefix = "Word " * 60
        long_suffix = " End " * 60
        body_text = f"{long_prefix}target_token{long_suffix}"

        site_page = SitePage(
            title="Long Page",
            slug="long-page",
            body=[('text', body_text)]
        )
        self.root_page.add_child(instance=site_page)

        snippet = search_results_body(site_page, ['target_token'])
        self.assertIn('<p>...', snippet)
        self.assertIn('<mark>target_token</mark>', snippet)
        self.assertTrue(snippet.endswith('...</p>'))
