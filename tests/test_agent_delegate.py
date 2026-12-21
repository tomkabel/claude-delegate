"""Fixed verifier V. Run V_LIVE=1 python3 -m unittest discover -s tests -v."""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
ENTRY = ROOT / 'bin/agent-delegate'
TOKEN = 'CODEX_DELEGATE_OK'
FAKE = r'''#!/usr/bin/env python3
import json, os, sys, time
from pathlib import Path
name = Path(sys.argv[0]).name
Path(os.environ['CAPTURE']).write_text(json.dumps({'args':sys.argv[1:], 'stdin':sys.stdin.read(), 'cwd':os.getcwd(), 'depth':os.getenv('AGENT_DELEGATE_DEPTH'), 'chain':os.getenv('AGENT_DELEGATE_CHAIN')}))
mode = os.getenv('FAKE_MODE', '')
if mode == 'timeout': time.sleep(10)
if mode == 'exit':
 print('invalid invocation', file=sys.stderr)
 sys.exit(2)
if name == 'claude': print(json.dumps({'result':'EXISTING_OK','session_id':'old-session','num_turns':1}))
elif name == 'hermes': print(json.dumps({'type':'result','text':'EXISTING_OK','session_id':'old-session','exit_code':0,'tokens':{'total':1}}))
elif name == 'kimi': print(json.dumps({'role':'assistant','content':'EXISTING_OK'}))
else:
 print(json.dumps({'type':'thread.started','thread_id':'codex-session'}))
 if mode == 'malformed':
  print('not json')
  sys.exit(0)
 if mode == 'failed':
  print(json.dumps({'type':'turn.failed','error':{'message':'VERIFIED_FAILURE'}}))
  sys.exit(0)
 if mode != 'empty':
  print(json.dumps({'type':'item.completed','item':{'type':'agent_message','text':'intermediate','phase':'commentary'}}))
  print(json.dumps({'type':'item.completed','item':{'type':'agent_message','text':'CODEX_DELEGATE_OK','phase':'final_answer'}}))
 if mode != 'incomplete': print(json.dumps({'type':'turn.completed','usage':{'input_tokens':1,'output_tokens':1}}))
'''

class DelegationChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='delegate-v-')
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        self.env = dict(os.environ)
        for key in ('AGENT_DELEGATE_DEPTH', 'AGENT_DELEGATE_CHAIN', 'KIMI_DELEGATE_DEPTH'):
            self.env.pop(key, None)
        self.env.update(XDG_STATE_HOME=str(self.work / 'state'), CAPTURE=str(self.work / 'capture.json'))
        fake = self.work / 'bin'
        fake.mkdir()
        for target in ('claude', 'hermes', 'kimi', 'codex'):
            script = fake / target
            script.write_text(FAKE)
            script.chmod(0o755)
        self.env['PATH'] = str(fake) + os.pathsep + self.env['PATH']

    def run_delegate(self, target='codex', options=(), prompt='Reply exactly CODEX_DELEGATE_OK.', stdin=None, alias=False):
        command = [str(ROOT / 'bin/codex-delegate')] if alias else [str(ENTRY), target]
        command += ['-C', str(self.work), '-t', '120', *options]
        if prompt is not None:
            command.append(prompt)
        return subprocess.run(command, input=stdin, capture_output=True, text=True, env=self.env, timeout=150)

    def assert_ok(self, result, token=TOKEN):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, token + '\n')
        self.assertRegex(result.stderr, r'\[agent-delegate\] target=\w+ rc=0 .* log=')

    def capture(self):
        return json.loads((self.work / 'capture.json').read_text())

    def test_existing_targets(self):
        for target in ('claude', 'hermes', 'kimi'):
            with self.subTest(target=target):
                self.assert_ok(self.run_delegate(target), 'EXISTING_OK')

    def test_existing_guards(self):
        for target in ('claude', 'hermes', 'kimi', 'codex'):
            self.env['AGENT_DELEGATE_DEPTH'] = '1'
            result = self.run_delegate(target)
            self.assertEqual(result.returncode, 64, result.stderr)
        self.env.pop('AGENT_DELEGATE_DEPTH')
        self.env['AGENT_DELEGATE_CHAIN'] = 'caller>codex'
        self.assertEqual(self.run_delegate().returncode, 64)

    def test_readonly_in_repo_without_commits(self):
        # A fresh repo has no HEAD; the read-only fingerprint must not abort the wrapper.
        repo = self.work / 'repo'
        subprocess.run(['git', 'init', '-q', str(repo)], check=True)
        for target in ('claude', 'codex'):
            with self.subTest(target=target):
                result = subprocess.run([str(ENTRY), target, '-R', '-C', str(repo), '-t', '120', 'Reply.'],
                                        capture_output=True, text=True, env=self.env, timeout=150)
                self.assert_ok(result, 'EXISTING_OK' if target == 'claude' else TOKEN)

    def test_existing_validation(self):
        self.assertEqual(self.run_delegate('claude', options=('-e', 'invalid')).returncode, 2)
        self.assertEqual(self.run_delegate('claude', prompt=None, stdin='').returncode, 2)

    def test_codex_alias_and_options(self):
        self.assert_ok(self.run_delegate(options=('-m', 'test-model', '-e', 'max'), alias=True))
        capture = self.capture()
        args = capture['args']
        self.assertIn('exec', args)
        self.assertIn('--json', args)
        self.assertIn('--skip-git-repo-check', args)
        self.assertIn('model_reasoning_effort="xhigh"', args)
        self.assertIn('test-model', args)
        self.assertEqual(capture['cwd'], str(self.work))
        self.assertEqual(capture['depth'], '1')
        self.assertTrue(capture['chain'].endswith('>codex'))

    def test_codex_stdin_readonly_resume(self):
        self.assert_ok(self.run_delegate(options=('-R', '-s', 'codex-session'), prompt=None, stdin='Reply exactly CODEX_DELEGATE_OK.'))
        args = self.capture()['args']
        self.assertLess(args.index('--sandbox'), args.index('resume'))
        self.assertIn('read-only', args)
        self.assertIn('codex-session', args)
        self.assertIn('READ-ONLY DELEGATION', self.capture()['stdin'])

    def test_codex_workspace_write_sandbox(self):
        self.assert_ok(self.run_delegate(options=('-W',)))
        args = self.capture()['args']
        self.assertEqual(args[args.index('--sandbox') + 1], 'workspace-write')
        self.assertNotIn('read-only', args)
        self.assertNotIn('danger-full-access', args)

    def test_workspace_write_is_codex_only_and_mutually_exclusive(self):
        self.assertEqual(self.run_delegate('claude', options=('-W',)).returncode, 2)
        self.assertEqual(self.run_delegate(options=('-R', '-W')).returncode, 2)

    def test_codex_raw(self):
        result = self.run_delegate(options=('-j',))
        self.assertEqual(result.returncode, 0, result.stderr)
        events = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(events[0]['thread_id'], 'codex-session')
        self.assertEqual(events[-1]['type'], 'turn.completed')

    def test_codex_cli_failure(self):
        self.env['FAKE_MODE'] = 'exit'
        result = self.run_delegate()
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn('invalid invocation', result.stderr)
        self.assertIn('target=codex rc=2', result.stderr)

    def test_codex_stream_failures(self):
        for mode in ('failed', 'empty', 'malformed', 'incomplete'):
            with self.subTest(mode=mode):
                self.env['FAKE_MODE'] = mode
                result = self.run_delegate()
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn('target=codex rc=1', result.stderr)
                if mode == 'failed': self.assertIn('VERIFIED_FAILURE', result.stderr)

    def test_codex_timeout(self):
        self.env['FAKE_MODE'] = 'timeout'
        result = self.run_delegate(options=('-t', '1'))
        self.assertEqual(result.returncode, 124, result.stderr)
        self.assertIn('timed out', result.stderr)

