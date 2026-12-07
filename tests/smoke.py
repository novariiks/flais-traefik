"""Exercise declared middleware plugins offline using their bundled testData."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time


def output(*command):
    return subprocess.check_output(command, text=True).strip()


def wait_for(container, predicate, timeout=60):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        state = json.loads(
            output("docker", "inspect", "--format", "{{json .State}}", container)
        )
        if predicate(state):
            return state
        if not state["Running"]:
            raise RuntimeError(f"Container exited unexpectedly: {state}")
        time.sleep(1)
    raise TimeoutError(f"Timed out waiting for container {container}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", nargs="?")
    args = parser.parse_args()
    image = args.image or "flais-traefik:" + output(
        sys.executable, "scripts/image.py", "tag"
    )
    imports = output("go", "list", "-f", '{{join .Imports " "}}', ".").split()
    modules = list(
        dict.fromkeys(
            output("go", "list", "-f", "{{.Module.Path}}", item) for item in imports
        )
    )
    if not modules:
        raise ValueError("No plugin imports found in plugins.go")
    containers = []
    with tempfile.TemporaryDirectory(prefix="traefik-smoke-") as temporary:
        directory = Path(temporary)
        try:
            # Inspect the image's manifests, rather than a host module cache.
            probe = output(
                "docker", "create", "--pull", "never", "--network", "none", image
            )
            containers.append(probe)
            local_plugins = {}
            middlewares = {}
            for index, module in enumerate(modules):
                alias = f"plugin{index}"
                manifest = directory / f"{alias}.yml"
                subprocess.run(
                    [
                        "docker",
                        "cp",
                        f"{probe}:/plugins-local/src/{module}/.traefik.yml",
                        str(manifest),
                    ],
                    check=True,
                )
                metadata = json.loads(output("yq", "-o=json", ".", str(manifest)))
                if metadata.get("type") != "middleware":
                    raise ValueError(
                        f"{module}: smoke test supports middleware plugins only"
                    )
                if metadata.get("import") != module:
                    raise ValueError(
                        f"{module}: bundled manifest import does not match module path"
                    )
                test_data = metadata.get("testData", {})
                if not isinstance(test_data, dict):
                    raise ValueError(f"{module}: testData must be a configuration map")
                local_plugins[alias] = {"moduleName": module}
                middlewares[alias] = {"plugin": {alias: test_data}}

            configuration = {
                "global": {"checkNewVersion": False, "sendAnonymousUsage": False},
                "log": {"level": "DEBUG"},
                "entryPoints": {"web": {"address": ":8080"}},
                "ping": {"manualRouting": True},
                "experimental": {
                    "abortOnPluginFailure": True,
                    "localPlugins": local_plugins,
                },
                "providers": {
                    "file": {"filename": "/tmp/smoke/dynamic.yml", "watch": False}
                },
            }
            dynamic = {
                "http": {
                    "routers": {
                        "smoke": {
                            "rule": "Path(`/ping`)",
                            "entryPoints": ["web"],
                            "middlewares": list(middlewares),
                            "service": "ping@internal",
                        }
                    },
                    "middlewares": middlewares,
                }
            }
            # JSON is valid YAML; use stdlib serialization for generated files.
            for name, content in [("static", configuration), ("dynamic", dynamic)]:
                (directory / f"{name}.yml").write_text(json.dumps(content))
            # The container runs with an arbitrary UID and must read these files.
            directory.chmod(0o755)
            for path in directory.iterdir():
                path.chmod(0o644)
            run = [
                "docker",
                "run",
                "--detach",
                "--pull",
                "never",
                "--network",
                "none",
                "--user",
                "65532:65532",
                "--read-only",
                "--cap-drop",
                "ALL",
                "--security-opt",
                "no-new-privileges",
                "--tmpfs",
                "/tmp:rw,noexec,nosuid",
                "--mount",
                f"type=bind,src={directory},dst=/tmp/smoke,readonly",
            ]

            def start(*extra):
                container = output(
                    *run, *extra, image, "--configFile=/tmp/smoke/static.yml"
                )
                containers.append(container)
                return container

            container = start()

            def ready(_state):
                # Check HTTP success, allowing plugins that transform the body.
                return (
                    subprocess.run(
                        [
                            "docker",
                            "exec",
                            container,
                            "wget",
                            "-qO",
                            "/dev/null",
                            "http://127.0.0.1:8080/ping",
                        ],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    ).returncode
                    == 0
                )

            wait_for(container, ready)
            print(
                f"PASS: {len(modules)} middleware(s) served a request offline, non-root, read-only"
            )

            for module in modules:
                broken = start(
                    "--tmpfs", f"/plugins-local/src/{module}:rw,noexec,nosuid"
                )
                state = wait_for(broken, lambda state: not state["Running"], timeout=15)
                logs = output("docker", "logs", broken)
                if state["ExitCode"] == 0 or f"plugins-local/src/{module}" not in logs:
                    raise RuntimeError(
                        f"Unexpected result when hiding {module}: {state}\n{logs}"
                    )
                print(f"PASS: startup rejected missing source for {module}")
        finally:
            for container in reversed(containers):
                subprocess.run(["docker", "logs", container], check=False)
                subprocess.run(
                    ["docker", "rm", "-f", container],
                    check=False,
                    stdout=subprocess.DEVNULL,
                )


if __name__ == "__main__":
    main()
