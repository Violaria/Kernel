#!/usr/bin/env python3
"""Check repository boundaries and immutable Protocol artifacts without sibling source."""

from pathlib import Path
import hashlib
import json
import tomllib

root = Path(__file__).resolve().parents[1]
manifest = tomllib.loads((root / 'Cargo.toml').read_text())
if manifest['workspace']['members'] != ['.'] or manifest['package']['name'] != 'ArmillaryKernel':
    raise SystemExit('The Kernel workspace contains only ArmillaryKernel')
allowed = {'ArmillaryProtocol', 'serde', 'serde_json', 'sha2', 'tokio', 'tokio-util'}
for table in [manifest, *manifest.get('target', {}).values()]:
    for kind in ['dependencies', 'dev-dependencies', 'build-dependencies']:
        for key, spec in table.get(kind, {}).items():
            name = spec.get('package', key) if isinstance(spec, dict) else key
            if name not in allowed:
                raise SystemExit(f'Forbidden Kernel dependency: {name}')
            if isinstance(spec, dict) and 'path' in spec:
                if name != 'ArmillaryProtocol' or spec['path'] != 'vendor/armillaryProtocolRust':
                    raise SystemExit(f'Unexpected Kernel source: {name}')
for package in (root / 'vendor').iterdir():
    provenance = json.loads((package / 'provenance.json').read_text())
    actual = {str(p.relative_to(package)) for p in package.rglob('*') if p.is_file() and p.name != 'provenance.json'}
    expected = set(provenance['files'])
    if actual != expected:
        raise SystemExit(f'Unexpected artifact files: {package.name}')
    for name, expected in provenance['files'].items():
        if hashlib.sha256((package / name).read_bytes()).hexdigest() != expected:
            raise SystemExit(f'Protocol artifact drift: {package.name}/{name}')
print('Kernel boundaries and Protocol provenance passed.')
