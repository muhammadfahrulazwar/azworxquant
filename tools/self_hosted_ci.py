"""Run existing CI verification commands in disposable, per-lane environments."""
import argparse
from hashlib import file_digest, sha256
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from urllib.request import urlopen

from azworxquant.v6.dashboard import BUNDLE_SHA256, LICENSE_SHA256

ROOT = Path(__file__).resolve().parents[1]
CANDIDATES = "requirements-phase02-candidate.txt"
INTELLIGENCE = ("requirements-v6-intelligence.txt", "requirements-v6-analytics.txt",
                "requirements-v6-terminal.txt")
BROWSER = "requirements-v6-browser.txt"
PINNED = ("--only-binary=:all:", "--no-deps", "--require-hashes")
SYSTEM_ENV = {"PATH", "HOME", "USERPROFILE", "SYSTEMROOT", "WINDIR", "COMSPEC",
              "LOCALAPPDATA", "APPDATA", "LANG", "LC_ALL", "SYSTEMDRIVE",
              "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY",
              "SSL_CERT_FILE", "SSL_CERT_DIR", "REQUESTS_CA_BUNDLE", "NODE_EXTRA_CA_CERTS"}


def clean_environment(scratch):
    env = {key: value for key, value in os.environ.items() if key.upper() in SYSTEM_ENV}
    for key, value in tuple(env.items()):
        if key.upper() in {"HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"}:
            endpoint = urlsplit(value)
            if endpoint.username is not None or endpoint.password is not None:
                raise ValueError("Runner provisioning proxy must not contain embedded credentials")
        if key.upper() == "NO_PROXY":
            del env[key]
    exclusions = os.environ.get("NO_PROXY", os.environ.get("no_proxy", ""))
    env["NO_PROXY"] = env["no_proxy"] = ",".join(filter(None, [exclusions, "127.0.0.1", "localhost"]))
    for key in ("TMP", "TEMP", "TMPDIR"):
        env[key] = str(scratch)
    return {
        **env, "AQ_MODE": "paper", "PIP_CONFIG_FILE": os.devnull,
        "PIP_NO_CACHE_DIR": "1", "PIP_DISABLE_PIP_VERSION_CHECK": "1",
        "PIP_NO_INPUT": "1", "PYTHONNOUSERSITE": "1", "POLARS_MAX_THREADS": "2",
        "OMP_NUM_THREADS": "2", "MKL_NUM_THREADS": "2", "OPENBLAS_NUM_THREADS": "2",
        "PLAYWRIGHT_BROWSERS_PATH": str(scratch / "browsers"),
    }


def run(python, env, *args, cwd=ROOT, capture=False):
    print("+ python", *args, flush=True)
    return subprocess.run([str(python), *map(str, args)], env=env, cwd=cwd, check=True,
                          timeout=600, text=True, capture_output=capture).stdout


def interpreter(root, env, name):
    path = root / name
    run(sys.executable, env, '-m', 'venv', path)
    return path / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def install(python, env, *requirements):
    args = [arg for filename in requirements for arg in ("-r", ROOT / filename)]
    run(python, env, "-m", "pip", "install", *PINNED, *args)
    run(python, env, "-m", "pip", "check")


def suite(python, env, pattern=None):
    filters = ("-p", pattern) if pattern else ()
    run(python, env, "-m", "unittest", "discover", "-s", "tests", *filters, "-v")


def fixture_smoke(python, env):
    run(python, env, "-m", "azworxquant", "doctor")
    run(python, env, "-m", "azworxquant", "replay", "fixtures/synthetic_btc_idr_1h.jsonl")


def foundation(root, env):
    core = interpreter(root, env, "core")
    suite(core, env)
    fixture_smoke(core, env)
    binary = interpreter(root, env, "binary")
    install(binary, env, CANDIDATES)
    run(binary, env, "-m", "pip", "show", "duckdb", "websockets")
    suite(binary, {**env, "AQ_REQUIRE_CANDIDATES": "1"})
    fixture_smoke(binary, env)
    intelligence = interpreter(root, env, "intelligence")
    install(intelligence, env, *INTELLIGENCE)
    run(intelligence, env, "-m", "pip", "show", "networkx", "psutil")
    suite(intelligence, {**env, **mandatory_intelligence()})


def mandatory_intelligence():
    return {f"AQ_REQUIRE_{name}": "1" for name in ("INTELLIGENCE", "ANALYTICS", "TERMINAL")}


def fetch(url, path, maximum, expected=None):
    with urlopen(url, timeout=30) as response:
        data = response.read(maximum + 1)
    if len(data) > maximum or (expected and sha256(data).hexdigest() != expected):
        raise ValueError(f"Invalid upstream artifact {path.name}")
    path.write_bytes(data)


