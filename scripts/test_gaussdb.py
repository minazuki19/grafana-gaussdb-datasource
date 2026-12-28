"""Regression tests for the checks that gate automated upstream releases."""
import json
import unittest
from pathlib import Path
from unittest.mock import patch

import verify_gaussdb as guard


class GaussDBChecks(unittest.TestCase):
    def test_source(self):
        guard.source()

    def test_regressions(self):
        editor = 'src/configuration/ConfigurationEditor.tsx'
        for filename, old, new in [
            (editor, 'title="Connection"', 'title="PostgreSQL connection"'),
            (editor, guard.SETUP, 'https://grafana.com/'),
            ('src/configuration/useAutoDetectFeatures.ts', 'const major', 'options.jsonData.timescaledb = true; const major'),
            ('src/CheatSheet.tsx', guard.HELP, 'PostgreSQL cheat sheet'),
            ('src/plugin.json', guard.LOGO, 'img/postgresql_logo.svg'),
            ('src/plugin.json', guard.PLUGIN, 'grafana-postgresql-datasource'),
            ('src/plugin.json', guard.NAME, 'PostgreSQL'),
            ('go.mod', guard.DRIVER, 'github.com/lib/pq'),
            ('pkg/postgresql/postgres.go', 'sql.OpenDB(connector)', 'sql.OpenDB(otherConnector)'),
        ]:
            with self.subTest(filename=filename, change=new):
                read = Path.read_text

                def changed(path):
                    text = read(path)
                    if path == Path(filename):
                        self.assertIn(old, text)
                        return text.replace(old, new)
                    return text

                with patch.object(Path, 'read_text', changed), self.assertRaises(ValueError):
                    guard.source()

    def test_binary(self):
        with self.assertRaises(ValueError):
            guard.check_binary('build\tGOARCH=arm64\n')

    def test_built_files(self):
        version = json.loads(Path('package.json').read_text())['version']

        def read(name):
            return (Path('dist') / name).read_bytes()

        guard.frontend(read, version)
        for filename in ('README.md', guard.LOGO, 'module.js'):
            with self.subTest(filename=filename), self.assertRaises(ValueError):
                guard.frontend(lambda name: b'PostgreSQL' if name == filename else read(name), version)


if __name__ == '__main__':
    unittest.main()
