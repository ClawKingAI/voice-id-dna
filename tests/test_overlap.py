"""Held-out wording must never be reused in the training partition."""
from unittest import TestCase
from unittest.mock import patch

from voiceid.profile import split


def document(text, role="train", group="", register="essay"):
    return dict(text=text, role=role, group=group, register=register)


def passage(start, length):
    return ' '.join(f'word{i}' for i in range(start, start+length))


class OverlapTests(TestCase):
    def test_long_and_short_in_either_direction(self):
        whole = passage(0, 500)
        for start in (0, 187, 480):
            part = passage(start, 20)
            for original, held in ((whole, part), (part, whole)):
                with self.subTest(start=start, size=len(original)):
                    both = [document(original), document(held, 'holdout', register='speech')]
                    for rows in (both, both[::-1]):
                        train, reserved, skipped = split(rows)
                        self.assertEqual(train, [])
                        self.assertEqual(reserved, [both[1]])
                        self.assertEqual(skipped, {'duplicate_or_excerpt': 1})

    def test_twelve_contiguous_tokens_across_formatting(self):
        held = document('Other words. '+passage(0, 12)+'!', 'holdout')
        copy = document('Different intro. '+passage(0,12).upper().replace(' ', ',\n')+' End.')
        near = document('Different intro. '+passage(0,11)+' End.')
        train, reserved, skipped = split([copy, near, held])
        self.assertEqual(train, [near])
        self.assertEqual(reserved, [held])
        self.assertEqual(skipped, {'duplicate_or_excerpt': 1})

    def test_distinct_documents_and_group_labels(self):
        held = [document(passage(i, 7), 'holdout', group='issue') for i in (0, 7)]
        same_issue = document('Different section, same issue.', group='issue')
        kept = [document(passage(0, 14)), document(passage(0, 12)+' and more.')]
        train, reserved, skipped = split([*held, same_issue, *kept])
        self.assertEqual(train, kept)
        self.assertEqual(reserved, held)
        self.assertEqual(skipped, {'related_to_holdout': 1})

    def test_full_windows_survive_index_flush(self):
        with patch('voiceid.profile._WINDOW_LIMIT', 8):
            held = document(passage(0, 30), 'holdout')
            copies = [document(passage(i, 12)) for i in (0, 7, 8, 15, 16, 18)]
            unrelated = document(passage(150, 12))
            self.assertEqual(split([*copies, unrelated, held]),
                             ([unrelated], [held], {'duplicate_or_excerpt': 6}))
