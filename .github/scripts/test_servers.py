"""Start and stop the throwaway database servers which the tests of the clients use.

The servers run as Docker containers. Run it with ``make servers-up``,
``make servers-down`` and ``make sql-server-up``, or directly::

    python .github/scripts/test_servers.py up
    python .github/scripts/test_servers.py up --servers sql-server --colima
    python .github/scripts/test_servers.py down

``--colima`` installs and starts Colima on macOS when Docker is not running,
which is how the workflows get Docker on a macOS runner. On an Intel Mac, it
downloads the binaries which the projects publish into ``TOOLS_PATH``, as
Homebrew has no built packages for these any more and compiles them.

The addresses to give to the tests, as the environment variables which
``tests/conftest.py`` reads, are printed after the servers are started and
PostgreSQL and MySQL accept connections. SQL Server has its own wait, in
``wait_for_sql_server.py``.
"""

import argparse
import os
import platform
import shutil
import subprocess
import tarfile
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from download import download

PASSWORD = "pysqlx_test"
SQL_SERVER_PASSWORD = "Pysqlx_test_1"
TIMEOUT = 120.0
INTERVAL = 1.0

# The tools for an Intel Mac, with the hashes of the files. Lima 2.2.0 and Colima
# 0.10.3 are a pair which is known to work; change them together.
TOOLS_PATH = Path.home() / ".pysqlx-test-tools"
DOCKER_URL = "https://download.docker.com/mac/static/stable/x86_64/docker-29.7.2.tgz"
DOCKER_SHA256 = "fb1f1aa7ac7af4364165b9eadfda92e96c8ced508fca74f53079719891367438"
LIMA_URL = (
    "https://github.com/lima-vm/lima/releases/download/v2.2.0/lima-2.2.0-Darwin-x86_64.tar.gz"
)
LIMA_SHA256 = "0d6f99c19f6e4bc3c92730c4c29d929e6927f0cb0a0ba1a84383367135a8ff31"
COLIMA_URL = "https://github.com/abiosoft/colima/releases/download/v0.10.3/colima-Darwin-x86_64"
COLIMA_SHA256 = "3082737fe8a98afda11cba7d9a20b6e56fe80c6153464beda04bec630758770b"


@dataclass(frozen=True)
class Server:
    """A database server which runs in a container.

    :param container: the name of the container
    :param image: the image to run
    :param port: the port of the server inside the container
    :param host_port: the port which reaches the server from this machine
    :param environment: the environment variables which set the server up
    :param variable: the environment variable which gives the server to the tests
    :param address: the value of that variable
    :param ready_command: the command which succeeds inside the container when
        the server accepts connections, or nothing to not wait for it
    """

    container: str
    image: str
    port: int
    host_port: int
    environment: dict[str, str]
    variable: str
    address: str
    ready_command: tuple[str, ...] = ()


SERVERS = {
    "postgresql": Server(
        container="pysqlx-test-postgres",
        image="postgres:17",
        port=5432,
        host_port=55432,
        environment={"POSTGRES_PASSWORD": PASSWORD},
        variable="PYSQLX_TEST_POSTGRESQL",
        address=f"postgres:{PASSWORD}@127.0.0.1:55432/postgres",
        ready_command=("pg_isready", "-h", "127.0.0.1", "-U", "postgres"),
    ),
    "mysql": Server(
        container="pysqlx-test-mysql",
        image="mysql:8.4",
        port=3306,
        host_port=53306,
        environment={"MYSQL_ROOT_PASSWORD": PASSWORD, "MYSQL_DATABASE": "pysqlx"},
        variable="PYSQLX_TEST_MYSQL",
        address=f"root:{PASSWORD}@127.0.0.1:53306/pysqlx",
        ready_command=("mysqladmin", "ping", "-h", "127.0.0.1", f"-p{PASSWORD}"),
    ),
    "sql-server": Server(
        container="pysqlx-test-sql-server",
        image="mcr.microsoft.com/mssql/server:2022-latest",
        port=1433,
        host_port=1433,
        environment={"ACCEPT_EULA": "Y", "MSSQL_SA_PASSWORD": SQL_SERVER_PASSWORD},
        variable="PYSQLX_TEST_MSSQL",
        address=f"sa:{SQL_SERVER_PASSWORD}@127.0.0.1:1433/master",
    ),
}

