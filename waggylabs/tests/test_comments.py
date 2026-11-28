from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.template.loader import render_to_string
from django.test import RequestFactory, TestCase
from django.urls import reverse

from captcha.models import CaptchaStore
from wagtail.models import Page

from waggylabs.forms import CaptchaLoginForm, CommentForm
from waggylabs.models import Comment, PostListPage, PostPage

User = get_user_model()


class CommentModelTest(TestCase):
    def setUp(self):
        self.root_page = Page.get_first_root_node()
        self.post_list_page = PostListPage(title="Blog", slug="blog")
        self.root_page.add_child(instance=self.post_list_page)
        
        self.post = PostPage(title="Test Post", slug="test-post")
        self.post_list_page.add_child(instance=self.post)

        self.user = User.objects.create_user(
            username="john",
            email="john@example.com",
            first_name="John",
            last_name="Doe",
            password="password"
        )

    def test_comment_creation_and_author_display(self):
        # Anonymous comment
        c1 = Comment.objects.create(
            post=self.post,
            author_name="Alice",
            author_email="alice@example.com",
            content="Hello world"
        )
        self.assertEqual(c1.get_author_display(), "Alice")
        self.assertFalse(c1.is_reply())
        self.assertIn("Alice", str(c1))

        # Authenticated user comment
        c2 = Comment.objects.create(
            post=self.post,
            user=self.user,
            content="User comment"
        )
        self.assertEqual(c2.get_author_display(), "John Doe")

    def test_one_level_deep_reply_flattening(self):
        top = Comment.objects.create(
            post=self.post,
            author_name="Top",
            content="Top comment"
        )

        reply1 = Comment.objects.create(
            post=self.post,
            parent=top,
            author_name="Reply 1",
            content="First reply"
        )
        self.assertEqual(reply1.parent, top)

        # Replying to reply1 should be attached to top comment
        reply2 = Comment.objects.create(
            post=self.post,
            parent=reply1,
            author_name="Reply 2",
            content="Nested reply attempt"
        )
        self.assertEqual(reply2.parent, top)


class PostPageCommentSettingsTest(TestCase):
    def setUp(self):
        self.root_page = Page.get_first_root_node()
        self.post_list_page = PostListPage(title="Blog Settings", slug="blog-settings")
        self.root_page.add_child(instance=self.post_list_page)
        
        self.post = PostPage(
            title="Settings Post",
            slug="settings-post",
            enable_comments=True,
            moderate_comments=True,
            require_comment_email=True
        )
        self.post_list_page.add_child(instance=self.post)

    def test_settings_defaults_and_values(self):
        self.assertTrue(self.post.enable_comments)
        self.assertTrue(self.post.moderate_comments)
        self.assertTrue(self.post.require_comment_email)

    def test_comment_form_validation(self):
        # Email required when require_comment_email=True for anonymous user
        form = CommentForm(post=self.post, user=None, data={
            'author_name': 'Test',
            'author_email': '',
            'content': 'Test content'
        })
        self.assertFalse(form.is_valid())
        self.assertIn('author_email', form.errors)
        self.assertIn('captcha', form.errors)

    def test_comment_form_staff_bypasses_captcha(self):
        staff_user = User.objects.create_user(
            username="staff_user",
            email="staff@example.com",
            password="password",
            is_staff=True,
        )
        form = CommentForm(post=self.post, user=staff_user, data={
            'content': 'Staff comment without captcha',
        })
        self.assertTrue(form.is_valid())

    def test_comment_form_authenticated_user_optional_name_email_requires_captcha(self):
        regular_user = User.objects.create_user(
            username="regular_user",
            email="regular@example.com",
            password="password",
        )
        # Missing captcha should fail even though name/email are optional
        form_no_captcha = CommentForm(post=self.post, user=regular_user, data={
            'content': 'Authenticated comment',
        })
        self.assertFalse(form_no_captcha.is_valid())
        self.assertIn('captcha', form_no_captcha.errors)
        self.assertNotIn('author_name', form_no_captcha.errors)
        self.assertNotIn('author_email', form_no_captcha.errors)

        # Providing valid captcha succeeds without author_name/author_email
        key = CaptchaStore.generate_key()
        store = CaptchaStore.objects.get(hashkey=key)
        form_valid = CommentForm(post=self.post, user=regular_user, data={
            'content': 'Authenticated comment',
            'captcha_0': store.hashkey,
            'captcha_1': store.response,
        })
        self.assertTrue(form_valid.is_valid())

    def test_captcha_login_form_has_captcha_field(self):
        form = CaptchaLoginForm()
        self.assertIn('captcha', form.fields)
        self.assertEqual(form.fields['captcha'].widget.attrs.get('placeholder'), 'Solve me')


