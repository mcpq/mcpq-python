import atexit
import filecmp
import hashlib
import json
import os
import shutil
import signal
import socket
import subprocess
import time
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

import nox

# PARAMTERS:

# whether to run integration tests
# if True: if a server is running, use that one, else download and run own servers
INTEGRATION = True
# location of plugin (can be built or downloaded to root)
LOCAL_PLUGIN_SEARCH_LOCATION = [
    Path(__file__).parent,
    Path(__file__).parent / "mcpq-plugin" / "build" / "libs",
    Path(__file__).parent.parent / "mcpq-plugin" / "build" / "libs",
    Path.home() / "mcpq-plugin" / "build" / "libs",
]
# if True: a server started by nox keeps running after nox exits (reused by the next run)
KEEP_SERVER = os.environ.get("MCPQ_KEEP_SERVER") == "1"
# location of the java 21 executable
SERVER_JAVA_EXE = Path("java")
# location to download servers to
SERVER_VERSIONS_FOLDER = Path(__file__).parent / ".nox_servers"

# VERSIONS (always sort from newest to oldest!)

PY_VERSIONS = [
    "3.15",
    "3.14",
    "3.13",
    "3.12",
    "3.11",
    "3.10",
]
MC_VERSIONS = [
    # 26
    "26.4.1",
    "26.4",
    "26.3",
    "26.2",
    "26.1.2",
    "26.1.1",
    # 1.21
    "1.21.11",
    "1.21.10",
    "1.21.9",
    "1.21.8",
    "1.21.7",
    "1.21.6",
    "1.21.5",
    "1.21.4",
    "1.21.3",
    "1.21.1",
    # "1.21",
    # # 1.20
    # "1.20.6",
    # "1.20.5",  # NOTE: entity is not loaded?
    # "1.20.4",
    # "1.20.2",
    # "1.20.1",
]
PLUGIN_VERSIONS = [
    # note: if not explicitly specified will use local before latest
    "2.4",
    "2.3",
    "2.0",
]
PROTOBUF_VERSIONS = [
    "7.36.2",
    "6.30.2",
    "5.29.4",
    "5.28.0",  # pinned version
    "5.26.0",
    "4.23.0",
    "3.20.0",
]
GRPCIO_VERSIONS = [
    "1.84.0",
    "1.71.0",
    "1.69.0",
    "1.68.0",
    "1.66.0",
    "1.65.4",  # compiled proto / pinned version
    "1.64.0",
    "1.63.0",
]

# Fake players for tests that need an online player, on the newest Minecraft version only.
# Everything specific to the plugin is here and in tests/online_players.py, so it can be replaced.
FAKE_PLAYER_PLUGIN = {
    "jar": "fake-player-plugin-2.1.9.jar",
    "url": "https://hangarcdn.papermc.io/plugins/Janky-Development/FakePlayerPlugin/versions/2.1.9"
    "/PAPER/fake-player-plugin-2.1.9.jar",
    "sha256": "1629940ae03dc3381206e25e966446a54c1f705797c9b220456e649f5c9d5ed7",
    "config_dir": "FakePlayerPlugin",
    # tests kill the player, so bots must respawn; no self-update and no usage statistics
    "config": (
        "death:\n  respawn-on-death: true\n"
        "update-checker:\n  enabled: false\n  auto-update: false\n"
        "metrics:\n  enabled: false\n"
    ),
}

# `nox` without -s runs only the test matrix; docs, proto, lark, build, upload etc. run on request
nox.options.sessions = ["dep_test", "py_test", "mc_test", "plugin_test", "stop_server"]


@nox.session(python=PY_VERSIONS[-1], venv_backend="uv|virtualenv")
@nox.parametrize("protobuf_version", PROTOBUF_VERSIONS)
@nox.parametrize("grpcio_version", GRPCIO_VERSIONS)
def dep_test(session: nox.Session, protobuf_version, grpcio_version):
    session.install("pytest", "pytest-integration", "pytest-mock", "pytest-timeout")
    grpcio_dep = f"grpcio=={grpcio_version}"
    protobuf_dep = f"protobuf=={protobuf_version}"
    # install dependencies and local package without upgrading dependencies
    session.install(grpcio_dep, "--no-deps")
    session.install(protobuf_dep, "--no-deps")
    session.install(".", "--no-deps")
    check_installed_deps(session, [grpcio_dep, protobuf_dep, "mcpq"])
    if INTEGRATION:
        start_server(session, MC_VERSIONS[0])
        session.run("pytest")
    else:
        session.run("pytest", "--without-integration")


