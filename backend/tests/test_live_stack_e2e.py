import os
import time
import docker
import pytest
import requests

LIVE_URL = os.getenv("LABBOX_LIVE_URL", "").rstrip("/")


def _get_host_docker_client(timeout: int = 10):
    if os.name == "nt" and os.environ.get("DOCKER_HOST", "").startswith("unix://"):
        return docker.DockerClient(base_url="npipe:////./pipe/docker_engine", timeout=timeout)
    return docker.from_env(timeout=timeout)


@pytest.mark.docker_integration
def test_real_docker_daemon_integration():
    try:
        client = _get_host_docker_client(timeout=5)
        client.ping()
    except Exception as exc:
        pytest.skip(f"Live Docker Engine unavailable on host: {exc}")
    assert client.version()["Version"]


@pytest.mark.docker_integration
def test_live_compose_stack_full_lab_persistence_monitoring_and_backup():
    if not LIVE_URL:
        pytest.skip("Set LABBOX_LIVE_URL (e.g. http://localhost) to run live Compose E2E.")

    client = _get_host_docker_client(timeout=10)
    unique = int(time.time())
    student_email = f"live_student_{unique}@labbox.edu"
    student_pass = "LiveStudentPass123"

    # 1. Register student against live PostgreSQL + Flask + Traefik
    reg = requests.post(
        f"{LIVE_URL}/api/auth/register",
        json={
            "email": student_email,
            "full_name": "Live Integration Student",
            "password": student_pass,
        },
        timeout=10,
    )
    assert reg.status_code == 201, reg.text
    stu_headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    created_volumes = []
    created_sessions = []

    try:
        # 2. Provision and verify Python 3.12, C++, and MySQL 8 real containers
        for slug in ("python", "cpp", "mysql"):
            create_res = requests.post(
                f"{LIVE_URL}/api/student/labs",
                headers=stu_headers,
                json={"template_slug": slug, "auto_start": True},
                timeout=30,
            )
            assert create_res.status_code == 201, f"{slug} create failed: {create_res.text}"
            sess = create_res.json()["session"]
            created_sessions.append(sess["id"])
            created_volumes.append(sess["volume_name"])
            assert sess["status"] == "running"

            container = client.containers.get(sess["container_name"])
            container.reload()
            assert container.status == "running"

            # Verify container hardening & resource limits
            host_cfg = container.attrs["HostConfig"]
            assert host_cfg["Privileged"] is False
            assert host_cfg["CapDrop"] == ["ALL"]
            assert "no-new-privileges:true" in (host_cfg.get("SecurityOpt") or [])
            assert host_cfg["NanoCpus"] > 0
            assert host_cfg["Memory"] > 0
            assert not host_cfg.get("PortBindings")
            mounts_str = str(container.attrs.get("Mounts", []))
            assert "/var/run/docker.sock" not in mounts_str

            # Verify Traefik routes to code-server over HTTP
            proxy_ok = False
            for _ in range(15):
                try:
                    ide_resp = requests.get(
                        f"{LIVE_URL}/",
                        headers={"Host": f"{sess['session_slug']}.labs.localhost"},
                        allow_redirects=False,
                        timeout=3,
                    )
                    if ide_resp.status_code in (200, 302):
                        proxy_ok = True
                        break
                except requests.RequestException:
                    pass
                time.sleep(1)
            assert proxy_ok, f"Traefik did not route code-server for {sess['session_slug']}"

            # Execute real workload and write persistent artifact
            if slug == "python":
                exit_code, out = container.exec_run(
                    [
                        "sh",
                        "-c",
                        "printf 'print(\"LABBOX_PY_OK\")\\n' > /home/coder/workspace/persist_check.py && python3 /home/coder/workspace/persist_check.py",
                    ]
                )
                assert exit_code == 0, out.decode()
                assert "LABBOX_PY_OK" in out.decode()
            elif slug == "cpp":
                exit_code, out = container.exec_run(
                    [
                        "sh",
                        "-c",
                        "printf '#include <iostream>\\nint main(){std::cout<<\"LABBOX_CPP_OK\"<<std::endl;return 0;}\\n' > /home/coder/workspace/persist_check.cpp && g++ /home/coder/workspace/persist_check.cpp -o /home/coder/workspace/persist_bin && /home/coder/workspace/persist_bin",
                    ]
                )
                assert exit_code == 0, out.decode()
                assert "LABBOX_CPP_OK" in out.decode()
            elif slug == "mysql":
                mysql_ready = False
                for _ in range(90):
                    rc, _ = container.exec_run(
                        [
                            "sh",
                            "-c",
                            "test -f /home/coder/.my.cnf && mysqladmin --defaults-file=/home/coder/.my.cnf ping --silent",
                        ]
                    )
                    if rc == 0:
                        mysql_ready = True
                        break
                    time.sleep(1)
                assert mysql_ready, "MySQL daemon inside mysql-lab container did not become ready"
                rc, out = container.exec_run(
                    [
                        "sh",
                        "-c",
                        "mysql --defaults-file=/home/coder/.my.cnf -e 'CREATE TABLE IF NOT EXISTS verify_t(v VARCHAR(32)); INSERT INTO verify_t VALUES (\"LABBOX_SQL_OK\"); SELECT v FROM verify_t;'",
                    ]
                )
                assert rc == 0, out.decode()
                assert "LABBOX_SQL_OK" in out.decode()

            # Stop and restart to verify persistent storage survival
            stop_res = requests.post(
                f"{LIVE_URL}/api/student/labs/{sess['id']}/stop",
                headers=stu_headers,
                timeout=20,
            )
            assert stop_res.status_code == 200, stop_res.text
            assert stop_res.json()["session"]["status"] == "stopped"

            restart_res = requests.post(
                f"{LIVE_URL}/api/student/labs/{sess['id']}/restart",
                headers=stu_headers,
                timeout=20,
            )
            assert restart_res.status_code == 200, restart_res.text
            assert restart_res.json()["session"]["status"] == "running"

            container.reload()
            if slug == "python":
                rc, out = container.exec_run(["python3", "/home/coder/workspace/persist_check.py"])
                assert rc == 0 and "LABBOX_PY_OK" in out.decode()
            elif slug == "cpp":
                rc, out = container.exec_run(["/home/coder/workspace/persist_bin"])
                assert rc == 0 and "LABBOX_CPP_OK" in out.decode()
            elif slug == "mysql":
                for _ in range(20):
                    rc, _ = container.exec_run(
                        [
                            "sh",
                            "-c",
                            "test -f /home/coder/.my.cnf && mysqladmin --defaults-file=/home/coder/.my.cnf ping --silent",
                        ]
                    )
                    if rc == 0:
                        break
                    time.sleep(1)
                rc, out = container.exec_run(
                    ["sh", "-c", "mysql --defaults-file=/home/coder/.my.cnf -e 'SELECT v FROM verify_t;'"]
                )
                assert rc == 0 and "LABBOX_SQL_OK" in out.decode()

            # Delete session (frees concurrent quota for next template while preserving volume)
            del_res = requests.delete(
                f"{LIVE_URL}/api/student/labs/{sess['id']}",
                headers=stu_headers,
                timeout=20,
            )
            assert del_res.status_code == 200, del_res.text
            assert del_res.json()["workspace_preserved"] is True

        # 3. Instructor Monitoring, Backup, and Restore verification
        inst_login = requests.post(
            f"{LIVE_URL}/api/auth/login",
            json={
                "email": os.getenv("INSTRUCTOR_ADMIN_EMAIL", "instructor@labbox.edu"),
                "password": os.getenv("INSTRUCTOR_ADMIN_PASSWORD", "ChangeMe!Instructor123"),
                "portal": "instructor",
            },
            timeout=10,
        )
        assert inst_login.status_code == 200, inst_login.text
        inst_headers = {"Authorization": f"Bearer {inst_login.json()['access_token']}"}

        mon = requests.get(
            f"{LIVE_URL}/api/instructor/monitoring", headers=inst_headers, timeout=10
        )
        assert mon.status_code == 200
        tel = mon.json()["telemetry"]
        assert tel["docker"]["available"] is True
        assert tel["prometheus"]["available"] is True
        assert tel["cadvisor"]["available"] is True

        backups_list = requests.get(
            f"{LIVE_URL}/api/instructor/backups", headers=inst_headers, timeout=10
        )
        assert backups_list.status_code == 200
        py_ws = next(
            w for w in backups_list.json()["workspaces"] if w["volume_name"] == created_volumes[0]
        )

        bk_create = requests.post(
            f"{LIVE_URL}/api/instructor/backups",
            headers=inst_headers,
            json={"workspace_id": py_ws["id"]},
            timeout=30,
        )
        assert bk_create.status_code == 201, bk_create.text
        backup_rec = bk_create.json()["backup"]
        assert backup_rec["status"] == "completed"
        assert backup_rec["size_bytes"] > 0

        restore_res = requests.post(
            f"{LIVE_URL}/api/instructor/backups/{backup_rec['id']}/restore",
            headers=inst_headers,
            json={"confirm_overwrite": True, "target_mode": "new_volume"},
            timeout=30,
        )
        assert restore_res.status_code == 200, restore_res.text
        restored_vol = restore_res.json()["target_volume"]
        created_volumes.append(restored_vol)

        # Verify restored Docker volume actually contains persist_check.py
        verifier = client.containers.run(
            "alpine:3.20",
            command="cat /check/persist_check.py",
            detach=True,
            volumes={restored_vol: {"bind": "/check", "mode": "ro"}},
        )
        try:
            wait_res = verifier.wait(timeout=15)
            assert wait_res["StatusCode"] == 0
            out = verifier.logs()
            assert "LABBOX_PY_OK" in out.decode()
        finally:
            verifier.remove(force=True)

    finally:
        for vol_name in set(created_volumes):
            try:
                client.volumes.get(vol_name).remove(force=True)
            except Exception:
                pass

