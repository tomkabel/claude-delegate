"""Exercise a broken bwrap shim and the replacement's read-only mount."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


@unittest.skipUnless(sys.platform == 'linux' and os.access('/usr/bin/bwrap', os.X_OK),
                     'requires Linux system bubblewrap')
class CodexBwrapChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        probe = subprocess.run(['/usr/bin/bwrap', '--ro-bind', '/', '/', '--dev', '/dev',
                                '--proc', '/proc', '--unshare-user', '--argv0', 'probe',
                                '--', '/bin/sh', '-c', 'printf "%s" "$0"'],
                               capture_output=True, text=True, timeout=10)
        if probe.returncode or probe.stdout != 'probe':
            raise unittest.SkipTest('system bubblewrap cannot run with user namespaces here')

    def test_readonly_wrapper_repairs_argv0_and_keeps_files_readonly(self):
        with tempfile.TemporaryDirectory(prefix='delegate-bwrap-test-') as temp:
            root = Path(temp)
            fake = root / 'bin'
            fake.mkdir()
            (fake / 'bwrap').write_text('''#!/usr/bin/env python3
import os, sys
args = sys.argv[1:]
i = args.index('--argv0')
del args[i:i+2]
os.execv('/usr/bin/bwrap', ['/usr/bin/bwrap', *args])
''')
            (fake / 'codex').write_text('''#!/usr/bin/env python3
import json, os, shutil, subprocess
from pathlib import Path
alias = Path(shutil.which('bwrap')).parent
script = """import os, sys
for path in sys.argv[1:]:
 try:
  fd = os.open(path, os.O_WRONLY)
 except OSError:
  print('blocked')
 else:
  os.close(fd)
  print('writable')
"""
r = subprocess.run(['bwrap', '--ro-bind', '/', '/', '--dev', '/dev', '--proc', '/proc', '--unshare-user', '--', '/usr/bin/python3', '-c', script, os.environ['INSIDE'], os.environ['OUTSIDE']], text=True, capture_output=True)
Path(os.environ['CAPTURE']).write_text(json.dumps({'alias': str(alias), 'mode': alias.stat().st_mode & 0o777, 'target': os.readlink(alias / 'bwrap'), 'rc': r.returncode, 'out': r.stdout, 'err': r.stderr}))
print(json.dumps({'type':'thread.started','thread_id':'test'}))
print(json.dumps({'type':'item.completed','item':{'type':'agent_message','text':'OK'}}))
print(json.dumps({'type':'turn.completed'}))
''')
            for file in fake.iterdir():
                file.chmod(0o755)
            work = root / 'work'
            work.mkdir()
            inside, outside = work / 'inside', root / 'outside'
            inside.write_text('unchanged')
            outside.write_text('unchanged')
            env = dict(os.environ, PATH=str(fake) + os.pathsep + os.environ['PATH'],
                       XDG_STATE_HOME=str(root / 'state'), INSIDE=str(inside),
                       OUTSIDE=str(outside), CAPTURE=str(root / 'capture'))
            for key in ('AGENT_DELEGATE_DEPTH', 'AGENT_DELEGATE_CHAIN', 'AGENT_DELEGATE_SELF'):
                env.pop(key, None)
            entry = Path(__file__).resolve().parents[1] / 'bin/agent-delegate'
            result = subprocess.run([str(entry), 'codex', '-R', '-C', str(work), 'probe'],
                                    env=env, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            captured = json.loads((root / 'capture').read_text())
            self.assertEqual(captured['target'], '/usr/bin/bwrap')
            self.assertEqual(captured['mode'], 0o700)
            self.assertEqual(captured['rc'], 0, captured['err'])
            self.assertEqual(captured['out'], 'blocked\nblocked\n')
            self.assertEqual(inside.read_text(), 'unchanged')
            self.assertEqual(outside.read_text(), 'unchanged')
            self.assertFalse(Path(captured['alias']).exists())


if __name__ == '__main__':
    unittest.main()
