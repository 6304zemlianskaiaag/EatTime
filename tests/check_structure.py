"""Static verification; run with Python + PyYAML (development tool, not runtime)."""
import ast
from pathlib import Path
import re
import yaml
from packaging.requirements import Requirement
ROOT = Path(__file__).resolve().parents[1]
compose = yaml.safe_load((ROOT/'compose.yaml').read_text())
expected = {'api_service': ('app', {'fastapi','uvicorn','pydantic','email-validator','python-multipart','sqlalchemy','psycopg2-binary','aio-pika','grpcio','protobuf','python-jose','passlib','bcrypt'}), 'grpc_service': ('grpc_service', {'sqlalchemy','psycopg2-binary','grpcio','protobuf'}), 'notification_service': ('notification_service', {'aio-pika','websockets'})}
for name,(directory,deps) in expected.items():
    svc=compose['services'][name]; path=ROOT/svc['build']['dockerfile']; assert path.is_file()
    reqs=[Requirement(s) for s in (ROOT/directory/'requirements.txt').read_text().splitlines() if s.strip()]
    assert {r.name.lower() for r in reqs} == deps and len(reqs)==len(deps)
    assert f'COPY {directory}/requirements.txt' in path.read_text()
    assert 'COPY . .' not in path.read_text()
    print(f'{name}: Dockerfile + {len(deps)} direct requirements OK')
    for line in path.read_text().splitlines():
        if line.startswith('COPY '): assert (ROOT/line.split()[1]).exists()
for folder in ('grpc_service','shared','notification_service'):
    for path in (ROOT/folder).rglob('*.py'):
        tree=ast.parse(path.read_text(encoding='utf-8'))
        for node in ast.walk(tree):
            if isinstance(node,ast.ImportFrom): assert not (node.module or '').startswith('app'), path
            if isinstance(node,ast.Import): assert all(not alias.name.startswith('app.') for alias in node.names), path
for svc in compose['services'].values():
    assert set(svc.get('networks',[])) <= set(compose['networks'])
    assert set(svc.get('depends_on',{})) <= set(compose['services'])
assert len({compose['services'][s]['image'] for s in expected})==3
print('Independent imports, network references, dependency references and image names OK')
