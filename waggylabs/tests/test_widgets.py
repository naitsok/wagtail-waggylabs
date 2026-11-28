from django.test import TestCase, override_settings

from waggylabs.widgets import (
    ColorInput,
    IconInput,
    DisabledOptionSelect,
    MarkdownTextarea,
    TableInput,
    BOOTSTRAP_ICONS,
)
from waggylabs.widgets.code_block import CodeBlockAdapter
from waggylabs.widgets.table_input import TableInputAdapter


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

    def test_markdown_textarea_build_attrs_and_media(self):
        """MarkdownTextarea injects EasyMDE Stimulus attributes and declares JS/CSS media."""
        widget = MarkdownTextarea(min_height="200px", max_height="400px", statusbar="false")
        attrs = widget.build_attrs({'name': 'body'})
        self.assertEqual(attrs['data-controller'], 'easymde')
        self.assertEqual(attrs['data-easymde-min-height-value'], '200px')
        self.assertEqual(attrs['data-easymde-max-height-value'], '400px')
        self.assertEqual(attrs['data-easymde-statusbar-value'], 'false')
        self.assertIn('waggylabs/js/widgets/easymde-controller.js', widget.media._js)
        self.assertIn('waggylabs/css/widgets/easymde-darkmode.css', widget.media._css['all'])

    @override_settings(WAGTAILMARKDOWN={'autodownload_fontawesome': False})
    def test_markdown_textarea_autodownload_fontawesome_setting(self):
        """MarkdownTextarea reflects WAGTAILMARKDOWN.autodownload_fontawesome in data attrs."""
        widget = MarkdownTextarea()
        attrs = widget.build_attrs({'name': 'body'})
        self.assertEqual(attrs['data-easymde-autodownload-value'], 'false')

    def test_table_input_media_and_adapter(self):
        """TableInput declares Handsontable media and TableInputAdapter provides js_args."""
        widget = TableInput(table_options={'minSpareRows': 1})
        self.assertIn('waggylabs/js/widgets/table-input.js', widget.media._js)
        self.assertIn('waggylabs/css/widgets/handsontable-tweaks.css', widget.media._css['all'])

        adapter = TableInputAdapter()
        args = adapter.js_args(widget)
        self.assertEqual(args[0], {'minSpareRows': 1})
        self.assertIn('Table caption', args[1])

    def test_code_block_adapter_media(self):
        """CodeBlockAdapter includes CodeMirror and code-adapter media."""
        adapter = CodeBlockAdapter()
        self.assertIn('waggylabs/vendor/codemirror/codemirror.min.js', adapter.media._js)
        self.assertIn('waggylabs/js/blocks/code-adapter.js', adapter.media._js)
        self.assertIn('waggylabs/vendor/codemirror/codemirror.min.css', adapter.media._css['all'])
