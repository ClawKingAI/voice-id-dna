"""Verify generated launch instructions without registering a service."""
from datetime import datetime
import json
import os
from pathlib import Path
import plistlib
import shlex
import subprocess
from tempfile import TemporaryDirectory
import unittest

from voiceid import schedule, weekly


@unittest.skipUnless(os.name == 'posix', 'POSIX scheduling only')
class ScheduleTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.home = self.root / "Writer's & 50% $(false)"
        self.home.mkdir(mode=0o700)
        self.status = self.home / 'weekly-status.json'

    def plan(self, **kwargs):
        return schedule.plan(self.home, 'customer', **kwargs)

    def arguments(self):
        return plistlib.loads(self.plan()['plist'].encode())['ProgramArguments']

    def launch(self, args, expected=0):
        proc = subprocess.run(args, cwd=self.root, capture_output=True, timeout=15,
                              env={**os.environ, 'PYTHONPATH': str(self.root)})
        self.assertEqual(proc.returncode, expected)
        self.assertEqual((proc.stdout, proc.stderr), (b'', b''))

    def test_plist_and_cron_agree_and_do_not_activate(self):
        job = self.plan()
        self.assertEqual(job, self.plan())
        self.assertEqual(list(self.home.iterdir()), [])
        config = plistlib.loads(job['plist'].encode())
        self.assertNotIn('KeepAlive', config)
        self.assertNotIn('RunAtLoad', config)
        self.assertEqual(config['Umask'], 0o077)
        self.assertEqual(config['Label'], job['label'])
        self.assertNotIn('Writer', job['label'])
        self.assertEqual(config['StartCalendarInterval'], {'Hour': 9, 'Minute': 0, 'Weekday': 1})
        args = config['ProgramArguments']
        self.assertTrue(Path(args[0]).is_absolute())
        self.assertIn('-I', args)
        self.assertEqual(args[-2:], [str(self.home), 'customer'])
        self.assertTrue(job['cron'].startswith('0 9 * * 1 '))
        self.assertIn(r'\%', job['cron'])
        command = job['cron'].split(maxsplit=5)[5].replace(r'\%', '%')
        self.assertEqual(shlex.split(command)[:len(args)], args)
        self.assertEqual(self.plan(day='Sunday', hour=23)['label'], job['label'])
        self.assertTrue(self.plan(day='Sunday', hour=23)['cron'].startswith('0 23 * * 0 '))
        other = schedule.plan(self.root, 'customer')
        self.assertNotEqual(other['label'], job['label'])

    def test_run_outside_checkout_with_no_output_or_auto_approval(self):
        (self.root / 'voiceid.py').write_text("raise RuntimeError('unexpected import')")
        args = self.arguments()
        edits = self.home / 'edits.jsonl'
        edits.write_text(''.join(json.dumps({'register': 'customer', 'before': 'Utilize '+term,
                                              'after': 'Use '+term})+'\n' for term in ('clay', 'paint')))
        self.launch(args)
        receipt = json.loads(self.status.read_text())
        self.assertTrue(receipt['ok'])
        self.assertIsNotNone(datetime.fromisoformat(receipt['timestamp']).tzinfo)
        self.assertEqual(receipt['pending'], 1)
        self.assertEqual(receipt['checked_finals'], 2)
        self.assertEqual(receipt['active_conflicts'], 0)
        self.assertEqual(receipt['revision'], 0)
        self.assertEqual(self.status.stat().st_mode & 0o777, 0o600)
        self.assertNotIn('Utilize', self.status.read_text())
        self.assertNotIn('Writer', self.status.read_text())
        self.assertEqual(weekly.active(self.home)['rules'], [])
        previous = (self.home / 'weekly.json').read_bytes()
        self.launch(args)
        self.assertEqual((self.home / 'weekly.json').read_bytes(), previous)
        edits.write_text('private invalid text')
        self.launch(args, 1)
        failure = json.loads(self.status.read_text())
        self.assertFalse(failure['ok'])
        self.assertIsNone(failure['pending'])
        self.assertNotIn('private invalid text', self.status.read_text())
        self.assertEqual((self.home / 'weekly.json').read_bytes(), previous)

    def test_refuse_untrusted_inputs(self):
        for kwargs in [{'hour': -1}, {'hour': True}, {'hour': 24}, {'day': 'bad'}, {'day': None}]:
            self.assertRaises(ValueError, self.plan, **kwargs)
        self.assertRaises(ValueError, schedule.plan, self.home, 'invalid;whoami')
        self.assertRaises(ValueError, schedule.plan, self.home / 'absent', 'customer')
        bad = self.root / 'bad\nname'
        bad.mkdir()
        self.assertRaises(ValueError, schedule.plan, bad, 'customer')
        self.home.chmod(0o777)
        self.assertRaises(ValueError, self.plan)

    def test_substituted_location_and_receipt_fail_closed(self):
        args = self.arguments()
        outside = self.root / 'elsewhere'
        outside.write_text('keep')
        self.status.symlink_to(outside)
        self.assertRaises(ValueError, self.plan)
        self.launch(args, 1)
        self.assertEqual(outside.read_text(), 'keep')
        self.status.unlink()
        self.status.write_text('unrelated')
        self.assertRaises(ValueError, self.plan)
        self.launch(args, 1)
        self.assertEqual(self.status.read_text(), 'unrelated')
        moved = self.root / 'moved'
        self.home.rename(moved)
        self.home.symlink_to(moved, target_is_directory=True)
        self.assertRaises(ValueError, self.plan)
        self.launch(args, 1)
        self.assertEqual(list(moved.iterdir()), [moved / self.status.name])

    def test_review_after_an_edit_and_owner_decision(self):
        args = self.arguments()
        for item in ('a plate', 'a bowl'):
            weekly.correct(self.home, 'customer', f'Kindly bring {item}.', f'Please bring {item}.')
        self.launch(args)
        proposed = weekly.run(self.home, 'customer')
        rule = proposed['rules'][0]
        weekly.review(self.home, proposed['candidate_id'], {rule['id']: True})
        weekly.correct(self.home, 'customer', 'Say hello.', 'Kindly say hello.')
        self.launch(args)
        report = json.loads(self.status.read_text())
        self.assertEqual(report['revision'], 1)
        self.assertEqual(report['pending'], 0)
        self.assertEqual(report['active_conflicts'], 1)
        self.assertEqual(report['checked_finals'], 3)
        self.assertEqual(len(weekly.active(self.home)['rules']), 1)

    def test_direct_execution_and_failure_record(self):
        before = Path.cwd()
        self.assertTrue(schedule.execute(self.home, 'customer'))
        self.assertEqual(json.loads(self.status.read_text())['pending'], 0)
        self.assertFalse(schedule.execute(self.home, 'social'))
        self.assertFalse(json.loads(self.status.read_text())['ok'])
        self.assertEqual(Path.cwd(), before)
