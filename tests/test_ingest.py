"""Input boundaries and source fidelity, using invented local files."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from voiceid.ingest import load


class IntakeTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')
        return path

    def test_directory_routing_source_ids_and_quotes(self):
        self.write('social/a [1].md', '> unattributed\nMy words\n  >> also quoted')
        self.write('b.txt', '\ufeffFirst!\r\n\r\nNext.')
        self.write('readme.pdf', 'not a real pdf')
        self.write('.hidden/non.txt', 'private')
        rows, counts = load(self.root, register='letter')
        self.assertEqual((rows, counts), load(self.root, register='letter'))
        self.assertEqual([r['register'] for r in rows], ['letter', 'social'])
        self.assertEqual([r['text'] for r in rows], ['First!\n\nNext.', 'My words'])
        self.assertEqual(rows[1]['locator'], 'social/a%20%5B1%5D.md')
        self.assertEqual(len({r['id'] for r in rows}), 2)
        for row in rows:
            self.assertRegex(row['id'], r'^[a-zA-Z0-9]+$')
            self.assertEqual((row['date'], row['group'], row['role']), ('', '', 'train'))
        self.assertEqual(counts['unsupported'], 1)
        self.assertEqual(counts['blockquote_lines'], 2)

    def test_structured_fields_and_author_control(self):
        path = self.write('a.jsonl', '\n'.join([
            '{"text":"Other","author":"Lou"}', '',
            '{"text":"Title","register":"memo","group":"draft","role":"holdout",'
            '"date":"2024-02-29","author":"Ray","provenance":"original"}',
            '{"text":"Unlabeled"}']))
        with self.assertRaisesRegex(ValueError, 'author'):
            load(path)
        rows, counts = load(path, author='ray')
        self.assertEqual(len(rows), 1)
        self.assertEqual(counts['author'], 2)
        row = rows[0]
        self.assertEqual(row['text'], 'Title')
        self.assertEqual((row['date'], row['group']), ('2024-02-29', 'draft'))
        self.assertEqual((row['role'], row['register']), ('holdout', 'memo'))
        self.assertEqual(row['locator'], 'a.jsonl#3')

    def test_csv_and_provenance(self):
        path = self.write('a.csv', 'text,register,provenance\n"Two, lines\nhere.",post,original\n'
                          'words,book,edited\nwords,book,ai\nwords,book,quote\n'
                          'words,book,reference\nwords,book,unknown\n,book,original')
        rows, counts = load(path)
        self.assertEqual([r['text'] for r in rows], ['Two, lines\nhere.'])
        self.assertEqual(counts, {'provenance': 5, 'empty': 1})
        self.assertEqual(rows[0]['locator'], 'a.csv#2')

    def test_json_shape_and_author_across_files(self):
        self.write('1.json', '{"author":"Amy","text":"Message one."}')
        self.write('2.json', '[{"author":"Bo","text":"Message two."}]')
        with self.assertRaisesRegex(ValueError, 'author'):
            load(self.root)
        self.assertEqual(load(self.root, author='Bo')[0][0]['text'], 'Message two.')

    def test_fb_posts_and_filtering(self):
        data = [
            {'timestamp': 86400, 'title': 'Pat posted', 'data': [
                {'post': 'Café 🌺'.encode().decode('latin1')}, {'post': 'Part two.'}]},
            {'title': 'Pat shared a post.', 'data': [{'post': 'Borrowed'}]},
            {'title': "Pat shared Dana’s photo.", 'data': [{'post': 'Theirs'}]},
            {'data': [{'post': 'Forwarded'}], 'shared_post': True},
            {'timestamp': 97200, 'attachments': [{'data': [{'post': 'Secret'}]}]},
            {'data': [{'post': 'I prefer café.'}]},
        ]
        for export in [data, {'posts': data}]:
            path = self.write('your_posts_1.json', json.dumps(export))
            rows, counts = load(path, register='social')
            self.assertEqual([r['text'] for r in rows], ['Café 🌺\nPart two.', 'I prefer café.'])
            self.assertEqual(rows[0]['date'], '1970-01-02')
            self.assertEqual(rows[0]['register'], 'social')
            self.assertEqual(rows[0]['locator'], 'your_posts_1.json#1')
            self.assertEqual(counts, {'reshare': 3, 'metadata': 1})

    def test_speaker_isolation(self):
        path = self.write('interview.txt', '[00:02] Ann: My answer.\nAnna: Theirs.\n'
                          'unlabeled\n00:01:05.357 ANN: More of mine.\nAnn: > Quoted')
        rows, counts = load(path, speaker='Ann', register='interview')
        self.assertEqual(rows[0]['text'], 'My answer.\nMore of mine.')
        self.assertEqual(counts['speaker_lines'], 2)
        self.assertEqual(counts['blockquote_lines'], 1)
        self.assertEqual(load(path, speaker='Bob')[0], [])

    def test_wordprocessingml(self):
        word = self.root / 'draft.docx'
        with ZipFile(word, 'w') as z:
            z.writestr('word/document.xml',
                       '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                       '<w:body><w:p><w:r><w:t>Hel</w:t><w:t>lo.</w:t><w:br/><w:t>Yep.</w:t></w:r></w:p>'
                       '<w:p><w:r><w:t>More.</w:t></w:r></w:p></w:body></w:document>')
            z.writestr('word/comments.xml', 'Ignore this comment')
        self.assertEqual(load(word)[0][0]['text'], 'Hello.\nYep.\n\nMore.')
        for xml in ['<!DOCTYPE a><a/>', '<broken']:
            with ZipFile(word, 'w') as z:
                z.writestr('word/document.xml', xml)
            with self.assertRaises(ValueError):
                load(word)
        with self.assertRaises(ValueError):
            load(self.write('draft.docx', 'not a zip'))

    def test_reject_invalid_rows_with_no_text_echo(self):
        for name, content in [
            ('a.csv', 'text,text\nHi,private1'), ('a.csv', 'text\n"private1'),
            ('a.csv', 'text\nHi,private1'), ('a.json', '{"text":"private1","text":"copy"}'),
            ('a.json', '{"text":"private1","date":"2025-02-29"}'),
            ('a.json', '{"text":"private1","register":"../../x"}'),
            ('a.json', '{"text":"private1","role":"training"}'),
            ('a.json', '{"text":"private1","author":21}'),
            ('a.json', '{"message":"private1"}'), ('a.json', '["private1"]'),
            ('a.jsonl', '{"text": "private1"'), ('a.jsonl', '{"text": ["private1"]}'),
            ('a.json', '[{"data":[{"post":["private1"]}]}]'),
            ('a.json', '[{"data":[{"post":"private1"}],"timestamp":"x"}]'),
            ('a.txt', 'private1\x00'), ('a.pdf', 'private1'),
        ]:
            with self.subTest(content=content):
                with self.assertRaises(ValueError) as caught:
                    load(self.write(name, content))
                self.assertNotIn('private1', str(caught.exception))

    def test_nested_author_or_provenance_cannot_be_ignored(self):
        path = self.write('a.json', '{"posts":[{"text":"Editor words"}],"provenance":"ai"}')
        with self.assertRaisesRegex(ValueError, 'posts'):
            load(path)

    def test_unsupported_and_ambiguous_author_data(self):
        self.write('a.csv', 'text,author\nMine,Lex\nUnlabeled,')
        with self.assertRaisesRegex(ValueError, 'author'):
            load(self.root)
        files = ['{"posts":true}', '{"data":42}', '{"data":[false]}',
                 '{"text":"a","author":"'+ ('x'*1025)+'"}',
                 '{"data":[{"post":"test"}],"timestamp":999999999999999999999}']
        for contents in files:
            with self.assertRaises(ValueError):
                load(self.write('source.json', contents))

    def test_invalid_json_and_disallowed_word_features(self):
        with self.assertRaises(ValueError):
            load(self.write('d.json', '{"text":"ok", "irrelevant": NaN}'))
        for xml in [None, '<doc/>', '<doc><altChunk /></doc>']:
            with ZipFile(self.root / 't.docx', 'w') as z:
                if xml:
                    z.writestr('word/document.xml', xml)
            with self.assertRaises(ValueError):
                load(self.root / 't.docx')

    def test_track_changes_and_text_boxes_require_manual_review(self):
        for tag in ['del', 'ins', 'txbxContent', 'altChunk']:
            with ZipFile(self.root / 't.docx', 'w') as z:
                z.writestr('word/document.xml',
                           '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                           f'<w:body><w:p><w:{tag}/></w:p></w:body></w:document>')
            with self.assertRaisesRegex(ValueError, 'review'):
                load(self.root / 't.docx')

    def test_unusual_line_breaks_cannot_mix_speakers(self):
        turns = 'Lee: One.\rOther: Another.\u2028Lee: Two.\u0085Other: Three.'
        source = self.write('a.jsonl', json.dumps({'text': turns}))
        samples, counts = load(source, speaker='Lee')
        self.assertEqual(samples[0]['text'], 'One.\nTwo.')
        self.assertEqual(counts['speaker_lines'], 2)

    def test_blank_selector_is_ambiguous(self):
        source = self.write('a.txt', 'Someone: Hi')
        for key in ['speaker', 'author']:
            with self.assertRaises(ValueError):
                load(source, **{key: '  '})

    def test_deep_folder(self):
        self.write('a/' * 13 + 'a.txt', 'ok')
        with self.assertRaisesRegex(ValueError, 'nested'):
            load(self.root)

    def test_total_limits_across_files(self):
        self.write('a.txt', 'ok')
        self.write('b.txt', 'ok')
        with patch('voiceid.ingest.MAX_TOTAL', 3), self.assertRaises(ValueError):
            load(self.root)
        with patch('voiceid.ingest.MAX_ROWS', 1), self.assertRaises(ValueError):
            load(self.root)

    def test_path_and_size_limits(self):
        path = self.write('a.txt', 'hello')
        with self.assertRaises(ValueError):
            load(path, register='X')
        with patch('voiceid.ingest.MAX_FILE', 4), self.assertRaises(ValueError):
            load(path)
        with patch('voiceid.ingest.MAX_TOTAL', 4), self.assertRaises(ValueError):
            load(path)
        with patch('voiceid.ingest.MAX_TEXT', 4), self.assertRaises(ValueError):
            load(path)
        link = self.root / 'x.txt'
        link.symlink_to(path)
        for source in [link, self.root, self.root / 'missing.txt']:
            with self.assertRaises(ValueError):
                load(source)
        path.write_bytes(b'\xff\x00')
        with self.assertRaises(ValueError):
            load(path)