class PostCommentViewTest(TestCase):
    def setUp(self):
        self.root_page = Page.get_first_root_node()
        self.post_list_page = PostListPage(title="Blog Comments", slug="blog-comments")
        self.root_page.add_child(instance=self.post_list_page)

        self.post = PostPage(
            title="Open Post",
            slug="open-post",
            enable_comments=True,
            moderate_comments=False,
            require_comment_email=False,
        )
        self.post_list_page.add_child(instance=self.post)

        self.moderated_post = PostPage(
            title="Moderated Post",
            slug="moderated-post",
            enable_comments=True,
            moderate_comments=True,
            require_comment_email=True,
        )
        self.post_list_page.add_child(instance=self.moderated_post)

        self.disabled_post = PostPage(
            title="Disabled Post",
            slug="disabled-post",
            enable_comments=False,
        )
        self.post_list_page.add_child(instance=self.disabled_post)

        self.user = User.objects.create_user(
            username="commenter",
            email="commenter@example.com",
            first_name="Jane",
            last_name="Smith",
            password="password",
        )
        self.staff = User.objects.create_user(
            username="moderator",
            email="mod@example.com",
            first_name="Mod",
            last_name="User",
            password="password",
            is_staff=True,
        )

    def _valid_captcha_data(self):
        key = CaptchaStore.generate_key()
        store = CaptchaStore.objects.get(hashkey=key)
        return {'captcha_0': store.hashkey, 'captcha_1': store.response}

    def test_get_method_not_allowed(self):
        url = reverse('post_comment', args=[self.post.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 405)
        self.assertFalse(response.json()['success'])

    def test_post_not_found(self):
        url = reverse('post_comment', args=[999999])
        response = self.client.post(url, data={'content': 'Hello'})
        self.assertEqual(response.status_code, 404)

    def test_comments_disabled_returns_403(self):
        url = reverse('post_comment', args=[self.disabled_post.pk])
        response = self.client.post(url, data={'content': 'Hello'})
        self.assertEqual(response.status_code, 403)
        self.assertFalse(response.json()['success'])

    def test_invalid_form_returns_400_with_new_captcha(self):
        url = reverse('post_comment', args=[self.moderated_post.pk])
        response = self.client.post(url, data={
            'author_name': 'Anon',
            'author_email': '',
            'content': '',
            'captcha_0': 'invalid',
            'captcha_1': 'wrong',
        })
        self.assertEqual(response.status_code, 400)
        payload = response.json()
        self.assertFalse(payload['success'])
        self.assertTrue(payload['errors'])
        self.assertIn('key', payload['captcha'])
        self.assertIn('image_url', payload['captcha'])

    def test_anonymous_comment_approved_when_unmoderated(self):
        url = reverse('post_comment', args=[self.post.pk])
        data = {
            'author_name': 'Alice',
            'author_email': 'alice@example.com',
            'content': 'Great post!',
            **self._valid_captcha_data(),
        }
        response = self.client.post(url, data=data)
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload['success'])
        self.assertFalse(payload['is_pending_moderation'])
        self.assertEqual(payload['message'], '')
        self.assertIn('Great post!', payload['html'])
        self.assertIn('key', payload['new_captcha'])

        comment = Comment.objects.get(post=self.post)
        self.assertTrue(comment.is_approved)
        self.assertEqual(comment.author_name, 'Alice')
        self.assertIsNone(comment.user)

    def test_regular_user_comment_pending_when_moderated(self):
        self.client.force_login(self.user)
        url = reverse('post_comment', args=[self.moderated_post.pk])
        data = {
            'content': 'Needs approval',
            **self._valid_captcha_data(),
        }
        response = self.client.post(url, data=data)
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload['success'])
        self.assertTrue(payload['is_pending_moderation'])
        self.assertTrue(payload['message'])

        comment = Comment.objects.get(post=self.moderated_post)
        self.assertFalse(comment.is_approved)
        self.assertEqual(comment.user, self.user)
        self.assertEqual(comment.author_name, 'Jane Smith')
        self.assertEqual(comment.author_email, 'commenter@example.com')

    def test_staff_user_comment_auto_approved_even_when_moderated(self):
        self.client.force_login(self.staff)
        url = reverse('post_comment', args=[self.moderated_post.pk])
        response = self.client.post(url, data={'content': 'Staff reply'})
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload['success'])
        self.assertFalse(payload['is_pending_moderation'])

        comment = Comment.objects.get(post=self.moderated_post)
        self.assertTrue(comment.is_approved)
        self.assertEqual(comment.user, self.staff)

    def test_reply_with_valid_parent_and_cross_post_parent_ignored(self):
        self.client.force_login(self.staff)
        parent = Comment.objects.create(post=self.post, author_name='Top', content='Top')
        other_parent = Comment.objects.create(post=self.moderated_post, author_name='Other', content='Other')

        url = reverse('post_comment', args=[self.post.pk])

        # Valid parent on same post
        resp_valid = self.client.post(url, data={'content': 'Reply', 'parent_id': parent.pk})
        self.assertEqual(resp_valid.status_code, 200)
        reply = Comment.objects.get(content='Reply')
        self.assertEqual(reply.parent, parent)

        # Parent from a different post should be ignored
        resp_cross = self.client.post(url, data={'content': 'Cross', 'parent_id': other_parent.pk})
        self.assertEqual(resp_cross.status_code, 200)
        cross = Comment.objects.get(content='Cross')
        self.assertIsNone(cross.parent)


