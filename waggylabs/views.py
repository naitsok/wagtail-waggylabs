from django.conf import settings
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.template.loader import render_to_string
from django.utils.translation import gettext as _
from django.views.generic import TemplateView

from captcha.helpers import captcha_image_url
from captcha.models import CaptchaStore

from wagtail.models import Page, Site
from wagtail.contrib.search_promotions.models import Query
from wagtail.search.utils import parse_query_string

from waggylabs.forms import CommentForm
from waggylabs.models import Comment, PostPage, WaggyLabsSettings
from waggylabs.utils import get_tokens_from_query


def search(request):
    # Get search query
    query_string = request.GET.get('query', None)
    
    # Parse search query
    filters, query = parse_query_string(query_string or '', operator='or')
    
    
    if query:
        search_results = Page.objects.live().specific().search(query)

        # Log the query so Wagtail can suggest promoted results
        if query_string:
            Query.get(query_string).add_hit()
    else:
        search_results = Page.objects.none()
        
    search_results = list(search_results)
        
    # Pagination
    # Because search_results is not a Queryset object
    # django-el-pagination is of no use
    page = request.GET.get('page', None)
    settings_wl = WaggyLabsSettings.for_request(request=request)
    # request.get
    paginator = Paginator(search_results, settings_wl.search_results_per_page)
    try:
        search_results = paginator.page(page)
    except PageNotAnInteger:
        search_results = paginator.page(1)
    except EmptyPage:
        search_results = paginator.page(paginator.num_pages)

    # Render template
    return render(request, 'waggylabs/search/search.html', {
        'search_query': query_string,
        'search_tokens': get_tokens_from_query(query),
        'search_results': search_results,
        'site_settings': settings_wl,
    })


def post_comment(request, post_id):
    """Endpoint for submitting comments via AJAX."""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': _('Invalid request method.')}, status=405)

    post = get_object_or_404(PostPage, pk=post_id)

    if not post.enable_comments:
        return JsonResponse({'success': False, 'error': _('Comments are disabled for this post.')}, status=403)

    user = request.user if request.user.is_authenticated else None
    form = CommentForm(post=post, user=user, data=request.POST)

    if not form.is_valid():
        new_key = CaptchaStore.generate_key()
        new_image_url = captcha_image_url(new_key)
        errors = [str(e) for field_errors in form.errors.values() for e in field_errors]
        return JsonResponse({
            'success': False,
            'errors': errors,
            'captcha': {
                'key': new_key,
                'image_url': new_image_url,
            }
        }, status=400)

    comment = form.save(commit=False)
    comment.post = post

    parent_id = form.cleaned_data.get('parent_id')
    if parent_id:
        parent_comment = Comment.objects.filter(pk=parent_id, post=post).first()
        if parent_comment:
            comment.parent = parent_comment

    is_admin_or_mod = user and (user.is_staff or user.is_superuser)

    if user:
        comment.user = user
        comment.author_name = user.get_full_name() or user.username
        comment.author_email = user.email

    if is_admin_or_mod:
        comment.is_approved = True
    elif post.moderate_comments:
        comment.is_approved = False
    else:
        comment.is_approved = True

    comment.save()

    new_key = CaptchaStore.generate_key()
    new_image_url = captcha_image_url(new_key)

    html_snippet = render_to_string(
        'waggylabs/components/comment_single.html',
        {
            'comment': comment,
            'page': post,
            'is_pending_moderation': not comment.is_approved,
        },
        request=request
    )

    return JsonResponse({
        'success': True,
        'html': html_snippet,
        'is_pending_moderation': not comment.is_approved,
        'message': _('Your comment is awaiting moderation and will disappear on page reload until approved by a moderator.') if not comment.is_approved else '',
        'new_captcha': {
            'key': new_key,
            'image_url': new_image_url,
        }
    })


WAGTAIL_ADMIN_BASE_URL = getattr(settings, 'WAGGYLABS_WAGTAIL_ADMIN_BASE_URL', 'admin/')
class RobotsView(TemplateView):
    content_type = 'text/plain'
    template_name = 'robots.txt'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        request = context['view'].request
        context['waggylabs_site'] = Site.find_for_request(request)
        # context['waggylabs_admin_url'] = WAGTAIL_ADMIN_BASE_URL
        return context
