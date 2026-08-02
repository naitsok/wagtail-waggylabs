from datetime import datetime
from django.contrib.auth.models import AnonymousUser, User
from django.contrib.sessions.backends.db import SessionStore
from django.test import RequestFactory

from wagtail.models import Page, Site
from wagtail.test.utils import WagtailPageTestCase

from waggylabs.models.post_category import PostCategory
from waggylabs.models.post_list_page import PostListPage
from waggylabs.models.post_page import PostPage
from waggylabs.models.site_page import SitePage


class PostListPageModelTests(WagtailPageTestCase):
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
        self.post_list_page = PostListPage(title="Blog", slug="blog")
        self.root_page.add_child(instance=self.post_list_page)
        self.post_list_page.save_revision().publish()
        self.post_list_page.refresh_from_db()

    def test_post_list_page_hierarchy(self):
        """Test allowed parent and child types for PostListPage."""
        self.assertCanCreateAt(Page, PostListPage)
        self.assertCanCreateAt(SitePage, PostListPage)
        self.assertAllowedSubpageTypes(PostListPage, {PostPage})

    def test_post_list_page_context(self):
        """Test PostListPage get_context contains posts and filter keys."""
        request = self.factory.get('/blog/')
        request.user = AnonymousUser()
        context = self.post_list_page.get_context(request)

        self.assertIn('pinned_posts', context)
        self.assertIn('posts', context)
        self.assertIn('filter_header', context)
        self.assertIn('filter_term', context)

    def test_posts_by_category(self):
        """Test posts_by_category routable endpoint."""
        category = PostCategory.objects.create(name="Tech", slug="tech")
        request = self.factory.get('/blog/category/tech/')
        request.user = AnonymousUser()
        request.session = SessionStore()

        response = self.post_list_page.posts_by_category(request, category="tech")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.post_list_page.filter_term, "Tech")

    def test_post_by_slug_routing(self):
        """Test post_by_slug routable endpoint serves published post or 404."""
        post = PostPage(title="Routable Post", slug="routable-post")
        self.post_list_page.add_child(instance=post)
        post.save_revision().publish()

        request = self.factory.get('/blog/2026/aug/01/routable-post/')
        request.user = AnonymousUser()
        request.session = SessionStore()

        response = self.post_list_page.post_by_slug(request, '2026', 'aug', '01', 'routable-post')
        self.assertEqual(response.status_code, 200)

        from django.http import Http404
        with self.assertRaises(Http404):
            self.post_list_page.post_by_slug(request, '2026', 'aug', '01', 'nonexistent-slug')

    def test_posts_by_date_routing(self):
        """Test posts_by_date routable endpoint filters by year, month, day."""
        post = PostPage(title="Dated Post", slug="dated-post")
        self.post_list_page.add_child(instance=post)
        post.save_revision().publish()

        request = self.factory.get('/blog/2026/08/')
        request.user = AnonymousUser()
        request.session = SessionStore()

        response = self.post_list_page.posts_by_date(request, year='2026', month='aug')
        self.assertEqual(response.status_code, 200)

    def test_posts_by_tag_routing(self):
        """Test posts_by_tag routable endpoint."""
        post = PostPage(title="Tagged Post", slug="tagged-post")
        self.post_list_page.add_child(instance=post)
        post.tags.add("wagtail")
        post.save()
        post.save_revision().publish()

        request = self.factory.get('/blog/tag/wagtail/')
        request.user = AnonymousUser()
        request.session = SessionStore()

        response = self.post_list_page.posts_by_tag(request, tag="wagtail")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.post_list_page.filter_term, "wagtail")

    def test_posts_by_owner_routing(self):
        """Test posts_by_owner routable endpoint."""
        author = User.objects.create_user(username="author1", password="password")
        post = PostPage(title="Author Post", slug="author-post", owner=author)
        self.post_list_page.add_child(instance=post)
        post.save_revision().publish()

        request = self.factory.get('/blog/by/author1/')
        request.user = AnonymousUser()
        request.session = SessionStore()

        response = self.post_list_page.posts_by_owner(request, username="author1")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.post_list_page.filter_term, "author1")

    def test_post_list_page_body_streamfield(self):
        """Test PostListPage StreamField body block rendering."""
        post_list = PostListPage(
            title="Custom List",
            slug="custom-list",
            body=[('text', 'Introduction to the blog list')]
        )
        self.root_page.add_child(instance=post_list)

        saved = PostListPage.objects.get(slug="custom-list")
        self.assertEqual(len(saved.body), 1)
        self.assertEqual(saved.body[0].block_type, 'text')

    def test_posts_by_date_invalid(self):
        """Test posts_by_date raises 404 for invalid date parameters."""
        request = self.factory.get('/blog/2026/13/99/')
        request.user = AnonymousUser()
        request.session = SessionStore()

        from django.http import Http404
        with self.assertRaises(Http404):
            self.post_list_page.posts_by_date(request, year='2026', month='13', day='99')


