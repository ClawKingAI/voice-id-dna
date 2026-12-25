import json
import unittest
from pathlib import Path
from voiceid.ingest import load
from voiceid.profile import build, compare, explain, split, summary

EXAMPLES = Path(__file__).resolve().parent.parent / 'examples'


def docs(items):
    return [dict(id='s%05d'%i, text=t, register='general', group='', date='',
                 role='train', locator='essay%d.txt'%i) for i, t in enumerate(items)]


class ProfileTests(unittest.TestCase):
    def test_prevents_train_holdout_overlap(self):
        rows = docs(['My cat is green.', 'My CAT is green!', 'My book.',
                     'An appendix for a new book.', 'Unique paper.'])
        rows[1].update(role='holdout')
        rows[2].update(group='work1')
        rows[3].update(group='work1', role='holdout')
        train, reserved, skips = split(rows)
        self.assertEqual([r['text'] for r in train], ['Unique paper.'])
        self.assertEqual(len(reserved), 2)
        self.assertEqual(sum(skips.values()), 2)

    def test_near_duplicate(self):
        text='The child counted every familiar face in our classroom before sitting down beside the last pupil to arrive today in the hall.'
        train, _, _ = split(docs([text,text.replace('today','yesterday')]))
        self.assertEqual(len(train),1)

    def test_unusable(self):
        with self.assertRaises(ValueError):
            build(docs(['???']), {})
        with self.assertRaises(ValueError):
            build([dict(docs(['hello'])[0], role='holdout')], {})

    def test_register_isolation_and_privacy(self):
        rows, skips=load(EXAMPLES/'studio.jsonl')
        public, private = build(rows, skips)
        self.assertEqual(len(public['registers']),4)
        self.assertEqual(public['training'],32)
        self.assertEqual(private['validation']['tested'],8)
        self.assertEqual(len(private['validation']['rows']),8)
        self.assertEqual(public, build([r for r in rows if r['role']=='train'], skips)[0])
        self.assertIn('customer',summary(public))
        self.assertIn('s00001',explain(public,private))
        for text in [json.dumps(public),summary(public)]:
            for phrase in ['kiln','studio.jsonl','s00001','pottery','handle?']:
                self.assertNotIn(phrase,text)
        result=compare(public,'social',rows[0]['text'])
        self.assertIn('findings',result)
        with self.assertRaises(ValueError):
            compare(public,'missing','hi')
        with self.assertRaises(ValueError):
            compare(public,'customer','!!!')

    def test_low_evidence(self):
        public, private = build(docs(['A sentence.']), {})
        self.assertEqual(public['registers']['general']['strength'],'sparse')
        self.assertFalse(compare(public,'general','Do not overreach!')['findings'])
        self.assertEqual(private['validation']['tested'],0)
        self.assertIn('sparse',summary(public))
        self.assertIn('general',explain(public,private))

    def test_unseen_context(self):
        rows=docs(['one document only.','Another text, here.'])
        public,private=build([rows[0],dict(rows[1],role='holdout',register='essay')],{})
        self.assertEqual(private['validation']['untested'],1)
        self.assertIn('general',summary(public,'general'))
        with self.assertRaises(ValueError):
            summary(public,'absent')

    def test_shift_over_time(self):
        rows=[dict(d,date=f'2025-02-{i+1:02d}') for i,d in enumerate(docs(
            ['A '+str(i)+'.' for i in range(4)]+['One much longer sentence about different topics in later samples '+str(i) for i in range(4)]))]
        _,priv=build(rows,{})
        self.assertTrue(priv['registers']['general']['drift'])
