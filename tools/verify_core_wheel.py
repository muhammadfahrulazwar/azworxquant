"""Build and verify a local foundation wheel; no publication or provider access.

Default input is a predownloaded, hash-verified build-tool wheelhouse.
--download-build-tool is an explicit dependency setup step for hosted CI only.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import tempfile
import tomllib
import venv
from zipfile import ZipFile

from check_release_privacy import issues
from verify_installed_terminal import verify_terminal

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = {"azworxquant", "azworxquant/market_data", "azworxquant/v6"}
DATA = {"azworxquant/paper.toml"} | {
    "azworxquant/v6/terminal_assets/" + name for name in
    ("index.html", "terminal.css", "terminal.js", "trading_ui.js", "ui.js")
}

RESOURCE_SOURCES = {
    "azworxquant/v6/resources/ai_gateway.example.json": "configs/ai_gateway.example.json",
    "azworxquant/v6/resources/macro_development_v1.json": "fixtures/macro_development_v1.json",
    "azworxquant/v6/resources/synthetic_xauusd_mission01.csv": "fixtures/synthetic_xauusd_mission01.csv",
    "azworxquant/v6/resources/synthetic_xauusd_ticks.csv": "fixtures/synthetic_xauusd_ticks.csv",
    "azworxquant/v6/resources/strategy_lab_v1.json": "fixtures/strategy_lab_v1.json",
    "azworxquant/v6/resources/research_aligned_v2.json": "fixtures/research_aligned_v2.json",
}
DATA |= set(RESOURCE_SOURCES)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def run(command, cwd, *, env=None, capture=False):
    result = subprocess.run(command, cwd=cwd, env=env, check=True, text=True,
                            capture_output=capture, timeout=180)
    return result.stdout if capture else None


def interpreter(path):
    return path / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def allowed_payload(tracked):
    return {name for name in tracked if name in DATA or (
        PurePosixPath(name).suffix == ".py" and
        PurePosixPath(name).parent.as_posix() in PACKAGES
    )}


def verify_archive(wheel, expected):
    with ZipFile(wheel) as archive:
        names = archive.namelist()
        require(len(names) == len(set(names)), "duplicate wheel member")
        dist_info = [name for name in names if name.split('/')[0].endswith('.dist-info')]
        require(len({name.split('/')[0] for name in dist_info}) == 1, "unexpected metadata roots")
        require({name for name in names if name not in dist_info} == set(expected),
                "unexpected or missing wheel payload")
        for name in names:
            data = archive.read(name)
            require(not list(issues(name, data)), "wheel privacy guard rejected a member")
            if name in expected:
                require(data == expected[name], "wheel payload differs from source")
            else:
                require(name.split('/', 1)[1] in {"METADATA", "WHEEL", "RECORD", "entry_points.txt", "top_level.txt"},
                        "unexpected wheel metadata file")
    print(f"Wheel payload verified: {len(expected)} files; sha256={sha256(wheel.read_bytes()).hexdigest()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--wheelhouse', type=Path)
    source.add_argument('--download-build-tool', action='store_true')
    parser.add_argument('--verify-terminal', action='store_true')
    args = parser.parse_args()
    metadata = tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding='utf-8'))
    pin = metadata['build-system']['requires']
    require(len(pin) == 1 and pin[0].startswith('setuptools=='), 'unexpected build requirements')
    lock = [line for line in (ROOT / 'requirements-v6-prediction.lock.txt').read_text(encoding='utf-8').splitlines()
            if line.startswith(pin[0] + ' --hash=sha256:')]
    require(len(lock) == 1, 'expected existing hash-pinned build tool')
    tracked = subprocess.check_output(['git', 'ls-files', '-z', '--', 'azworxquant'], cwd=ROOT).decode('utf-8').split('\0')
    payload = allowed_payload(tracked)
    require(DATA <= payload, 'required package resources are not tracked')
    require({p + '/__init__.py' for p in PACKAGES} <= payload, 'missing package initializer')
    expected = {}
    for name in payload:
        path = ROOT / name
        require(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(ROOT),
                'unsafe package source')
        data = path.read_bytes()
        require(not list(issues(name, data)), 'source privacy guard rejected a member')
        expected[name] = data
    require(expected['azworxquant/paper.toml'] == (ROOT / 'configs/paper.toml').read_bytes(),
            'packaged default config differs from checkout')
    for packaged, original in RESOURCE_SOURCES.items():
        require(expected[packaged] == (ROOT / original).read_bytes(), 'packaged resource differs from original')
    with tempfile.TemporaryDirectory(prefix='aq-core-wheel-') as tmp:
        root = Path(tmp).resolve()
        require(not root.is_relative_to(ROOT), 'wheel verification must be outside checkout')
        staged, wheels, outside = (root / n for n in ('source', 'wheels', 'outside'))
        for path in (staged, wheels, outside):
            path.mkdir()
        for name, data in expected.items():
            path = staged / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        shutil.copyfile(ROOT / 'pyproject.toml', staged / 'pyproject.toml')
        lock_path = root / 'build-tool.txt'
        lock_path.write_text(lock[0] + '\n', encoding='ascii')
        env = {k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', 'PYTHONHOME')}
        env.update(AQ_MODE='paper', PIP_DISABLE_PIP_VERSION_CHECK='1')
        if args.download_build_tool:
            wheelhouse = root / 'build-wheelhouse'
            wheelhouse.mkdir()
            run([sys.executable, '-m', 'pip', 'download', '--only-binary=:all:', '--no-deps',
                 '--require-hashes', '-r', str(lock_path), '-d', str(wheelhouse)], outside, env=env)
        else:
            wheelhouse = args.wheelhouse.resolve()
        if args.verify_terminal and args.download_build_tool:
            run([sys.executable, '-m', 'pip', 'download', '--only-binary=:all:', '--no-deps',
                 '--require-hashes', '-r', str(ROOT / 'requirements-v6-terminal.txt'),
                 '-d', str(wheelhouse)], outside, env=env)
        env['PIP_NO_INDEX'] = '1'
        build = root / 'build-env'
        installed = root / 'installed-env'
        for path in (build, installed):
            venv.EnvBuilder(with_pip=True).create(path)
        py = str(interpreter(build))
        run([py, '-I', '-m', 'pip', 'install', '--no-index', '--find-links', str(wheelhouse),
             '--no-deps', '--require-hashes', '-r', str(lock_path)], outside, env=env)
        actual_pin = run([py, '-I', '-c', 'from importlib.metadata import version; print(version("setuptools"))'],
                         outside, env=env, capture=True).strip()
        require(pin == ['setuptools==' + actual_pin], 'build tool pin mismatch')
        run([py, '-I', '-m', 'pip', 'wheel', '--no-index', '--no-deps', '--no-build-isolation',
             '-w', str(wheels), str(staged)], outside, env=env)
        wheel, = wheels.glob('*.whl')
        verify_archive(wheel, expected)
        py = str(interpreter(installed))
        run([py, '-I', '-m', 'pip', 'install', '--no-index', '--no-deps', str(wheel)], outside, env=env)
        run([py, '-I', '-m', 'pip', 'check'], outside, env=env)
        import_path = Path(run([py, '-I', '-c', 'import azworxquant; print(azworxquant.__file__)'],
                               outside, env=env, capture=True).strip()).resolve()
        require(import_path.is_relative_to(installed), 'package imported outside clean environment')
        doctor = json.loads(run([py, '-I', '-m', 'azworxquant', 'doctor'], outside, env=env, capture=True))
        require(doctor['network'] == 'offline' and doctor['execution'] == 'not_implemented', 'unsafe doctor result')
        entry = installed / ('Scripts/azworxquant.exe' if os.name == 'nt' else 'bin/azworxquant')
        run([str(entry), '--help'], outside, env=env)
        fixture = outside / 'synthetic.jsonl'
        shutil.copyfile(ROOT / 'fixtures/synthetic_btc_idr_1h.jsonl', fixture)
        result = json.loads(run([py, '-I', '-m', 'azworxquant', 'replay', str(fixture)],
                                outside, env=env, capture=True))
        baseline = json.loads(run([sys.executable, '-m', 'azworxquant', 'replay', str(fixture)],
                                  ROOT, env=env, capture=True))
        require(result == baseline and result['source'] == 'synthetic', 'installed replay differs from checkout')
        for command, mode in ((['doctor'], 'live'), (['--config', 'missing.toml', 'doctor'], 'paper')):
            rejected = subprocess.run([py, '-I', '-m', 'azworxquant', *command], cwd=outside,
                                      env={**env, 'AQ_MODE': mode}, capture_output=True, text=True, timeout=30)
            require(rejected.returncode == 2 and 'HALTED:' in rejected.stderr, 'invalid scope not rejected')
        print('PASS: clean installed foundation CLI, synthetic replay, config, static asset bytes and privacy allowlist')
        if args.verify_terminal:
            verify_terminal(py, outside, installed, expected, wheelhouse, ROOT / 'requirements-v6-terminal.txt', env)
        else:
            print('NOT_RUN: optional installed Terminal startup')
        print('NOT_RUN: protected admission resources and native/historical gates; excluded from wheel')


if __name__ == '__main__':
    main()