@nox.session(python=PY_VERSIONS, venv_backend="uv|virtualenv")
def py_test(session: nox.Session):
    session.install("pytest", "pytest-integration", "pytest-mock", "pytest-timeout")
    session.install(".")  # install latest according to pyproject.toml
    check_installed_deps(session, ["grpcio", "protobuf", "mcpq"])
    if INTEGRATION:
        start_server(session, MC_VERSIONS[0])
        session.run("pytest")
    else:
        session.run("pytest", "--without-integration")


@nox.session(python=PY_VERSIONS[0], venv_backend="uv|virtualenv")
def smoke(session: nox.Session):
    """Quick check: newest Python, newest Minecraft, local plugin (else newest release)."""
    session.install("pytest", "pytest-integration", "pytest-mock", "pytest-timeout")
    session.install(".")
    check_installed_deps(session, ["grpcio", "protobuf", "mcpq"])
    start_server(session, MC_VERSIONS[0])
    session.run("pytest", *session.posargs)


@nox.session(python=PY_VERSIONS[0], venv_backend="uv|virtualenv")
def bench(session: nox.Session):
    """Micro-benchmarks (Vec3, Block, per-call overhead), see tests/benchmarks.py."""
    session.install(".")
    session.run("python", "-m", "tests.benchmarks", *session.posargs)


@nox.session(python=PY_VERSIONS[-1], venv_backend="uv|virtualenv")
@nox.parametrize("mc_version", MC_VERSIONS)
def mc_test(session: nox.Session, mc_version: str):
    status = start_server(session, mc_version)
    if not status.is_nox:
        session.error("Cannot test mc versions with an already running server")
    session.install("pytest", "pytest-integration", "pytest-mock", "pytest-timeout")
    session.install(".")  # install latest according to pyproject.toml
    check_installed_deps(session, ["grpcio", "protobuf", "mcpq"])
    session.run("pytest")


@nox.session(python=PY_VERSIONS[-1], venv_backend="uv|virtualenv")
@nox.parametrize("plugin_version", PLUGIN_VERSIONS)
def plugin_test(session: nox.Session, plugin_version: str):
    status = start_server(session, MC_VERSIONS[0], plugin_version)
    if not status.is_nox:
        session.error("Cannot test mc versions with an already running server")
    session.install("pytest", "pytest-integration", "pytest-mock", "pytest-timeout")
    session.install(".")  # install latest according to pyproject.toml
    check_installed_deps(session, ["grpcio", "protobuf", "mcpq"])
    session.run("pytest")


def check_installed_deps(session: nox.Session, expected_installs: list[str]):
    if session.venv_backend == "uv":
        output = session.run("uv", "pip", "freeze", silent=True)
    else:
        output = session.run("pip", "freeze", silent=True)
    installed_packages = output.splitlines()
    for installed in installed_packages:
        for expected in expected_installs:
            if installed.startswith(expected):
                session.log(f"Package version {installed} was installed")
                expected_installs.remove(expected)
                break
    if expected_installs:
        session.warn(output)
        session.error(f"The following packages were not installed: {', '.join(expected_installs)}")


