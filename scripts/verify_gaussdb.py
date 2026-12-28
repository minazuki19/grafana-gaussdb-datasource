"""GaussDB checks shared by upstream sync, CI and release packaging."""
import json
import re
from pathlib import Path

PLUGIN = 'minazuki19-gaussdb-datasource'
NAME = 'GaussDB (openGauss)'
EXECUTABLE = 'gpx_gaussdb_datasource'
LOGO = 'img/gaussdb.svg'
DOCS = 'https://github.com/minazuki19/grafana-gaussdb-datasource'
DRIVER = 'gitcode.com/opengauss/openGauss-connector-go-pq'
LEVEL = 'PostgreSQL compatibility level'
HELP = 'GaussDB cheat sheet'
SETUP = DOCS + '#connect-to-a-database'


def require(ok, message):
    if not ok:
        raise ValueError(f'GaussDB compatibility check failed: {message}')


def metadata(meta):
    info = meta['info']
    require((meta['id'], meta['name'], meta['executable']) == (PLUGIN, NAME, EXECUTABLE),
            'plugin identity or backend executable changed')
    require(info['logos'] == {'small': LOGO, 'large': LOGO}, 'unexpected logo')
    require(any(link['name'] == 'Documentation' and link['url'] == DOCS + '#readme'
                for link in info['links']), 'documentation link changed')
    require('GaussDB' in info['description'], 'missing GaussDB description')


def driver_version():
    mod = Path('go.mod').read_text()
    versions = re.findall(r'(?m)^\s*(?:require\s+)?' + re.escape(DRIVER) + r'\s+(v\S+)\s*$', mod)
    require(len(versions) == 1 and not any(DRIVER in line and '=>' in line for line in mod.splitlines()),
            'expected a direct openGauss dependency without replacement')
    return versions[0]


def check_binary(info):
    require(f'\tdep\t{DRIVER}\t{driver_version()}\t' in info,
            'compiled backend lacks the expected openGauss module')


def source():
    src = Path('src')
    metadata(json.loads((src / 'plugin.json').read_text()))
    require((src / LOGO).stat().st_size > 0 and not (src / 'img/postgresql_logo.svg').exists(),
            'missing GaussDB icon or restored upstream logo')
    require((src / 'README.md').read_text().startswith('# ' + NAME), 'wrong plugin README')
    config = (src / 'configuration/ConfigurationEditor.tsx').read_text()
    for marker in (f'dataSourceName="{NAME}"', SETUP, LEVEL, "label: 'Standard'"):
        require(marker in config, f'missing setting {marker}')
    require(HELP in (src / 'CheatSheet.tsx').read_text(), 'query help changed')
    # Allow protocol and dialect identifiers, plus two deliberate technical explanations.
    for path in sorted(src.rglob('*.tsx')) + sorted((src / 'configuration').rglob('*.ts')):
        if '.test.' in path.name or '.spec.' in path.name:
            continue
        text = path.read_text()
        for allowed in (LEVEL, 'standard PostgreSQL SSL request', 'PostgresTLSNegotiation.postgres',
                        "dialect: 'postgres'"):
            text = text.replace(allowed, '')
        match = re.search(r'\bpostgres(?:ql)?\b|timescaledb', text, re.I)
        if match:
            line = text.count('\n', 0, match.start()) + 1
            raise ValueError(f'{path}:{line}: review unexpected {match.group()} in GaussDB UI')

    driver_version()
    require(f'datasource.Manage("{PLUGIN}"' in Path('pkg/main.go').read_text(), 'backend plugin ID changed')
    backend = Path('pkg/postgresql/postgres.go').read_text()
    code = re.sub(r'//[^\n]*|/\*.*?\*/', '', backend, flags=re.S)
    for marker in (f'pq "{DRIVER}"', 'pq.ParseConfig(cnnstr)', 'connector, err := pq.NewConnectorConfig(cfg)',
                   'db := sql.OpenDB(connector)', 'pool.New(openPool, closePool,'):
        require(marker in code, f'check openGauss connection path: {marker}')
    require(not re.search(r'\b(?:pgxpool\.|pgx\.Connect|sql\.Open\()', code),
            'unexpected alternate database connection')


def frontend(read, version):
    """Read the built files from either dist or an actual ZIP entry."""
    meta = json.loads(read('plugin.json'))
    metadata(meta)
    require(meta['info']['version'] == version, 'unexpected packaged version')
    for name in (LOGO, 'README.md'):
        require(read(name) == (Path('src') / name).read_bytes(), f'changed packaged {name}')
    module = read('module.js').decode()
    for marker in (NAME, SETUP, HELP, LEVEL):
        require(marker in module, f'missing compiled UI text: {marker}')
    require(not re.search(r'PostgreSQL cheat sheet|(?:title|label|dataSourceName):"Postgres|\bTimescaleDB\b', module),
            'upstream UI restored in bundle')


if __name__ == '__main__':
    source()