class PostPageCommentContextAndBadgesTest(TestCase):
    def setUp(self):
        self.root_page = Page.get_first_root_node()
        self.post_list_page = PostListPage(title="Blog Context", slug="blog-context")
        self.root_page.add_child(instance=self.post_list_page)

        self.post = PostPage(title="Context Post", slug="context-post")
        self.post_list_page.add_child(instance=self.post)
        self.post.save_revision().publish()
        self.post.refresh_from_db()
        self.factory = RequestFactory()

        self.staff = User.objects.create_user(
            username="badge_staff", email="staff@example.com", password="pwd", is_staff=True
        )
        self.regular = User.objects.create_user(
            username="badge_user", email="user@example.com", password="pwd", is_staff=False
        )

    def test_get_context_approved_comments_and_count(self):
        c1 = Comment.objects.create(post=self.post, author_name="A", content="First", is_approved=True)
        Comment.objects.create(post=self.post, parent=c1, author_name="B", content="Reply", is_approved=True)
        Comment.objects.create(post=self.post, author_name="C", content="Pending", is_approved=False)

        request = self.factory.get('/')
        context = self.post.get_context(request)

        # Only approved top-level comments in approved_comments
        self.assertEqual(list(context['approved_comments']), [c1])
        # All approved comments (top-level + reply) counted in comment_count
        self.assertEqual(context['comment_count'], 2)
        self.assertTrue(context['captcha_key'])
        self.assertTrue(context['captcha_url'])

    def test_get_context_captcha_fallback_on_error(self):
        request = self.factory.get('/')
        with patch('waggylabs.models.post_page.CaptchaStore.generate_key', side_effect=RuntimeError('boom')):
            context = self.post.get_context(request)
        self.assertEqual(context['captcha_key'], '')
        self.assertEqual(context['captcha_url'], '')

    def test_badge_style_defaults_and_rendering(self):
        self.assertEqual(self.post.staff_badge_style, 'bg-primary')
        self.assertEqual(self.post.user_badge_style, 'none')

        staff_comment = Comment.objects.create(post=self.post, user=self.staff, content="From staff")
        user_comment = Comment.objects.create(post=self.post, user=self.regular, content="From user")

        # Default: staff badge shown, user badge hidden ('none')
        html_staff = render_to_string(
            'waggylabs/components/comment_single.html',
            {'comment': staff_comment, 'page': self.post},
        )
        self.assertIn('bg-primary', html_staff)
        self.assertIn('Staff', html_staff)

        html_user = render_to_string(
            'waggylabs/components/comment_single.html',
            {'comment': user_comment, 'page': self.post},
        )
        self.assertNotIn('>User<', html_user)

        # Custom styles: hide staff badge, show user badge
        self.post.staff_badge_style = 'none'
        self.post.user_badge_style = 'bg-success'
        html_staff_hidden = render_to_string(
            'waggylabs/components/comment_single.html',
            {'comment': staff_comment, 'page': self.post},
        )
        self.assertNotIn('>Staff<', html_staff_hidden)

        html_user_shown = render_to_string(
            'waggylabs/components/comment_single.html',
            {'comment': user_comment, 'page': self.post},
        )
        self.assertIn('bg-success', html_user_shown)
        self.assertIn('User', html_user_shown)

    def test_comment_button_style_default_and_custom_rendering(self):
        self.assertEqual(self.post.comment_button_style, 'btn-primary')

        self.post.comment_button_style = 'btn-outline-success'
        html = render_to_string(
            'waggylabs/components/comments.html',
            {
                'page': self.post,
                'user': self.staff,
                'approved_comments': [],
                'comment_count': 0,
                'captcha_key': '',
                'captcha_url': '',
            },
        )
        # Both Post Comment and Submit Reply template buttons use the configured style
        self.assertEqual(html.count('btn-outline-success'), 2)

    def test_post_comment_ajax_uses_page_badge_styles(self):
        self.post.staff_badge_style = 'bg-danger'
        self.post.user_badge_style = 'bg-info text-dark'
        self.post.save()

        self.client.force_login(self.staff)
        url = reverse('post_comment', args=[self.post.pk])
        response = self.client.post(url, data={'content': 'Dynamic staff comment'})
        self.assertEqual(response.status_code, 200)
        html = response.json()['html']
        self.assertIn('bg-danger', html)
        self.assertIn('Staff', html)
