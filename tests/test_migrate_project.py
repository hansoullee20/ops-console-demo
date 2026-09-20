import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from scripts import migrate_project as mp


def git(repo: Path, *args: str) -> str:
    p = subprocess.run(['git', *args], cwd=repo, text=True, capture_output=True, check=True)
    return p.stdout.strip()


def init_repo(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    git(path, 'init')
    git(path, 'config', 'user.email', 'test@example.com')
    git(path, 'config', 'user.name', 'Test')
    (path/'VERSION').write_text('0.3.2-alpha.1\n')
    (path/'base.txt').write_text('base\n')
    git(path,'add','VERSION','base.txt')
    git(path,'commit','-m','base')


class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.dest = self.root/'dest'
        init_repo(self.dest)
        self.src = self.root/'src'
        self.src.mkdir()
        (self.src/'a.txt').write_text('hello')

    def tearDown(self):
        self.tmp.cleanup()

    def test_directory_plan_inventory_and_no_destination_payload_mutation(self):
        before = sorted(p.relative_to(self.dest).as_posix() for p in self.dest.rglob('*'))
        plan = mp.build_plan(self.src, self.dest)
        after = sorted(p.relative_to(self.dest).as_posix() for p in self.dest.rglob('*'))
        self.assertEqual(before, after)
        self.assertEqual(plan['PLAN_STATUS'], 'READY_TO_APPLY')
        self.assertEqual(plan['FILES_INCLUDED'],1)
        self.assertEqual(plan['FILES'][0]['path'],'a.txt')

    def test_git_source_tracks_only_tracked_and_reports_untracked(self):
        shutil.rmtree(self.src)
        init_repo(self.src)
        (self.src/'tracked.bin').write_bytes(b'\x00\xff')
        git(self.src,'add','tracked.bin'); git(self.src,'commit','-m','tracked')
        (self.src/'untracked.txt').write_text('u')
        plan=mp.build_plan(self.src,self.dest)
        paths=[f['path'] for f in plan['FILES']]
        self.assertIn('tracked.bin',paths)
        self.assertIn('untracked.txt',plan['UNTRACKED_FILES'])
        self.assertNotIn('untracked.txt',paths)

    def test_exclusions_recorded(self):
        (self.src/'node_modules').mkdir(); (self.src/'node_modules'/'x.js').write_text('x')
        (self.src/'__pycache__').mkdir(); (self.src/'__pycache__'/'x.pyc').write_bytes(b'x')
        p=mp.build_plan(self.src,self.dest)
        self.assertIn('node_modules/',p['EXCLUDED_PATHS'])
        self.assertIn('__pycache__/',p['EXCLUDED_PATHS'])

    def test_suspicious_env_blocks(self):
        (self.src/'.env').write_text('SECRET=x')
        p=mp.build_plan(self.src,self.dest)
        self.assertEqual(p['PLAN_STATUS'],'BLOCKED')
        self.assertIn('.env',p['SUSPICIOUS_PATHS'])
        os.remove(self.src/'.env')
        (self.src/'.env.example').write_text('SECRET=')
        p=mp.build_plan(self.src,self.dest)
        self.assertEqual(p['PLAN_STATUS'],'READY_TO_APPLY')

    def test_zip_inventory_and_binary(self):
        z=self.root/'source.zip'
        with zipfile.ZipFile(z,'w') as a:
            a.writestr('docs/a.txt','a')
            a.writestr('bin/data.bin',b'\x00\xff\x10')
        p=mp.build_plan(z,self.dest)
        self.assertEqual(p['PLAN_STATUS'],'READY_TO_APPLY')
        self.assertEqual([x['path'] for x in p['FILES']],['bin/data.bin','docs/a.txt'])

    def test_zip_traversal_blocked(self):
        z=self.root/'traversal.zip'
        with zipfile.ZipFile(z,'w') as a: a.writestr('../evil.txt','x')
        p=mp.build_plan(z,self.dest)
        self.assertEqual(p['PLAN_STATUS'],'BLOCKED')
        self.assertTrue(p['BLOCKERS'])

    def test_zip_absolute_path_blocked(self):
        z=self.root/'absolute.zip'
        with zipfile.ZipFile(z,'w') as a: a.writestr('/absolute.txt','x')
        p=mp.build_plan(z,self.dest)
        self.assertEqual(p['PLAN_STATUS'],'BLOCKED')
        self.assertTrue(p['BLOCKERS'])

    def test_zip_symlink_like_blocked(self):
        z=self.root/'link.zip'
        info=zipfile.ZipInfo('link')
        info.create_system=3
        info.external_attr=(stat.S_IFLNK|0o777)<<16
        with zipfile.ZipFile(z,'w') as a: a.writestr(info,'target')
        p=mp.build_plan(z,self.dest)
        self.assertEqual(p['PLAN_STATUS'],'BLOCKED')

    def test_collision_blocks_plan(self):
        target=self.dest/'archive'/'pre_template_source'; target.mkdir(parents=True)
        p=mp.build_plan(self.src,self.dest)
        self.assertEqual(p['PLAN_STATUS'],'BLOCKED')
        self.assertTrue(p['COLLISIONS'])

    def test_plan_order_and_source_checksum(self):
        (self.src/'z').write_text('z'); (self.src/'b').write_text('b')
        p=mp.build_plan(self.src,self.dest)
        self.assertEqual([f['path'] for f in p['FILES']], sorted(f['path'] for f in p['FILES']))
        self.assertRegex(p['SOURCE_SHA256'], r'^[0-9a-f]{64}$')
        self.assertRegex(p['PLAN_HASH'], r'^[0-9a-f]{64}$')

    def _plan_path(self, plan):
        path=self.root/'plan.json'; mp.write_plan(plan,path); return path

    def test_apply_binary_roundtrip_and_provenance(self):
        (self.src/'data.bin').write_bytes(b'\x00\x01\xffabc')
        plan=mp.build_plan(self.src,self.dest)
        provenance=mp.apply_plan(self._plan_path(plan),self.dest)
        target=self.dest/'archive'/'pre_template_source'/'data.bin'
        self.assertEqual(target.read_bytes(), b'\x00\x01\xffabc')
        record=json.loads(provenance.read_text())
        expected=next(f['sha256'] for f in plan['FILES'] if f['path']=='data.bin')
        actual=next(f['sha256'] for f in record['files'] if f['path']=='data.bin')
        self.assertEqual(expected,actual)
        self.assertEqual(record['result_status'],'SUCCESS')

    def test_source_changed_after_plan_rejected(self):
        p=mp.build_plan(self.src,self.dest); path=self._plan_path(p)
        (self.src/'a.txt').write_text('changed')
        with self.assertRaises(mp.MigrationError): mp.apply_plan(path,self.dest)

    def test_destination_identity_changed_after_plan_rejected(self):
        p=mp.build_plan(self.src,self.dest); path=self._plan_path(p)
        (self.dest/'drift.txt').write_text('drift')
        git(self.dest,'add','drift.txt'); git(self.dest,'commit','-m','destination drift')
        with self.assertRaises(mp.MigrationError): mp.apply_plan(path,self.dest)

    def test_apply_collision_rejected(self):
        p=mp.build_plan(self.src,self.dest); path=self._plan_path(p)
        (self.dest/'archive'/'pre_template_source').mkdir(parents=True)
        with self.assertRaises(mp.MigrationError): mp.apply_plan(path,self.dest)

    def test_partial_copy_failure_rolls_back_and_never_reports_success(self):
        p=mp.build_plan(self.src,self.dest); path=self._plan_path(p)
        real=shutil.copytree
        def fail(src,dst,*a,**kw):
            Path(dst).mkdir(parents=True)
            raise OSError('copy failed')
        with mock.patch.object(mp.shutil,'copytree',side_effect=fail):
            with self.assertRaises(OSError): mp.apply_plan(path,self.dest)
        self.assertFalse((self.dest/'archive'/'pre_template_source').exists())

    def test_git_metadata_and_unplanned_file_not_imported(self):
        shutil.rmtree(self.src); init_repo(self.src)
        (self.src/'tracked.txt').write_text('t'); git(self.src,'add','tracked.txt'); git(self.src,'commit','-m','t')
        (self.src/'unplanned.txt').write_text('u')
        p=mp.build_plan(self.src,self.dest); path=self._plan_path(p)
        mp.apply_plan(path,self.dest)
        target=self.dest/'archive'/'pre_template_source'
        self.assertFalse((target/'.git').exists())
        self.assertFalse((target/'unplanned.txt').exists())
        self.assertTrue((target/'tracked.txt').exists())


    def test_direct_cli_plan_and_apply(self):
        scripts_dir = self.dest / 'scripts'
        scripts_dir.mkdir()
        repo_root = Path(__file__).resolve().parents[1]
        shutil.copy2(repo_root / 'scripts' / 'migrate_project.py', scripts_dir / 'migrate_project.py')
        shutil.copy2(repo_root / 'scripts' / 'workspace_safety.py', scripts_dir / 'workspace_safety.py')
        plan_path = self.root / 'cli-plan.json'

        plan_proc = subprocess.run(
            [
                sys.executable,
                str(scripts_dir / 'migrate_project.py'),
                'plan',
                '--source',
                str(self.src),
                '--output',
                str(plan_path),
            ],
            cwd=self.dest,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(plan_proc.returncode, 0, plan_proc.stderr + plan_proc.stdout)
        self.assertTrue(plan_path.exists())
        self.assertIn('PLAN_STATUS=READY_TO_APPLY', plan_proc.stdout)

        apply_proc = subprocess.run(
            [
                sys.executable,
                str(scripts_dir / 'migrate_project.py'),
                'apply',
                '--plan',
                str(plan_path),
            ],
            cwd=self.dest,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(apply_proc.returncode, 0, apply_proc.stderr + apply_proc.stdout)
        self.assertIn('MIGRATION_RESULT=SUCCESS', apply_proc.stdout)
        self.assertEqual(
            (self.dest / 'archive' / 'pre_template_source' / 'a.txt').read_text(),
            'hello',
        )



if __name__=='__main__': unittest.main()
