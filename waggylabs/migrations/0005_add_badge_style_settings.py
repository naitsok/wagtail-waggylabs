from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('waggylabs', '0004_add_comments'),
    ]

    operations = [
        migrations.AddField(
            model_name='postpage',
            name='staff_badge_style',
            field=models.CharField(
                choices=[
                    ('bg-primary', 'Primary (Blue)'),
                    ('bg-secondary', 'Secondary (Gray)'),
                    ('bg-success', 'Success (Green)'),
                    ('bg-danger', 'Danger (Red)'),
                    ('bg-warning text-dark', 'Warning (Yellow)'),
                    ('bg-info text-dark', 'Info (Cyan)'),
                    ('bg-dark', 'Dark'),
                    ('none', 'No badge'),
                ],
                default='bg-primary',
                help_text='Bootstrap badge style for staff/admin comments.',
                max_length=30,
                verbose_name='Staff badge style',
            ),
        ),
        migrations.AddField(
            model_name='postpage',
            name='user_badge_style',
            field=models.CharField(
                choices=[
                    ('bg-secondary', 'Secondary (Gray)'),
                    ('bg-primary', 'Primary (Blue)'),
                    ('bg-success', 'Success (Green)'),
                    ('bg-danger', 'Danger (Red)'),
                    ('bg-warning text-dark', 'Warning (Yellow)'),
                    ('bg-info text-dark', 'Info (Cyan)'),
                    ('bg-dark', 'Dark'),
                    ('none', 'No badge'),
                ],
                default='none',
                help_text='Bootstrap badge style for logged-in user comments.',
                max_length=30,
                verbose_name='Registered user badge style',
            ),
        ),
    ]
