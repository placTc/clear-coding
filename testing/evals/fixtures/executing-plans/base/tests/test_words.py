import unittest

from textkit.words import word_count


class WordCountTest(unittest.TestCase):
    def test_counts_words(self):
        self.assertEqual(word_count("one two three"), 3)

    def test_ignores_extra_spaces(self):
        self.assertEqual(word_count("  two   words "), 3)


if __name__ == "__main__":
    unittest.main()