class PostPageModelTests(WagtailPageTestCase):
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
        self.post_list_page = PostListPage(title="News", slug="news")
        self.root_page.add_child(instance=self.post_list_page)
        self.post_list_page.save_revision().publish()
        self.post_list_page.refresh_from_db()

    def test_post_page_creation(self):
        """Test creating a PostPage under PostListPage."""
        post = PostPage(title="First Post", slug="first-post")
        self.post_list_page.add_child(instance=post)

        saved_post = PostPage.objects.get(slug="first-post")
        self.assertEqual(saved_post.title, "First Post")
        self.assertFalse(saved_post.show_in_menus)

    def test_post_page_series_hierarchy_limits(self):
        """Test series nesting rules (max 1 level of PostPage nesting)."""
        parent_post = PostPage(title="Parent Post", slug="parent-post")
        self.post_list_page.add_child(instance=parent_post)

        child_post = PostPage(title="Child Post", slug="child-post")
        parent_post.add_child(instance=child_post)

        # 3rd level post under child_post should not be allowed
        self.assertFalse(PostPage.can_create_at(child_post))

    def test_post_page_is_series(self):
        """Test is_series returns True for parent/child posts in a series."""
        standalone_post = PostPage(title="Standalone", slug="standalone")
        self.post_list_page.add_child(instance=standalone_post)
        self.assertFalse(standalone_post.is_series())

        series_parent = PostPage(title="Series Part 1", slug="series-1")
        self.post_list_page.add_child(instance=series_parent)

        series_child = PostPage(title="Series Part 2", slug="series-2")
        series_parent.add_child(instance=series_child)

        self.assertTrue(series_parent.is_series())
        self.assertTrue(series_child.is_series())

    def test_post_page_pin_in_list(self):
        """Test pin_in_list boolean flag on PostPage."""
        pinned_post = PostPage(
            title="Pinned Post",
            slug="pinned-post",
            pin_in_list=True
        )
        self.post_list_page.add_child(instance=pinned_post)

        saved_post = PostPage.objects.get(slug="pinned-post")
        self.assertTrue(saved_post.pin_in_list)

    def test_post_page_sibling_posts_and_context(self):
        """Test sibling_posts and get_context return previous and next posts."""
        post1 = PostPage(title="Post 1", slug="post-1")
        self.post_list_page.add_child(instance=post1)
        post1.save_revision().publish()
        post1.refresh_from_db()

        post2 = PostPage(title="Post 2", slug="post-2")
        self.post_list_page.add_child(instance=post2)
        post2.save_revision().publish()
        post2.refresh_from_db()

        siblings = post2.sibling_posts()
        self.assertIn('previous_post', siblings)
        self.assertIn('next_post', siblings)

        request = self.factory.get(post2.url)
        request.user = AnonymousUser()
        request.session = SessionStore()
        context = post2.get_context(request)
        self.assertIn('post_list_page', context)

    def test_post_page_get_url_parts(self):
        """Test get_url_parts generates date-based URL path for live PostPage."""
        post = PostPage(title="Date Slug Post", slug="date-slug-post")
        self.post_list_page.add_child(instance=post)

        # Unpublished / non-live post returns None
        self.assertIsNone(post.get_url_parts())

        # Once published, fetch fresh instance so ancestors populate self.post_list_page
        post.save_revision().publish()
        live_post = PostPage.objects.get(slug="date-slug-post")
        url_parts = live_post.get_url_parts()
        self.assertIsNotNone(url_parts)
        self.assertIn('date-slug-post', url_parts[2])

    def test_post_page_can_move_to(self):
        """Test can_move_to rules for PostPage in series."""
        parent_post = PostPage(title="Series Parent", slug="series-parent")
        self.post_list_page.add_child(instance=parent_post)

        child_post = PostPage(title="Series Child", slug="series-child")
        parent_post.add_child(instance=child_post)

        other_post = PostPage(title="Other Post", slug="other-post")
        self.post_list_page.add_child(instance=other_post)

        # Moving under child_post (which is already a nested PostPage) is disallowed
        self.assertFalse(other_post.can_move_to(child_post))
        # Moving under parent_post (a 1st level PostPage) is allowed
        self.assertTrue(other_post.can_move_to(parent_post))

    def test_post_page_categories_and_tags(self):
        """Test assigning categories and tags to PostPage."""
        category = PostCategory.objects.create(name="Science", slug="science")
        post = PostPage(title="Category Post", slug="category-post")
        self.post_list_page.add_child(instance=post)

        post.categories.add(category)
        post.tags.add("wagtail", "python")
        post.save()

        saved_post = PostPage.objects.get(slug="category-post")
        self.assertEqual(saved_post.categories.count(), 1)
        self.assertEqual(saved_post.tags.count(), 2)

    def test_post_page_post_series_queryset(self):
        """Test post_series returns empty list for standalone post."""
        standalone = PostPage(title="Alone", slug="alone")
        self.post_list_page.add_child(instance=standalone)

        self.assertEqual(standalone.post_series(), [])


