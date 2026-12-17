"""Start and stop the throwaway database servers which the tests of the clients use.

The servers run as Docker containers. Run it with ``make servers-up``,
``make servers-down`` and ``make sql-server-up``, or directly::

    python .github/scripts/test_servers.py up
    python .github/scripts/test_servers.py up --servers sql-server --colima
    python .github/scripts/test_servers.py down

``--colima`` installs and starts Colima on macOS when Docker is not running,
which is how the workflows get Docker on a macOS runner.

The addresses to give to the tests, as the environment variables which
``tests/conftest.py`` reads, are printed after the servers are started and
PostgreSQL and MySQL accept connections. SQL Server has its own wait, in
``wait_for_sql_server.py``.
"""

import argparse
import platform
import shutil
import subprocess
import time
from dataclasses import dataclass

PASSWORD = "pysqlx_test"
SQL_SERVER_PASSWORD = "Pysqlx_test_1"
TIMEOUT = 120.0
INTERVAL = 1.0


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


def start_colima() -> None:
    """Install and start Colima, which runs Docker on macOS."""
    if platform.system() != "Darwin":
        raise SystemExit("--colima is for macOS; start Docker yourself on this system")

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

    if arguments.command == "up":
        up(arguments.servers or list(DEFAULT_SERVERS), arguments.colima)
    else:
        down(arguments.servers or list(SERVERS))


if __name__ == "__main__":
    main()
