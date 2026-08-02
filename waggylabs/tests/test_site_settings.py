from django.core.exceptions import ValidationError
from django.test import TestCase

from wagtail.models import Page, Site

from waggylabs.models.site_settings import WaggyLabsSettings


class WaggyLabsSettingsTests(TestCase):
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

    def test_settings_defaults(self):
        """Test default field values for WaggyLabsSettings for site."""
        settings = WaggyLabsSettings.for_site(self.site)
        self.assertTrue(settings.show_site_name)
        self.assertEqual(settings.site_name_alignment, 'after_title')
        self.assertEqual(settings.menu_max_levels, 1)
        self.assertEqual(settings.search_results_per_page, 10)
        self.assertEqual(settings.content_width, 'medium')
        self.assertFalse(settings.constant_content_width)
        self.assertTrue(settings.search_in_menu)

    def test_settings_update_and_persistence(self):
        """Test modifying and persisting settings attributes."""
        settings = WaggyLabsSettings.for_site(self.site)
        settings.site_slogan = "Coding & AI Labs"
        settings.show_site_name = False
        settings.content_width = "wide"
        settings.search_results_per_page = 20
        settings.save()

        saved_settings = WaggyLabsSettings.for_site(self.site)
        self.assertEqual(saved_settings.site_slogan, "Coding & AI Labs")
        self.assertFalse(saved_settings.show_site_name)
        self.assertEqual(saved_settings.content_width, "wide")
        self.assertEqual(saved_settings.search_results_per_page, 20)

    def test_settings_navbar_links_streamfield(self):
        """Test navbar_links StreamField block saving and loading."""
        settings = WaggyLabsSettings.for_site(self.site)
        settings.navbar_links = [
            ('external_link', {
                'link': 'https://github.com',
                'text': 'GitHub',
                'icon': '',
                'icon_location': 'left',
                'style': ''
            })
        ]
        settings.save()

        saved = WaggyLabsSettings.for_site(self.site)
        self.assertEqual(len(saved.navbar_links), 1)
        self.assertEqual(saved.navbar_links[0].block_type, 'external_link')

    def test_settings_footer_streamfield(self):
        """Test footer StreamField block saving and loading."""
        settings = WaggyLabsSettings.for_site(self.site)
        settings.footer = [
            ('link_list', {
                'header': 'Community Links',
                'header_icon': '',
                'header_icon_location': 'left',
                'col_offset': '',
                'col_width': 'col-lg-2',
                'item': {
                    'link_list_style': '',
                    'link_style': '',
                    'text_wrap': '',
                    'items': []
                }
            })
        ]
        settings.save()

        saved = WaggyLabsSettings.for_site(self.site)
        self.assertEqual(len(saved.footer), 1)
        self.assertEqual(saved.footer[0].block_type, 'link_list')

    def test_settings_validators(self):
        """Test MinValueValidator on menu_max_levels and search_results_per_page."""
        settings = WaggyLabsSettings.for_site(self.site)
        settings.menu_max_levels = 0
        settings.search_results_per_page = 0

        with self.assertRaises(ValidationError):
            settings.full_clean()

    def test_settings_site_icon_and_branding(self):
        """Test attaching site_icon image and configuring paginator options."""
        from django.core.files.uploadedfile import SimpleUploadedFile
        from wagtail.images.models import Image

        gif_bytes = b'GIF89a\x01\x00\x01\x00\x80\x00\x00\xff\xff\xff\x00\x00\x00!\xf9\x04\x01\x00\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;'
        test_file = SimpleUploadedFile("test_logo.gif", gif_bytes, content_type="image/gif")
        image = Image.objects.create(title="Test Brand Logo", file=test_file)

        settings = WaggyLabsSettings.for_site(self.site)
        settings.site_icon = image
        settings.paginator_alignment = "justify-content-start"
        settings.paginator_size = "pagination-sm"
        settings.first_page_text = "First"
        settings.last_page_text = "Last"
        settings.save()

        saved = WaggyLabsSettings.for_site(self.site)
        self.assertEqual(saved.site_icon, image)
        self.assertEqual(saved.paginator_alignment, "justify-content-start")
        self.assertEqual(saved.paginator_size, "pagination-sm")
        self.assertEqual(saved.first_page_text, "First")
