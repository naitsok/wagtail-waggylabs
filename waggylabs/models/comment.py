from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


from waggylabs.fields import MarkdownField


class Comment(models.Model):
    """Model representing a user comment on a PostPage."""
    post = models.ForeignKey(
        'waggylabs.PostPage',
        on_delete=models.CASCADE,
        related_name='comments',
        verbose_name=_('Post page'),
    )
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='replies',
        verbose_name=_('Parent comment'),
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='waggylabs_comments',
        verbose_name=_('User'),
    )
    author_name = models.CharField(
        max_length=100,
        blank=True,
        verbose_name=_('Author name'),
    )
    author_email = models.EmailField(
        blank=True,
        verbose_name=_('Author email'),
    )
    content = MarkdownField(
        verbose_name=_('Message'),
    )
    is_approved = models.BooleanField(
        default=True,
        verbose_name=_('Is approved'),
        help_text=_('Designates whether this comment is approved and visible on the site.'),
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('Created at'),
    )

    class Meta:
        ordering = ['created_at']
        verbose_name = _('Comment')
        verbose_name_plural = _('Comments')

    def __str__(self):
        return f"Comment by {self.get_author_display()} on {self.post.title}"

    def get_author_display(self):
        """Returns the display name for the comment author."""
        if self.user:
            return self.user.get_full_name() or self.user.username
        return self.author_name or _('Anonymous')

    def is_reply(self):
        """Checks if the comment is a reply to another comment."""
        return self.parent_id is not None

    def save(self, *args, **kwargs):
        """Ensures that replies are at most 1 level deep by linking to the top-level parent."""
        if self.parent and self.parent.parent:
            self.parent = self.parent.parent
        super().save(*args, **kwargs)
