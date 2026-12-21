"""Opt-in regression for the real nested Codex command runner."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


@unittest.skipUnless(os.getenv('V_NESTED_LIVE') == '1', 'set V_NESTED_LIVE=1 for the real nested runner')
class NestedExecLive(unittest.TestCase):
    def test_readonly_nested_exec_command_runs(self):
        with tempfile.TemporaryDirectory(prefix='delegate-nested-') as work:
            env = dict(os.environ)
            for key in ('AGENT_DELEGATE_DEPTH', 'AGENT_DELEGATE_CHAIN', 'AGENT_DELEGATE_SELF'):
                env.pop(key, None)
            env['XDG_STATE_HOME'] = str(Path(work) / 'state')
            prompt = ('Use functions.exec to call tools.exec_command with cmd '
                      '"printf NESTED_EXEC_PROBE". If its exit code is 0 and output is '
                      'exactly NESTED_EXEC_PROBE, reply exactly NESTED_EXEC_PROBE. '
                      'Otherwise reply with the exact exit code and output. Do not use '
                      'another command runner or claim success without the tool result.')
            result = subprocess.run(
                [str(Path(__file__).resolve().parents[1] / 'bin/agent-delegate'),
                 'codex', '-R', '-e', 'low', '-t', '120', '-C', work, prompt],
                env=env, text=True, capture_output=True, timeout=150)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, 'NESTED_EXEC_PROBE\n', result.stderr + result.stdout)


if __name__ == '__main__':
    unittest.main()
