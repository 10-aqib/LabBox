import docker
from docker.errors import NotFound
import pytest
from app.extensions import db
from app.models.lab_session import LabSession
from app.models.lab_template import LabTemplate
from app.services.docker_service import DockerService, DockerUnavailableError
from tests.conftest import auth_headers


class RecordingContainer:
    def __init__(self, cid, name, kwargs):
        self.id = cid
        self.name = name
        self.kwargs = kwargs
        self.status = "running"
        self.labels = kwargs.get("labels", {})
        self.stopped = False
        self.restarted = False
        self.removed = False

    def reload(self):
        return None

    def start(self):
        self.status = "running"

    def stop(self, timeout=10):
        self.stopped = True
        self.status = "exited"

    def restart(self, timeout=10):
        self.restarted = True
        self.status = "running"

    def remove(self, force=False):
        self.removed = True

    def stats(self, stream=False):
        return {
            "cpu_stats": {
                "cpu_usage": {"total_usage": 200_000_000, "percpu_usage": [1]},
                "system_cpu_usage": 1_000_000_000,
                "online_cpus": 1,
            },
            "precpu_stats": {
                "cpu_usage": {"total_usage": 100_000_000},
                "system_cpu_usage": 500_000_000,
            },
            "memory_stats": {"usage": 134217728, "limit": 1073741824},
        }


class RecordingDockerClient:
    """In-memory Docker SDK test double used strictly to inspect Docker SDK arguments in unit tests."""

    def __init__(self):
        self.containers_map = {}
        self.volumes_map = {}
        self.networks_map = {}
        self.containers = self._Containers(self)
        self.volumes = self._Volumes(self)
        self.networks = self._Networks(self)

    def ping(self):
        return True

    def version(self):
        return {"Version": "27.3.1", "ApiVersion": "1.47"}

    class _Containers:
        def __init__(self, parent):
            self.p = parent

        def get(self, ref):
            if ref in self.p.containers_map:
                return self.p.containers_map[ref]
            for c in self.p.containers_map.values():
                if c.id == ref:
                    return c
            raise NotFound("not found")

        def run(self, **kwargs):
            name = kwargs.get("name", f"ephemeral-{len(self.p.containers_map)}")
            c = RecordingContainer(f"cid-{len(self.p.containers_map)+1}", name, kwargs)
            self.p.containers_map[name] = c
            return c

        def list(self, all=False, filters=None):
            return list(self.p.containers_map.values())

    class _Volumes:
        def __init__(self, parent):
            self.p = parent

        def get(self, name):
            if name not in self.p.volumes_map:
                raise NotFound("vol not found")
            return self.p.volumes_map[name]

        def create(self, name, labels=None):
            vol = type("Vol", (), {"name": name, "labels": labels or {}})()
            self.p.volumes_map[name] = vol
            return vol

    class _Networks:
        def __init__(self, parent):
            self.p = parent

        def get(self, name):
            if name not in self.p.networks_map:
                raise NotFound("net not found")
            return self.p.networks_map[name]

        def create(self, name, **kwargs):
            net = {"name": name, **kwargs}
            self.p.networks_map[name] = net
            return net


def test_student_dashboard_lists_three_templates(client, student_a):
    headers = auth_headers(client, student_a["email"], student_a["password"])
    resp = client.get("/api/student/dashboard", headers=headers)
    assert resp.status_code == 200
    slugs = [t["slug"] for t in resp.get_json()["templates"]]
    assert slugs == ["python", "cpp", "mysql"]


def test_create_lab_returns_503_honestly_when_docker_unavailable(
    client, student_a, monkeypatch
):
    def fail_client(self):
        raise DockerUnavailableError("Docker socket unavailable")

    monkeypatch.setattr(DockerService, "_get_client", fail_client)

    headers = auth_headers(client, student_a["email"], student_a["password"])
    resp = client.post(
        "/api/student/labs",
        headers=headers,
        json={"template_slug": "python", "auto_start": True},
    )
    assert resp.status_code == 503
    data = resp.get_json()
    assert data["error"]["code"] == "DOCKER_UNAVAILABLE"
    assert data["error"]["details"]["session"]["status"] == "error"


@pytest.mark.parametrize("slug", ["python", "cpp", "mysql"])
def test_full_lab_lifecycle_and_hardening_for_all_languages(
    client, student_a, monkeypatch, slug
):
    fake_docker = RecordingDockerClient()
    monkeypatch.setattr(
        "app.routes.student._get_docker_service",
        lambda: DockerService(client=fake_docker),
    )

    headers = auth_headers(client, student_a["email"], student_a["password"])
    create = client.post(
        "/api/student/labs",
        headers=headers,
        json={"template_slug": slug, "auto_start": True},
    )
    assert create.status_code == 201
    sess = create.get_json()["session"]
    assert sess["status"] == "running"
    assert sess["ide_url"].startswith("http://")

    # Verify Docker security hardening & isolation parameters
    container = fake_docker.containers_map[sess["container_name"]]
    assert container.kwargs["privileged"] is False
    assert container.kwargs["cap_drop"] == ["ALL"]
    assert container.kwargs["security_opt"] == ["no-new-privileges:true"]
    assert container.kwargs["pids_limit"] == 256
    assert container.kwargs["nano_cpus"] == int(sess["cpu_limit"] * 1_000_000_000)
    assert container.kwargs["mem_limit"] == f"{sess['memory_limit_mb']}m"
    assert "/var/run/docker.sock" not in str(container.kwargs["volumes"])
    assert "ports" not in container.kwargs

    # Stop -> Restart -> Delete
    stop_res = client.post(f"/api/student/labs/{sess['id']}/stop", headers=headers)
    assert stop_res.status_code == 200
    assert stop_res.get_json()["session"]["status"] == "stopped"

    restart_res = client.post(f"/api/student/labs/{sess['id']}/restart", headers=headers)
    assert restart_res.status_code == 200
    assert restart_res.get_json()["session"]["status"] == "running"

    del_res = client.delete(f"/api/student/labs/{sess['id']}", headers=headers)
    assert del_res.status_code == 200
    assert del_res.get_json()["workspace_preserved"] is True
    assert container.removed is True


def test_quota_enforcement_blocks_excess_labs(client, student_a, monkeypatch):
    fake_docker = RecordingDockerClient()
    monkeypatch.setattr(
        "app.routes.student._get_docker_service",
        lambda: DockerService(client=fake_docker),
    )
    headers = auth_headers(client, student_a["email"], student_a["password"])

    # Template quota is 1 per language
    first = client.post(
        "/api/student/labs", headers=headers, json={"template_slug": "python"}
    )
    assert first.status_code == 201
    dup = client.post(
        "/api/student/labs", headers=headers, json={"template_slug": "python"}
    )
    assert dup.status_code == 409

    # User concurrent quota is 2 total
    second = client.post(
        "/api/student/labs", headers=headers, json={"template_slug": "cpp"}
    )
    assert second.status_code == 201
    third = client.post(
        "/api/student/labs", headers=headers, json={"template_slug": "mysql"}
    )
    assert third.status_code == 429
    assert third.get_json()["error"]["code"] == "QUOTA_EXCEEDED"


@pytest.mark.docker_integration
def test_real_docker_daemon_integration():
    try:
        client = docker.from_env(timeout=3)
        client.ping()
    except Exception as exc:
        pytest.skip(f"Live Docker Engine unavailable on host: {exc}")
    assert client.version()["Version"]

