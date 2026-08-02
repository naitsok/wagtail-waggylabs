from django.test import RequestFactory
from wagtail.models import Page, Site
from wagtail.test.utils import WagtailPageTestCase

from hitcount.models import HitCount

from waggylabs.models.base_page import BasePage
from waggylabs.models.site_page import SitePage
from waggylabs.models.post_list_page import PostListPage


class BasePageModelTests(WagtailPageTestCase):
    def setUp(self):
        self.root_page = Page.get_first_root_node()
        self.factory = RequestFactory()

    def test_base_page_parent_page_types(self):
        """BasePage cannot be created directly in admin interface."""
        self.assertEqual(BasePage.parent_page_types, [])
        self.assertEqual(BasePage.subpage_types, [])

    def test_hit_counts_unsaved(self):
        """hit_counts returns 0 for unsaved page instance."""
        unsaved_page = SitePage(title="Unsaved Page", slug="unsaved-page")
        self.assertEqual(unsaved_page.hit_counts(), 0)

    def test_hit_counts_saved(self):
        """hit_counts returns hits count for saved page instance."""
        site_page = SitePage(title="Saved Page", slug="saved-page")
        self.root_page.add_child(instance=site_page)
        self.assertEqual(site_page.hit_counts(), 0)


class SitePageModelTests(WagtailPageTestCase):
    def setUp(self):
        self.root_page = Page.get_first_root_node()
        self.site = Site.objects.first()
        if self.site:
            self.site.root_page = self.root_page
            self.site.save()
        else:
            self.site = Site.objects.create(
                hostname='testserver',
                port=80,
                root_page=self.root_page,
                is_default_site=True
            )
        self.factory = RequestFactory()

    def test_site_page_creation(self):
        """Verify SitePage creation and default attributes."""
        site_page = SitePage(
            title="Test Home",
            slug="test-home",
            show_in_menus=True
        )
        self.root_page.add_child(instance=site_page)
        
        saved_page = SitePage.objects.get(slug="test-home")
        self.assertEqual(saved_page.title, "Test Home")
        self.assertTrue(saved_page.show_in_menus)
        self.assertTrue(saved_page.show_in_menus_default)

    def test_site_page_parent_subpage_rules(self):
        """Test allowed parent and subpage types for SitePage."""
        self.assertCanCreateAt(Page, SitePage)
        self.assertCanCreateAt(SitePage, SitePage)
        self.assertAllowedSubpageTypes(SitePage, {SitePage, PostListPage})

    def test_site_page_serve_increments_hitcount(self):
        """Test serving SitePage increments the hit count."""
        site_page = SitePage(title="Hitcount Page", slug="hitcount-page")
        self.root_page.add_child(instance=site_page)

        from django.contrib.auth.models import AnonymousUser
        from django.contrib.sessions.backends.db import SessionStore
        request = self.factory.get(site_page.url)
        request.user = AnonymousUser()
        request.session = SessionStore()

        hit_count_before = HitCount.objects.get_for_object(site_page).hits
        response = site_page.serve(request)
        self.assertEqual(response.status_code, 200)

        hit_count_after = HitCount.objects.get_for_object(site_page).hits
        self.assertEqual(hit_count_after, hit_count_before + 1)

    def test_site_page_title_style_and_sidebar_defaults(self):
        """Test title_style choice and show_sidebar boolean flag."""
        site_page = SitePage(
            title="Styled Page",
            slug="styled-page",
            title_style="display-1",
            show_sidebar=True
        )
        self.root_page.add_child(instance=site_page)

        saved_page = SitePage.objects.get(slug="styled-page")
        self.assertEqual(saved_page.title_style, "display-1")
        self.assertTrue(saved_page.show_sidebar)

    def test_site_page_body_streamfield_render(self):
        """Test SitePage with Markdown text block in StreamField body."""
        site_page = SitePage(
            title="Markdown Page",
            slug="markdown-page",
            body=[('text', '## Sample Section')]
        )
        self.root_page.add_child(instance=site_page)

        saved_page = SitePage.objects.get(slug="markdown-page")
        self.assertEqual(len(saved_page.body), 1)
        self.assertEqual(saved_page.body[0].block_type, 'text')

    def test_site_page_caption_labels(self):
        """Test custom caption labels on SitePage."""
        site_page = SitePage(
            title="Captioned Page",
            slug="captioned-page",
            figure_caption_label="Figure",
            equation_caption_label="Eqn",
            table_caption_label="Table"
        )
        self.root_page.add_child(instance=site_page)

        saved_page = SitePage.objects.get(slug="captioned-page")
        self.assertEqual(saved_page.figure_caption_label, "Figure")
        self.assertEqual(saved_page.equation_caption_label, "Eqn")
        self.assertEqual(saved_page.table_caption_label, "Table")

    def test_site_page_seo_metadata(self):
        """Test MetadataPageMixin SEO fields on SitePage."""
        site_page = SitePage(
            title="SEO Page",
            slug="seo-page",
            search_description="SEO Description for site page"
        )
        self.root_page.add_child(instance=site_page)

        saved_page = SitePage.objects.get(slug="seo-page")
        self.assertEqual(saved_page.search_description, "SEO Description for site page")
        self.assertEqual(saved_page.get_meta_title(), "SEO Page")

    def test_site_page_get_context(self):
        """Test get_context contains expected page data."""
        site_page = SitePage(title="Context Page", slug="context-page")
        self.root_page.add_child(instance=site_page)

        from django.contrib.auth.models import AnonymousUser
        request = self.factory.get(site_page.url)
        request.user = AnonymousUser()

        context = site_page.get_context(request)
        self.assertIn('page', context)
        self.assertEqual(context['page'], site_page)

    def test_site_page_sidebar_streamfield(self):
        """Test SitePage sidebar StreamField populated with blocks."""
        site_page = SitePage(
            title="Sidebar Page",
            slug="sidebar-page",
            show_sidebar=True,
            sidebar=[('sidebar', {'style': 'sticky-top', 'items': []})]
        )
        self.root_page.add_child(instance=site_page)

        saved_page = SitePage.objects.get(slug="sidebar-page")
        self.assertEqual(len(saved_page.sidebar), 1)
        self.assertEqual(saved_page.sidebar[0].block_type, 'sidebar')

    def test_site_page_search(self):
        """Test SitePage search query filtering via Wagtail search index."""
        site_page = SitePage(
            title="Unique Search Keyword",
            slug="unique-search-page",
            body=[('text', 'Special content text')]
        )
        self.root_page.add_child(instance=site_page)

        search_results = SitePage.objects.search("Unique Search Keyword")
        self.assertIn(site_page, search_results)