@unittest.skipUnless(os.getenv('V_LIVE') == '1', 'set V_LIVE=1 for installed Codex')
class LiveCodexChecks(DelegationChecks):
    # Inherit only fixture helpers, run inherited deterministic checks as well.
    def setUp(self):
        super().setUp()
        self.env['PATH'] = os.environ['PATH']

    def test_existing_targets(self):
        self.skipTest('existing target compatibility uses deterministic CLI fixtures')

    def test_codex_alias_and_options(self):
        self.skipTest('argument mapping uses deterministic CLI fixtures')

    def test_codex_stdin_readonly_resume(self):
        self.skipTest('resume mapping uses deterministic CLI fixtures')

    def test_codex_raw(self):
        self.skipTest('raw schema uses deterministic CLI fixtures')

    def test_codex_cli_failure(self):
        self.skipTest('exit propagation uses deterministic CLI fixtures')

    def test_codex_stream_failures(self):
        self.skipTest('stream failure injection uses deterministic CLI fixtures')

    def test_codex_timeout(self):
        self.skipTest('timeout injection uses deterministic CLI fixtures')

    def test_readonly_in_repo_without_commits(self):
        self.skipTest('unborn-HEAD guard uses deterministic CLI fixtures')

    def test_live_exact_token_and_resume(self):
        result = self.run_delegate(options=('-R',), prompt='Reply with exactly CODEX_DELEGATE_OK and nothing else. Do not use tools.')
        self.assert_ok(result)
        sid = re.search(r'session=([^ ]+)', result.stderr).group(1)
        self.assertNotEqual(sid, 'none')
        self.assert_ok(self.run_delegate(options=('-R', '-s', sid), prompt='Reply with exactly CODEX_DELEGATE_OK and nothing else. Do not use tools.'))

    def test_live_exact_file_from_stdin(self):
        result = self.run_delegate(alias=True, prompt=None, stdin='Create a file named result.txt in the working directory containing exactly CODEX_FILE_OK followed by a single newline. Then reply with exactly CODEX_DELEGATE_OK and nothing else.')
        self.assert_ok(result)
        self.assertEqual((self.work / 'result.txt').read_bytes(), b'CODEX_FILE_OK\n')

    def test_live_invalid_invocation(self):
        result = self.run_delegate(options=('-m', 'codex-delegate-invalid-model-does-not-exist'), prompt='Reply exactly CODEX_DELEGATE_OK.')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('target=codex rc=', result.stderr)
        self.assertRegex(result.stderr.lower(), r'error|invalid|model|not found|unsupported')

if __name__ == '__main__':
    unittest.main()