DEFAULT_SERVERS = ("postgresql", "mysql")


def run(*command: str, check: bool = True) -> int:
    """Run a command, and show it first."""
    print("+", " ".join(command), flush=True)
    return subprocess.run(command, check=check).returncode


def is_docker_running() -> bool:
    """Check whether Docker can be used."""
    if shutil.which("docker") is None:
        return False

    return subprocess.run(["docker", "info"], check=False, capture_output=True).returncode == 0


def use_downloaded_tools() -> None:
    """Let this script and the programs it starts find the downloaded tools."""
    os.environ["PATH"] = f"{TOOLS_PATH / 'bin'}{os.pathsep}{os.environ['PATH']}"


def download_tools() -> None:
    """Download Docker's client, Lima and Colima for an Intel Mac."""
    binaries = TOOLS_PATH / "bin"
    binaries.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as directory:
        archive = Path(directory) / "archive.tar.gz"

        # Lima finds its other files relative to its program, so keep its layout.
        download(LIMA_URL, LIMA_SHA256, archive)
        with tarfile.open(archive) as files:
            files.extractall(TOOLS_PATH, filter="data")

        download(DOCKER_URL, DOCKER_SHA256, archive)
        with tarfile.open(archive) as files:
            files.extractall(directory, filter="data")
        shutil.move(Path(directory) / "docker" / "docker", binaries / "docker")

    download(COLIMA_URL, COLIMA_SHA256, binaries / "colima")
    (binaries / "colima").chmod(0o755)


def start_colima() -> None:
    """Install and start Colima, which runs Docker on macOS."""
    if platform.system() != "Darwin":
        raise SystemExit("--colima is for macOS; start Docker yourself on this system")

    if platform.machine() == "x86_64":
        download_tools()
    else:
        run("brew", "install", "docker", "colima")

    run("colima", "start", "--cpu", "2", "--memory", "4")


def wait(server: Server) -> None:
    """Wait until a server accepts connections, or give up after the timeout.

    The images first start a temporary server, which only listens on a socket,
    so the commands connect to the address.
    """
    start = time.monotonic()

    while True:
        command = ["docker", "exec", server.container, *server.ready_command]

        if subprocess.run(command, check=False, capture_output=True).returncode == 0:
            print(f"{server.container} is ready after {time.monotonic() - start:.0f} seconds")
            return

        if time.monotonic() - start > TIMEOUT:
            raise SystemExit(f"{server.container} is not ready after {TIMEOUT:.0f} seconds")

        time.sleep(INTERVAL)


def up(names: list[str], colima: bool) -> None:
    """Start the servers, and wait until they accept connections."""
    if not is_docker_running():
        if not colima:
            raise SystemExit("Docker is not running; start it, or pass --colima on macOS")

        start_colima()

    for name in names:
        server = SERVERS[name]

        command = ["docker", "run", "-d", "--rm", "--name", server.container]

        for key, value in server.environment.items():
            command += ["-e", f"{key}={value}"]

        command += ["-p", f"{server.host_port}:{server.port}", server.image]

        run(*command)

    for name in names:
        if SERVERS[name].ready_command:
            wait(SERVERS[name])

    print("\nGive the servers to the tests with:")

    for name in names:
        print(f"  export {SERVERS[name].variable}={SERVERS[name].address}")


def down(names: list[str]) -> None:
    """Stop the servers, which removes their containers."""
    for name in names:
        run("docker", "stop", SERVERS[name].container, check=False)


def main() -> None:
    """Read the command line and act on it."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("up", "down"))
    parser.add_argument(
        "--servers",
        nargs="+",
        choices=tuple(SERVERS),
        default=None,
        help="the servers to act on (up: postgresql and mysql; down: all)",
    )
    parser.add_argument(
        "--colima",
        action="store_true",
        help="on macOS, install and start Colima when Docker is not running",
    )
    arguments = parser.parse_args()

    if platform.system() == "Darwin":
        use_downloaded_tools()

    if arguments.command == "up":
        up(arguments.servers or list(DEFAULT_SERVERS), arguments.colima)
    else:
        down(arguments.servers or list(SERVERS))


if __name__ == "__main__":
    main()