def browser(root, env):
    python = interpreter(root, env, "browser")
    install(python, env, CANDIDATES, *INTELLIGENCE, BROWSER)
    # Linux system libraries are provisioned by the operator before connecting the runner.
    run(python, env, "-m", "playwright", "install", "chromium")
    bundle, license_path = root / "bundle.js", root / "LICENSE"
    base = "https://unpkg.com/lightweight-charts@5.3.0/"
    fetch(base + "dist/lightweight-charts.standalone.production.js", bundle, 1024 * 1024, BUNDLE_SHA256)
    fetch(base + "LICENSE", license_path, 64 * 1024, LICENSE_SHA256)
    suite(python, {**env, **mandatory_intelligence(), "AQ_REQUIRE_BROWSER": "1",
                   "AQ_REQUIRE_CANDIDATES": "1", "AQ_LIGHTWEIGHT_BUNDLE": str(bundle),
                   "AQ_LIGHTWEIGHT_LICENSE": str(license_path)})


def audit(root, env):
    python, verifier = interpreter(root, env, "audit"), interpreter(root, env, "verifier")
    wheels = root / "wheelhouse"
    run(python, env, "-m", "pip", "download", *PINNED, "-r", CANDIDATES, "-d", wheels)
    run(python, env, "-m", "pip", "install", "--no-index", "--find-links", wheels,
        "--no-deps", "--require-hashes", "-r", CANDIDATES)
    pin = root / "verifier-pin.txt"
    pin.write_text("pypi-attestations==0.0.30 "
                   "--hash=sha256:b3a9c53f6cb89e5e7b5b70e6cfca97cfc66008c1ed54087355e06e40071cef21\n")
    verifier_wheels = root / "verifier-wheel"
    run(verifier, env, "-m", "pip", "download", *PINNED, "-r", pin, "-d", verifier_wheels)
    run(verifier, env, "-m", "pip", "install", "--only-binary=:all:",
        verifier_wheels / "pypi_attestations-0.0.30-py3-none-any.whl")
    run(verifier, env, "-m", "pip", "freeze")
    verifier_cli = verifier.with_name("pypi-attestations")
    subprocess.run([str(verifier_cli), "--version"], env=env, check=True, timeout=30)
    run(python, env, ROOT / "tools/audit_dependencies.py", wheels,
        verifier_cli, cwd=root)


def engine(root, env):
    python = interpreter(root, env, "candidate")
    suite(python, env, "test_v6_*.py")
    wheels = root / "engine-wheels"
    run(python, env, "-m", "pip", "download", *PINNED,
        "-r", "requirements-v6-engine-candidate.txt", "-d", wheels)
    candidate, = wheels.glob("nautilus_trader-*.whl")
    run(python, env, "-m", "pip", "download", "--only-binary=:all:", candidate, "-d", wheels)
    for wheel in sorted(wheels.glob("*.whl")):
        with wheel.open("rb") as stream:
            print(f"{file_digest(stream, 'sha256').hexdigest()}  {wheel.name}")
    run(python, env, "-m", "pip", "install", "--no-index", "--find-links", wheels, "nautilus_trader==1.231.0")
    run(python, env, "-m", "pip", "check")
    run(python, env, "-m", "pip", "freeze")
    example = root / "quickstart.py"
    fetch("https://raw.githubusercontent.com/nautechsystems/nautilus_trader/"
          "27a8e54e7ac3c57d6cbf8891f0283dfbaee97317/docs/getting_started/quickstart.py",
          example, 1024 * 1024)
    run(python, env, "tools/v6_upstream_example.py", example)
    run(python, env, "-m", "azworxquant.v6.smoke")
    try:
        run(python, {**env, "AQ_MODE": "live"}, "-m", "azworxquant.v6.smoke")
    except subprocess.CalledProcessError:
        pass
    else:
        raise ValueError("Engine accepted non-paper mode")
    suite(python, {**env, "AQ_REQUIRE_V6_ENGINE": "1"}, "test_v6_*.py")
    run(python, env, "-m", "azworxquant.v6.backtest")
    database = root / "aq-v6-research.sqlite"
    first = run(python, env, "-m", "azworxquant.v6.research", database, capture=True)
    second = run(python, env, "-m", "azworxquant.v6.research", database, capture=True)
    if first != second:
        raise ValueError("Durable replay digest changed")
    print(first, end="")
    # The pinned binary is the existing PyPI fixture reference. No rebuild or historical admission.
    rc10 = interpreter(root, env, "rc10")
    run(rc10, env, "-m", "pip", "install", "--only-binary=:all:", "--require-hashes",
        "-r", "requirements-v6-rc10.txt")
    run(rc10, env, "-m", "pip", "check")
    suite(rc10, env, "test_v6_mission0[34567].py")
    run(sys.executable, env, "-m", "tools.v6_compare_rc10", "--v1-python", python, "--rc10-python", rc10)


def main():
    lanes = {"foundation": foundation, "browser": browser, "audit": audit, "engine": engine}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lane", choices=lanes)
    args = parser.parse_args()
    if args.lane in {"audit", "engine"} and sys.platform != "linux":
        parser.error("this lane requires the reviewed Linux binaries and tooling")
    with TemporaryDirectory(prefix="aq-ci-", dir=os.environ.get("RUNNER_TEMP")) as temp:
        root = Path(temp)
        lanes[args.lane](root, clean_environment(root))


if __name__ == "__main__":
    main()