@dataclass(frozen=True)
class ServerStatus:
    is_nox: bool
    running: bool
    pid: int = 0
    version: str = ""
    PROC_LOCK: ClassVar[Path] = SERVER_VERSIONS_FOLDER / ".nox_server_running"

    @staticmethod
    def is_port_open(host: str, port: int, timeout: float):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(timeout)
            try:
                sock.connect((host, port))
                return True
            except (TimeoutError, ConnectionRefusedError):
                return False

    @classmethod
    def read(cls) -> "ServerStatus":
        port = cls.is_port_open("localhost", 1789, 0.1)
        lock = cls.PROC_LOCK.exists()
        if lock:
            proc_pid, mc_version = cls.PROC_LOCK.read_text().strip().split(" ", 1)
            return cls(True, port, int(proc_pid), mc_version)
        return cls(False, port)

    @classmethod
    def write(cls, pid: int, mc_version: str) -> "ServerStatus":
        cls.PROC_LOCK.write_text(f"{pid} {mc_version}")
        return cls(True, True, pid, mc_version)

    def kill(self) -> "ServerStatus":
        if self.is_nox and self.pid:
            try:
                os.kill(self.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass  # server already gone, only the lock file is left
            self.PROC_LOCK.unlink()
            return self.__class__(False, False)
        return self


def download_paper(session: nox.Session, mc_version: str, target_dir: Path) -> Path:
    def paper_request(uri, parse_json=False):
        request_with_header = urllib.request.Request(
            uri, headers={"User-Agent": "MCPQ (https://github.com/mcpq)"}
        )
        with urllib.request.urlopen(request_with_header) as response:
            if parse_json:
                return json.loads(response.read().decode("utf-8"))
            return response.read()

    uri = f"https://fill.papermc.io/v3/projects/paper/versions/{mc_version}"
    if not target_dir.is_dir():
        session.error(f"Target {target_dir.resolve().as_posix()} is not a directory")
    version_info = paper_request(uri, parse_json=True)
    build_version = max(version_info["builds"])
    build_info = paper_request(f"{uri}/builds/{build_version}", parse_json=True)
    download_name = str(build_info["downloads"]["server:default"]["name"])
    download_sha256 = str(build_info["downloads"]["server:default"]["checksums"]["sha256"])
    download_uri = str(build_info["downloads"]["server:default"]["url"])
    server_path = (target_dir / download_name).with_suffix(".jar")
    if server_path.exists():
        session.log(f"File '{server_path.resolve().as_posix()}' exists already")
        with server_path.open("rb") as existing_jar:
            existing_sha256 = hashlib.sha256(existing_jar.read()).hexdigest()
        if existing_sha256 == download_sha256:
            session.log("Hashes match, skipping download")
            return server_path
        else:
            session.warn("Hashes do NOT match, re-downloading and overwriting...")

    session.log(f"Downloading newest papermc: {download_name}")
    response_bytes = paper_request(download_uri)
    response_sha256 = hashlib.sha256(response_bytes).hexdigest()
    if download_sha256 != response_sha256:
        session.error(
            f"Hashes of download '{download_name}' does not match expected hash "
            f"'{download_sha256}' was '{response_sha256}'"
        )
    with server_path.open("wb") as jar_file:
        jar_file.write(response_bytes)
    session.log(f"Downloaded '{server_path.resolve().as_posix()}', hashes match")
    return server_path


def download_mcpq(session: nox.Session, version: str, target_dir: Path) -> Path:
    def single_from_json(single_release):
        if "assets" not in single_release:
            session.error(f"No assets in plugin release: {release}")
        for asset in single_release["assets"]:
            name = asset["name"]
            if name.startswith("mcpq-") and name.endswith(".jar"):
                break
        else:
            session.error(f"Could not find MCPQ plugin jar in assets: {single_release}")
        download_url = asset["browser_download_url"]
        session.log(f"Downloading newest MCPQ plugin: {name}")
        target_version_dir = target_dir / str(version)
        target_version_dir.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(download_url, target_version_dir / name)
        session.log(f"Downloaded '{(target_version_dir / name).as_posix()}'")
        return target_version_dir / name

    api = "https://api.github.com/repos/mcpq/mcpq-plugin/releases"
    weburl = urllib.request.urlopen(api)
    data = weburl.read()
    encoding = weburl.info().get_content_charset("utf-8")
    api_all_versions = json.loads(data.decode(encoding))
    for release in api_all_versions:
        if "tag_name" in release:
            if release["tag_name"] == version or release["tag_name"][1:] == version:
                return single_from_json(release)
        else:
            session.error(
                "Expected tag_name to be set on all releases "
                "and did not have fallback for tag identification"
            )
    session.error(f"Could not find plugin version '{version}' online")


def prepare_server_folder(
    session: nox.Session, mc_version: str, plugin_version: str | None = None
) -> Path:
    folder = (SERVER_VERSIONS_FOLDER / mc_version).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    jars = [f for f in folder.glob("*.jar") if f.is_file()]
    if len(jars) == 0:
        server_path = download_paper(session, mc_version, folder)
    elif len(jars) == 1:
        server_path = jars[0]
    else:
        session.error(f"Too many jar files in {folder.as_posix()}")

    plugin = None
    if plugin_version is None:  # use local > latest
        for location in LOCAL_PLUGIN_SEARCH_LOCATION:
            if plugins := [f for f in location.glob("mcpq-*.jar") if f.is_file()]:
                if len(plugins) > 1:
                    session.error(f"Too many mcpq plugins at location {location.as_posix()}")
                plugin = plugins[0]
                session.log(f"Using local MCPQ plugin at {plugin.as_posix()}")
                break
        else:
            plugin_version = PLUGIN_VERSIONS[0]
            session.log(
                "MCPQ plugin could not be found locally, "
                f"falling back to version '{plugin_version}'"
            )
    if plugin is None:
        plugin_download_folder = SERVER_VERSIONS_FOLDER / "plugins" / plugin_version
        if plugin_download_folder.is_dir():
            if plugins := [f for f in plugin_download_folder.glob("mcpq-*.jar") if f.is_file()]:
                plugin = plugins[0]
                session.log(f"Using plugin version '{plugin_version}' at {plugin.as_posix()}")
        if plugin is None:
            plugin = download_mcpq(session, plugin_version, plugin_download_folder.parent)

    plugin_loc: Path = folder / "plugins" / plugin.name
    if not plugin_loc.is_file() or not filecmp.cmp(plugin, plugin_loc):
        # session.log(f"Copying plugin {plugin.as_posix()}")
        if plugin_loc.parent.exists():
            shutil.rmtree(plugin_loc.parent)
        plugin_loc.parent.mkdir()
        shutil.copy(plugin, plugin_loc)
    install_fake_player_plugin(session, folder / "plugins", mc_version == MC_VERSIONS[0])
    if not (eula_loc := (folder / "eula.txt")).is_file():
        session.log(f"Accepting eula {eula_loc.as_posix()}")
        eula_loc.write_text("eula=true\n")
    if not (props := (folder / "server.properties")).is_file():
        session.log(f"Writing {props.as_posix()}")
        props.write_text("snooper-enabled=false\nspawn-protection=0\nonline-mode=false\n")
    return server_path


def install_fake_player_plugin(session: nox.Session, plugins_dir: Path, install: bool) -> None:
    """Install (or remove) the fake-player plugin with the test configuration."""
    target = plugins_dir / FAKE_PLAYER_PLUGIN["jar"]
    if not install:
        target.unlink(missing_ok=True)
        return
    cached = SERVER_VERSIONS_FOLDER / "plugins" / "fake-players" / FAKE_PLAYER_PLUGIN["jar"]
    if not cached.is_file():
        session.log(f"Downloading fake-player plugin {FAKE_PLAYER_PLUGIN['jar']}")
        request = urllib.request.Request(
            FAKE_PLAYER_PLUGIN["url"], headers={"User-Agent": "MCPQ (https://github.com/mcpq)"}
        )
        with urllib.request.urlopen(request) as response:
            data = response.read()
        cached.parent.mkdir(parents=True, exist_ok=True)
        cached.write_bytes(data)
    if hashlib.sha256(cached.read_bytes()).hexdigest() != FAKE_PLAYER_PLUGIN["sha256"]:
        cached.unlink()
        session.error(f"Hash of {FAKE_PLAYER_PLUGIN['jar']} does not match, deleted it")
    if not target.is_file() or not filecmp.cmp(cached, target):
        shutil.copy(cached, target)
    config = plugins_dir / FAKE_PLAYER_PLUGIN["config_dir"] / "config.yml"
    config.parent.mkdir(parents=True, exist_ok=True)
    # only the keys we change; the plugin adds its defaults for everything else
    config.write_text(FAKE_PLAYER_PLUGIN["config"])


def local_plugin_version() -> str | None:
    """Version of the local plugin build (used before the newest release), from its file name."""
    for location in LOCAL_PLUGIN_SEARCH_LOCATION:
        for jar in location.glob("mcpq-*.jar"):
            return jar.stem.removeprefix("mcpq-")
    return None


def running_plugin_version(session: nox.Session) -> str | None:
    import sys

    sys.path.insert(0, str(Path(__file__).parent))
    try:
        import mcpq

        mc = mcpq.Minecraft()
        return mc.getPluginVersion()
    except Exception as e:
        session.warn(f"Could not query plugin version from running server: {e}")
    finally:
        del sys.path[0]


def start_server(
    session: nox.Session, mc_version: str, plugin_version: str | None = None
) -> ServerStatus:
    status = ServerStatus.read()
    if not status.running and status.is_nox:
        session.error(
            "Server SHOULD be running but is not "
            f"({ServerStatus.PROC_LOCK.as_posix()} exists, delete manually to proceed)"
        )
    if status.running and not status.is_nox:
        session.warn(
            "There is a server running but not one started with nox "
            "(cannot determine Minecraft version)"
        )
        return status
    if status.running and status.is_nox:
        current_plugin_version = running_plugin_version(session)
        want_plugin_version = plugin_version or local_plugin_version() or PLUGIN_VERSIONS[0]
        if status.version == mc_version and current_plugin_version == want_plugin_version:
            session.log(
                "Running nox server has the correct minecraft and plugin version, already started"
            )
            return status
        elif status.version != mc_version:
            session.warn(
                f"Running nox server ({status.version}) has different version (want {mc_version})"
            )
        else:
            session.warn(
                "Running nox server has the correct minecraft version but wrong plugin version "
                f"(has {current_plugin_version} want {want_plugin_version}), shutting down"
            )
        status = status.kill()
        time.sleep(1)
    session.log(f"No servers running, setup server {mc_version}")
    server_path = prepare_server_folder(session, mc_version, plugin_version)
    session.log(f"Starting nox server {mc_version}")
    if not KEEP_SERVER:
        atexit.register(lambda: ServerStatus.read().kill())
    with session.chdir(server_path.parent):
        proc = subprocess.Popen(
            [
                SERVER_JAVA_EXE,
                "-jar",
                "-DIReallyKnowWhatIAmDoingISwear=true",
                "-Xms1G",
                "-Xmx2G",
                server_path.name,
                "nogui",
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            bufsize=1,  # Line-buffered
            # detached mode
            start_new_session=(os.name != "nt"),
            creationflags=(0x00000008 if os.name == "nt" else 0),
        )
    try:
        mcpq_running = False
        for line in proc.stdout:
            session.log(f"[server] {line.strip()}")
            if "Plugin ready: gRPC server waiting on" in line:
                mcpq_running = True
            if "Done" in line and "For help" in line:
                session.log("Server is ready")
                if not mcpq_running:
                    proc.kill()
                    session.error("Plugin was not loaded correctly")
                proc.stdout.close()
                return ServerStatus.write(proc.pid, mc_version)
    except Exception as e:
        proc.kill()
        session.error(f"Error from server: {e}")
    proc.kill()
    session.error("Server could not be started or stopped running early")


@nox.session
def stop_server(session: nox.Session):
    # keep this session last
    status = ServerStatus.read()
    if status.running and status.is_nox:
        session.log(f"Stopping server version {status.version}")
        status.kill()


# --- tasks (formerly the Makefile) -----------------------------------------------------------

PYPROJECT = nox.project.load_toml("pyproject.toml")
DOCS_DIR = Path(__file__).parent / "docs"
DOCSOURCE_DIR = Path(__file__).parent / "docsource"


@nox.session(python=PY_VERSIONS[-1], venv_backend="uv|virtualenv")
def docs(session: nox.Session):
    """Build the HTML documentation into ./docs (committed for tagged releases)."""
    session.install(*nox.project.dependency_groups(PYPROJECT, "docs"))
    session.install(".")
    shutil.rmtree(DOCS_DIR, ignore_errors=True)
    shutil.rmtree(DOCSOURCE_DIR / "_autosummary", ignore_errors=True)
    shutil.rmtree(DOCSOURCE_DIR / "_build", ignore_errors=True)
    session.run("sphinx-build", "-M", "html", str(DOCSOURCE_DIR), str(DOCSOURCE_DIR / "_build"))
    shutil.copytree(DOCSOURCE_DIR / "_build" / "html", DOCS_DIR)
    (DOCS_DIR / ".nojekyll").touch()


@nox.session(venv_backend="none")
def typecheck(session: nox.Session):
    """basedpyright against the baseline .basedpyright/baseline.json: fails only on new errors.
    After fixing errors, `nox -s typecheck -- --writebaseline` records the smaller baseline."""
    session.run("uv", "run", "basedpyright", *session.posargs)


@nox.session(venv_backend="none")
def serve_docs(session: nox.Session):
    """Serve ./docs on http://127.0.0.1:8000/ (build first with `nox -s docs`)."""
    session.run(
        "python3", "-m", "http.server", "8000", "--bind", "127.0.0.1", "--directory", str(DOCS_DIR)
    )


@nox.session(python=PY_VERSIONS[-1], venv_backend="uv|virtualenv")
def proto(session: nox.Session):
    """Regenerate the gRPC stubs from proto/minecraft.proto with the pinned tool versions."""
    session.install(*nox.project.dependency_groups(PYPROJECT, "proto"))
    session.run("python", "-m", "grpc_tools.protoc", "--version")
    session.run(
        "python",
        "-m",
        "grpc_tools.protoc",
        # map proto/ to the package path, so the stubs import each other as mcpq._proto.*
        "-Imcpq/_proto=proto",
        "--python_out=.",
        "--grpc_python_out=.",
        "--pyi_out=.",
        "mcpq/_proto/minecraft.proto",
    )
    session.log("Run 'nox' to make sure your dependencies are still compatible")


@nox.session(python=PY_VERSIONS[-1], venv_backend="uv|virtualenv")
def lark(session: nox.Session):
    """Regenerate the standalone SNBT parser from the Lark grammar."""
    session.install(*nox.project.dependency_groups(PYPROJECT, "lark"))
    session.run(
        "python",
        "-m",
        "lark.tools.standalone",
        "--maybe_placeholders",
        "mcpq/nbt/snbt_and_component.lark",
        "-o",
        "mcpq/nbt/_snbt_and_component.py",
    )


def _dist_files() -> list[str]:
    return [str(f) for pattern in ("*.whl", "*.tar.gz") for f in Path("dist").glob(pattern)]


@nox.session(venv_backend="none")
def build(session: nox.Session):
    """Build sdist and wheel into ./dist and check them with twine."""
    for folder in ("dist", "build"):
        shutil.rmtree(folder, ignore_errors=True)
    for egg_info in Path().glob("*.egg-info"):
        shutil.rmtree(egg_info)
    session.run("uv", "build")
    session.run("uv", "run", "twine", "check", *_dist_files())


@nox.session(venv_backend="none")
def upload(session: nox.Session):
    """Upload ./dist: `nox -s upload -- testpypi` or `nox -s upload -- pypi`.
    Build first with `nox -s docs build` and commit the docs."""
    targets = {"testpypi": ["--repository", "testpypi"], "pypi": []}
    if len(session.posargs) != 1 or session.posargs[0] not in targets:
        session.error("Give the target: `nox -s upload -- testpypi` or `nox -s upload -- pypi`")
    target = session.posargs[0]
    if not (Path.home() / ".pypirc").is_file():
        session.error("~/.pypirc does not exist, add PyPi and TestPyPi tokens!")
    dist = _dist_files()
    if not dist:
        session.error("No packages in ./dist, run `nox -s docs build` first")
    session.run("uv", "run", "twine", "check", *dist)
    session.warn(f"Uploading {', '.join(dist)} to {target.upper()}!")
    session.log("Upload starts in 10 seconds, Ctrl+C aborts...")
    time.sleep(10)
    session.run("uv", "run", "twine", "upload", *targets[target], *dist)
    if target == "testpypi":
        session.log(
            "Check the package with: (uv) pip install (--index-strategy unsafe-best-match) "
            "--index-url https://pypi.org/simple --extra-index-url https://test.pypi.org/simple "
            "mcpq==VERSION"
        )


@nox.session(venv_backend="none")
def clean(session: nox.Session):
    """Remove build outputs, caches and nox environments."""
    for pattern in (
        "dist",
        "build",
        "*.egg-info",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        "**/__pycache__",
        "docsource/_build",
        ".nox",
    ):
        for path in Path(__file__).parent.glob(pattern):
            if path.is_dir() and ".venv" not in path.parts:
                shutil.rmtree(path)
