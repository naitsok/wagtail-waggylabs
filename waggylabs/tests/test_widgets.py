from django.test import TestCase

from waggylabs.widgets import (
    ColorInput,
    IconInput,
    DisabledOptionSelect,
    BOOTSTRAP_ICONS,
)


class WidgetsTests(TestCase):
    def test_color_input_build_attrs(self):
        """ColorInput injects Stimulus color controller data attributes into HTML element attrs."""
        widget = ColorInput(theme='pill', theme_mode='dark')
        attrs = widget.build_attrs({'name': 'theme_color'})
        self.assertEqual(attrs['data-controller'], 'color')
        self.assertEqual(attrs['data-color-theme-value'], 'pill')
        self.assertEqual(attrs['data-color-theme-mode-value'], 'dark')

    def test_icon_input_build_attrs(self):
        """IconInput injects Stimulus icon controller data attributes into HTML element attrs."""
        widget = IconInput()
        attrs = widget.build_attrs({'name': 'header_icon'})
        self.assertEqual(attrs['data-controller'], 'icon')
        self.assertIn('data-icon-icons-value', attrs)

    def test_bootstrap_icons_dict(self):
        """BOOTSTRAP_ICONS contains icon mappings."""
        self.assertIn('alarm', BOOTSTRAP_ICONS)
        self.assertEqual(BOOTSTRAP_ICONS['alarm'], 'bi bi-alarm')

    def test_disabled_option_select(self):
        """DisabledOptionSelect widget instantiates properly with choice options."""
        widget = DisabledOptionSelect(choices=[('opt1', 'Option 1'), ('opt2', 'Option 2')])
        self.assertEqual(len(widget.choices), 2)
