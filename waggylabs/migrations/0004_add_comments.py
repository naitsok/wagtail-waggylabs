from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('waggylabs', '0003_alter_waggylabssettings_navbar_active_link_color_and_more'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name='postpage',
            name='enable_comments',
            field=models.BooleanField(
                default=True,
                help_text='Enable or disable comments for this post.',
                verbose_name='Enable comments',
            ),
        ),
        migrations.AddField(
            model_name='postpage',
            name='moderate_comments',
            field=models.BooleanField(
                default=True,
                help_text='Require moderator approval before comments are published.',
                verbose_name='Moderate comments',
            ),
        ),
        migrations.AddField(
            model_name='postpage',
            name='require_comment_email',
            field=models.BooleanField(
                default=True,
                help_text='Require email address for anonymous comments.',
                verbose_name='Require email',
            ),
        ),
        migrations.CreateModel(
            name='Comment',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('author_name', models.CharField(blank=True, max_length=100, verbose_name='Author name')),
                ('author_email', models.EmailField(blank=True, max_length=254, verbose_name='Author email')),
                ('content', models.TextField(verbose_name='Message')),
                ('is_approved', models.BooleanField(default=True, help_text='Designates whether this comment is approved and visible on the site.', verbose_name='Is approved')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Created at')),
                ('parent', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='replies', to='waggylabs.comment', verbose_name='Parent comment')),
                ('post', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='comments', to='waggylabs.postpage', verbose_name='Post page')),
                ('user', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='waggylabs_comments', to=settings.AUTH_USER_MODEL, verbose_name='User')),
            ],
            options={
                'verbose_name': 'Comment',
                'verbose_name_plural': 'Comments',
                'ordering': ['created_at'],
            },
        ),
    ]
