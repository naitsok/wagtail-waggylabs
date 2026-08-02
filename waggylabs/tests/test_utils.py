from django.test import TestCase
from wagtail.search.query import PlainText, Phrase, And, Or, Boost

from waggylabs.utils import pk_to_markdown, get_tokens_from_query


class UtilsTests(TestCase):
    def test_pk_to_markdown_single_and_multiple_keys(self):
        """pk_to_markdown appends page primary key to LaTeX label, ref, eqref, and cite references."""
        text = r"See \ref{sec1,sec2} and \cite{author2020} or \eqref{eq1}."
        result = pk_to_markdown(text, 42)
        self.assertIn(r"\ref{sec1-42,sec2-42}", result)
        self.assertIn(r"\cite{author2020-42}", result)
        self.assertIn(r"\eqref{eq1-42}", result)

    def test_get_tokens_from_query_plain_text(self):
        """get_tokens_from_query splits PlainText query words into tokens."""
        query = PlainText("quantum physics mechanics")
        tokens = get_tokens_from_query(query)
        self.assertEqual(tokens, ["quantum", "physics", "mechanics"])

    def test_get_tokens_from_query_phrase(self):
        """get_tokens_from_query retains exact phrase string as single token."""
        query = Phrase("general relativity")
        tokens = get_tokens_from_query(query)
        self.assertEqual(tokens, ["general relativity"])

    def test_get_tokens_from_query_nested_and_or_boost(self):
        """get_tokens_from_query recursively extracts tokens from nested query objects."""
        sub1 = PlainText("alpha beta")
        sub2 = Phrase("gamma delta")
        and_query = And([sub1, sub2])
        boosted = Boost(and_query, 2.0)

        tokens = get_tokens_from_query(boosted)
        self.assertEqual(tokens, ["alpha", "beta", "gamma delta"])
