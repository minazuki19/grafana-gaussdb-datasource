"""Build Grafana platform archives and a universal archive from a clean dist."""
from pathlib import Path
import hashlib
import json
import subprocess
import zipfile

from verify_gaussdb import check_binary, frontend, source

source()

targets = ('linux_amd64', 'linux_arm64', 'linux_arm', 'linux_s390x',
           'darwin_amd64', 'darwin_arm64', 'windows_amd64', 'windows_arm64')
dist = Path('dist')
meta = json.loads((dist / 'plugin.json').read_text())
package = json.loads(Path('package.json').read_text())
plugin, version = meta['id'], meta['info']['version']
if (plugin, version) != (package['name'], package['version']):
    raise ValueError('plugin.json and package.json disagree')
out = Path('release-assets')
out.mkdir(exist_ok=False)
common = [p for p in sorted(dist.rglob('*')) if p.is_file()
          and not p.name.startswith(('gpx_', '.'))
          and p.name != 'go_plugin_build_manifest']
for required in ['plugin.json', 'module.js', 'LICENSE']:
    if dist / required not in common:
        raise ValueError(f'Missing {required}')

binaries = {}
for target in targets:
    system, arch = target.split('_')
    suffix = '.exe' if system == 'windows' else ''
    binary = dist / (meta['executable'] + '_' + target + suffix)
    info = subprocess.check_output(['go', 'version', '-m', str(binary)], text=True)
    check_binary(info)
    settings = {line.strip().split()[-1] for line in info.splitlines() if line.strip()}
    if not {f'GOOS={system}', f'GOARCH={arch}'} <= settings:
        raise ValueError(f'Unexpected target for {binary}')
    binary.chmod(0o755)
    binaries[target] = binary

checksums = []
for target in (*targets, 'any'):
    selected = list(binaries.values()) if target == 'any' else [binaries[target]]
    suffix = '' if target == 'any' else '.' + target
    path = out / f'{plugin}-{version}{suffix}.zip'
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as archive:
        for item in common + selected:
            archive.write(item, plugin + '/' + item.relative_to(dist).as_posix())
    with zipfile.ZipFile(path) as archive:
        if archive.testzip() is not None:
            raise ValueError(f'Corrupt archive {path}')
        frontend(lambda name: archive.read(plugin + '/' + name), version)
        for binary in selected:
            entry = archive.getinfo(plugin + '/' + binary.name)
            if archive.read(entry) != binary.read_bytes():
                raise ValueError(f'Packaged backend differs from verified build: {binary}')
            if not (entry.external_attr >> 16) & 0o111:
                raise ValueError(f'Executable bit missing on {binary}')
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    checksums.append(f'{digest}  {path.name}\n')
    print(path.name, flush=True)
(out / 'SHA256SUMS').write_text(''.join(checksums))
