from django.contrib.auth.models import AnonymousUser, User
from django.http import Http404, HttpResponse
from django.test import RequestFactory, TestCase

from waggylabs.middleware import DjangoAdminAccessMiddleware


class DjangoAdminAccessMiddlewareTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.get_response = lambda request: HttpResponse("OK", status=200)
        self.middleware = DjangoAdminAccessMiddleware(self.get_response)
        self.user = User.objects.create_user(username="adminuser", password="password")

    def test_anonymous_user_accessing_django_admin_raises_404(self):
        """Unauthenticated user accessing django admin URL raises Http404."""
        request = self.factory.get('/django-admin/')
        request.user = AnonymousUser()

        with self.assertRaises(Http404):
            self.middleware(request)

    def test_authenticated_user_accessing_django_admin_allowed(self):
        """Authenticated user accessing django admin URL passes through."""
        request = self.factory.get('/django-admin/')
        request.user = self.user

        response = self.middleware(request)
        self.assertEqual(response.status_code, 200)

    def test_unrelated_path_allowed_for_anonymous_user(self):
        """Unauthenticated user accessing regular site paths passes through."""
        request = self.factory.get('/blog/')
        request.user = AnonymousUser()

        response = self.middleware(request)
        self.assertEqual(response.status_code, 200)

    def test_case_insensitive_path_matching(self):
        """Path matching for admin URL is case-insensitive."""
        request = self.factory.get('/Django-Admin/login/')
        request.user = AnonymousUser()

        with self.assertRaises(Http404):
            self.middleware(request)
