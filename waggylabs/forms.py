from django import forms
from django.utils.translation import gettext_lazy as _

from wagtail.admin.forms.auth import LoginForm

from captcha.fields import CaptchaField

from waggylabs.models.comment import Comment


class CaptchaLoginForm(LoginForm):
    """Adds captcha field to wagtail admin login form."""

    def __init__(self, request=None, *args, **kwargs):
        super().__init__(request=request, *args, **kwargs)
        self.fields['captcha'] = CaptchaField()
        self.fields['captcha'].widget.attrs['placeholder'] = _('Solve me')


class CommentForm(forms.ModelForm):
    """Form for posting comments with Captcha and user identity support."""
    captcha = CaptchaField(required=False)
    parent_id = forms.IntegerField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = Comment
        fields = ['author_name', 'author_email', 'content']
        widgets = {
            'author_name': forms.TextInput(attrs={
                'class': 'form-control mb-2',
                'placeholder': _('Your Name'),
                'data-comments-target': 'authorName',
            }),
            'author_email': forms.EmailInput(attrs={
                'class': 'form-control mb-2',
                'placeholder': _('Your Email'),
                'data-comments-target': 'authorEmail',
            }),
            'content': forms.Textarea(attrs={
                'class': 'form-control mb-2',
                'rows': '3',
                'placeholder': _('Write a comment (Markdown and equations supported)...'),
                'data-comments-target': 'input',
            }),
        }

    def __init__(self, post=None, user=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.post = post
        self.user = user

        # Captcha is required for anonymous and non-staff users
        is_staff_or_mod = user and (user.is_staff or user.is_superuser)
        if not is_staff_or_mod:
            self.fields['captcha'].required = True

        # Check if email is explicitly required by post settings
        if post and post.require_comment_email and not (user and user.is_authenticated):
            self.fields['author_email'].required = True

        # Authenticated users don't need manual name/email input
        if user and user.is_authenticated:
            self.fields['author_name'].required = False
            self.fields['author_email'].required = False