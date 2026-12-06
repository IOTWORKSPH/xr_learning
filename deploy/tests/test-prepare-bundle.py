"""Regression check for Windows-safe committed deployment bundles."""
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest


class BundleTests(unittest.TestCase):
    def test_committed_bundle_lf_and_secret_exclusion(self):
        project = Path(__file__).resolve().parents[2]
        temporary = project / '.tmp'
        temporary.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=temporary) as folder:
            parent = Path(folder)
            repo = parent / 'repo'
            (repo / 'deploy').mkdir(parents=True)
            shutil.copyfile(project / 'deploy/prepare_bundle.py', repo / 'deploy/prepare_bundle.py')
            (repo / '.gitignore').write_text('.env\n.tmp/\n', encoding='utf-8')
            (repo / 'README.md').write_text('Committed source', encoding='utf-8')
            (repo / '.env').write_text('PRIVATE_TEST_SECRET=excluded', encoding='utf-8')
            (repo / '.tmp').mkdir()
            (repo / '.tmp/private-key').write_text('excluded private fixture', encoding='utf-8')
            key = parent / 'fixture.pub'
            key.write_text('ssh-ed25519 fixture-for-packaging-only test\n', encoding='utf-8')

            def git(*args):
                return subprocess.check_output(['git', *args], cwd=repo).decode().strip()

            git('init', '-q')
            git('add', '.')
            git('-c', 'user.name=Bundle Test', '-c', 'user.email=bundle@example.invalid', 'commit', '-qm', 'Fixture')
            sha = git('rev-parse', 'HEAD')
            output = parent / 'bundle'
            command = [sys.executable, str(repo / 'deploy/prepare_bundle.py'), '--public-key', str(key), '--output', str(output)]
            subprocess.run(command, cwd=repo, check=True, capture_output=True)
            self.assertEqual((output / 'release-id').read_bytes(), f'{sha}-0-1\n'.encode())
            self.assertTrue((output / 'prepare_bundle.py').is_file())
            with tarfile.open(output / 'release.tar.gz') as archive:
                names = archive.getnames()
                self.assertIn('README.md', names)
                self.assertNotIn('.env', names)
                self.assertFalse(any(name.startswith('.tmp/') for name in names))
            # Refuse accidental overwrites and uncommitted source changes.
            self.assertNotEqual(subprocess.run(command, cwd=repo, capture_output=True).returncode, 0)
            (repo / 'README.md').write_text('Uncommitted change', encoding='utf-8')
            command[-1] = str(parent / 'dirty-bundle')
            self.assertNotEqual(subprocess.run(command, cwd=repo, capture_output=True).returncode, 0)


if __name__ == '__main__':
    unittest.main()
