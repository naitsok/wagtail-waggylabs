from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('waggylabs', '0005_add_badge_style_settings'),
    ]

    operations = [
        migrations.AddField(
            model_name='postpage',
            name='comment_button_style',
            field=models.CharField(
                choices=[
                    ('btn-primary', 'Primary (Blue)'),
                    ('btn-secondary', 'Secondary (Gray)'),
                    ('btn-success', 'Success (Green)'),
                    ('btn-danger', 'Danger (Red)'),
                    ('btn-warning', 'Warning (Yellow)'),
                    ('btn-info', 'Info (Cyan)'),
                    ('btn-dark', 'Dark'),
                    ('btn-outline-primary', 'Outline Primary'),
                    ('btn-outline-secondary', 'Outline Secondary'),
                    ('btn-outline-success', 'Outline Success'),
                    ('btn-outline-danger', 'Outline Danger'),
                    ('btn-outline-warning', 'Outline Warning'),
                    ('btn-outline-info', 'Outline Info'),
                    ('btn-outline-dark', 'Outline Dark'),
                ],
                default='btn-primary',
                help_text='Bootstrap button style for the Post Comment and Submit Reply buttons.',
                max_length=30,
                verbose_name='Comment button style',
            ),
        ),
    ]
