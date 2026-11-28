from django.test import SimpleTestCase
import markdown


class MarkdownExtensionTests(SimpleTestCase):
    def render_md(self, text):
        return markdown.markdown(text, extensions=['waggylabs.extensions.markdown'])

    def test_escaped_dollar_sign_not_treated_as_math(self):
        html = self.render_md(r'Price is \$10 and \$20.')
        self.assertIn('Price is $10 and $20.', html)
        self.assertNotIn(r'\(', html)

    def test_inline_math_dollar_syntax(self):
        html = self.render_md('Energy is $E = mc^2$.')
        self.assertIn(r'<span>\(E = mc^2\)</span>', html)

    def test_block_math_begin_end_syntax(self):
        html = self.render_md(r'\begin{equation}a^2 + b^2 = c^2\end{equation}')
        self.assertIn(r'<p>\begin{equation}a^2 + b^2 = c^2\end{equation}</p>', html)

    def test_strikethrough_syntax(self):
        html = self.render_md('This is ~~deprecated~~ text.')
        self.assertIn('<s>deprecated</s>', html)

    def test_emoji_postprocessor(self):
        html = self.render_md('Great job :rocket:')
        self.assertIn('🚀', html)
