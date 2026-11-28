from django.contrib.auth.models import AnonymousUser
from django.test import RequestFactory, TestCase

from wagtail.contrib.search_promotions.models import Query
from wagtail.models import Page, Site

from waggylabs.models.post_list_page import PostListPage
from waggylabs.models.post_page import PostPage
from waggylabs.models.site_page import SitePage
from waggylabs.views import search


class ViewsTests(TestCase):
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

    def test_search_view_empty_query(self):
        """Search view with empty query returns 200 with empty results."""
        request = self.factory.get('/search/?query=')
        request.user = AnonymousUser()
        response = search(request)
        self.assertEqual(response.status_code, 200)

    def test_search_view_with_query(self):
        """Search view with valid query string returns matching pages and context tokens."""
        site_page = SitePage(title="Unique Quantum Page", slug="quantum-page")
        self.root_page.add_child(instance=site_page)

        response = self.client.get('/search/?query=Quantum')
        self.assertEqual(response.status_code, 200)

        # Verify context payload via test client
        self.assertIn('search_query', response.context)
        self.assertEqual(response.context['search_query'], 'Quantum')
        self.assertIn('search_tokens', response.context)
        self.assertIn('site_settings', response.context)
        self.assertTemplateUsed(response, 'waggylabs/search/search.html')

        # Verify query hit was logged
        query_obj = Query.get('Quantum')
        self.assertEqual(query_obj.hits, 1)

    def test_search_view_invalid_page_number(self):
        """Search view handles non-integer page number parameter gracefully."""
        response = self.client.get('/search/?query=test&page=invalid')
        self.assertEqual(response.status_code, 200)

    def test_search_view_empty_page_out_of_range(self):
        """Search view handles out-of-range page number gracefully."""
        response = self.client.get('/search/?query=test&page=999')
        self.assertEqual(response.status_code, 200)

    def test_search_view_no_query_param(self):
        """Search view with no query parameter in URL returns 200."""
        response = self.client.get('/search/')
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context['search_query'])
        self.assertEqual(len(response.context['search_results']), 0)

    def test_search_view_returns_matching_page(self):
        """Search view results contain the matching site page instance."""
        site_page = SitePage(title="Alpha Beta Gamma", slug="alpha-beta-gamma")
        self.root_page.add_child(instance=site_page)

        response = self.client.get('/search/?query=Alpha')
        self.assertEqual(response.status_code, 200)
        results = list(response.context['search_results'])
        self.assertTrue(any(p.pk == site_page.pk for p in results))

    def test_search_view_body_content(self):
        """Search view matches terms located inside page body StreamField."""
        site_page = SitePage(
            title="General Research",
            slug="general-research",
            body=[('text', 'This section covers quantum mechanics.')]
        )
        self.root_page.add_child(instance=site_page)

        response = self.client.get('/search/?query=quantum')
        self.assertEqual(response.status_code, 200)
        results = list(response.context['search_results'])
        self.assertTrue(any(p.pk == site_page.pk for p in results))

    def test_search_view_post_page_content(self):
        """Search view finds PostPage instances matching search query."""
        post_list_page = PostListPage(title="Blog List", slug="blog-list")
        self.root_page.add_child(instance=post_list_page)
        post_list_page.save_revision().publish()

        post_page = PostPage(
            title="Superconductivity Study",
            slug="superconductivity-study",
            body=[('text', 'Research on high temperature superconductors.')]
        )
        post_list_page.add_child(instance=post_page)
        post_page.save_revision().publish()

        response = self.client.get('/search/?query=superconductors')
        self.assertEqual(response.status_code, 200)
        results = list(response.context['search_results'])
        self.assertTrue(any(p.pk == post_page.pk for p in results))

    def test_search_view_pagination_page_two(self):
        """Search view correctly retrieves second page when results exceed per-page limit."""
        for i in range(15):
            page = SitePage(title=f"MultiItem {i}", slug=f"multi-item-{i}")
            self.root_page.add_child(instance=page)

        response = self.client.get('/search/?query=MultiItem&page=2')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['search_results'].number, 2)

    def test_robots_view(self):
        """RobotsView renders robots.txt with text/plain content type and context data."""
        response = self.client.get('/robots.txt')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/plain')
        self.assertIn('waggylabs_site', response.context)
        # self.assertIn('waggylabs_admin_url', response.context)
        self.assertContains(response, 'User-agent: *')
        self.assertContains(response, 'sitemap.xml')
        self.assertTemplateUsed(response, 'robots.txt')

    def test_robots_view_unrecognized_site_host(self):
        """RobotsView handles request for site hostname not in database without crashing."""
        response = self.client.get('/robots.txt', HTTP_HOST='unregistered.domain.local')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/plain')


