import logging
from typing import Any
import docker
from docker.errors import APIError, DockerException, ImageNotFound, NotFound
from flask import current_app
from app.config.settings import ALLOWED_IMAGE_ALLOWLIST
from app.models.lab_session import LabSession
from app.models.lab_template import LabTemplate
from app.models.workspace import Workspace
from app.utils.security import derive_session_password

logger = logging.getLogger(__name__)


class DockerUnavailableError(RuntimeError):
    pass


class ContainerOperationError(RuntimeError):
    pass


class DockerService:
    def __init__(self, client=None):
        self._injected_client = client

    def _get_client(self):
        if self._injected_client is not None:
            return self._injected_client
        try:
            docker_host = current_app.config.get("DOCKER_HOST")
            if docker_host:
                client = docker.DockerClient(base_url=docker_host, timeout=10)
            else:
                client = docker.from_env(timeout=10)
            client.ping()
            return client
        except DockerException as exc:
            raise DockerUnavailableError(
                f"Docker Engine is unavailable: {exc}"
            ) from exc

    def health_check(self) -> dict[str, Any]:
        try:
            client = self._get_client()
            info = client.version()
            managed = client.containers.list(
                filters={"label": "labbox.managed=true", "status": "running"}
            )
            return {
                "available": True,
                "version": info.get("Version"),
                "api_version": info.get("ApiVersion"),
                "running_lab_containers": len(managed),
                "error": None,
            }
        except DockerUnavailableError as exc:
            return {
                "available": False,
                "version": None,
                "api_version": None,
                "running_lab_containers": None,
                "error": str(exc),
            }
        except DockerException as exc:
            return {
                "available": False,
                "version": None,
                "api_version": None,
                "running_lab_containers": None,
                "error": str(exc),
            }

    def ensure_isolated_network(self, client, network_name: str) -> None:
        try:
            client.networks.get(network_name)
        except NotFound:
            # Disable inter-container communication (ICC) on the student lab bridge
            client.networks.create(
                name=network_name,
                driver="bridge",
                options={"com.docker.network.bridge.enable_icc": "false"},
                labels={"labbox.managed": "true", "labbox.purpose": "student-labs"},
            )

    def ensure_volume(self, volume_name: str, user_id: int, template_slug: str) -> dict:
        client = self._get_client()
        try:
            vol = client.volumes.get(volume_name)
            return {"name": vol.name, "created": False}
        except NotFound:
            vol = client.volumes.create(
                name=volume_name,
                labels={
                    "labbox.managed": "true",
                    "labbox.user_id": str(user_id),
                    "labbox.template": template_slug,
                },
            )
            return {"name": vol.name, "created": True}

    def build_ide_url(self, session_slug: str) -> str:
        scheme = current_app.config.get("LAB_URL_SCHEME", "http")
        base_domain = current_app.config.get("LAB_BASE_DOMAIN", "labs.localhost")
        return f"{scheme}://{session_slug}.{base_domain}"

    def build_traefik_labels(
        self, session: LabSession, template: LabTemplate
    ) -> dict[str, str]:
        base_domain = current_app.config.get("LAB_BASE_DOMAIN", "labs.localhost")
        scheme = current_app.config.get("LAB_URL_SCHEME", "http")
        router = f"labbox-{session.session_slug}"
        labels = {
            "traefik.enable": "true",
            "traefik.docker.network": current_app.config.get(
                "LAB_NETWORK_NAME", "labbox_labs_net"
            ),
            f"traefik.http.routers.{router}.rule": (
                f"Host(`{session.session_slug}.{base_domain}`)"
            ),
            f"traefik.http.services.{router}.loadbalancer.server.port": str(
                template.default_port
            ),
            "labbox.managed": "true",
            "labbox.session_id": str(session.id),
            "labbox.session_slug": session.session_slug,
            "labbox.user_id": str(session.user_id),
            "labbox.template": template.slug,
        }
        if scheme == "https":
            labels[f"traefik.http.routers.{router}.entrypoints"] = "websecure"
            labels[f"traefik.http.routers.{router}.tls"] = "true"
            labels[f"traefik.http.routers.{router}.tls.certresolver"] = "letsencrypt"
        else:
            labels[f"traefik.http.routers.{router}.entrypoints"] = "web"
        return labels

    def start_lab_container(
        self, session: LabSession, template: LabTemplate, workspace: Workspace
    ) -> dict[str, Any]:
        if template.docker_image not in ALLOWED_IMAGE_ALLOWLIST:
            raise ContainerOperationError(
                f"Image '{template.docker_image}' is not in the approved LabBox allowlist."
            )

        client = self._get_client()
        network_name = current_app.config.get("LAB_NETWORK_NAME", "labbox_labs_net")
        self.ensure_isolated_network(client, network_name)
        self.ensure_volume(workspace.volume_name, session.user_id, template.slug)

        container_name = f"labbox-{session.session_slug}"
        session_password = derive_session_password(session.session_slug)

        try:
            existing = client.containers.get(container_name)
            if existing.status != "running":
                existing.start()
                existing.reload()
            if existing.status != "running":
                raise ContainerOperationError(
                    f"Container {container_name} failed to enter running state (status={existing.status})."
                )
            return {
                "container_id": existing.id,
                "container_name": existing.name,
                "status": existing.status,
                "ide_url": self.build_ide_url(session.session_slug),
            }
        except NotFound:
            pass

        env_vars = {
            "PASSWORD": session_password,
            "LABBOX_SESSION_SLUG": session.session_slug,
            "LABBOX_TEMPLATE": template.slug,
            "LABBOX_USER_ID": str(session.user_id),
        }
        if template.slug == "mysql":
            env_vars["MYSQL_DATABASE"] = "labdb"
            env_vars["MYSQL_USER"] = "labstudent"
            env_vars["MYSQL_PASSWORD"] = session_password[:16]
            env_vars["MYSQL_ROOT_PASSWORD"] = f"root_{session_password[:16]}"

        nano_cpus = int(float(session.cpu_limit) * 1_000_000_000)
        mem_limit = f"{int(session.memory_limit_mb)}m"
        labels = self.build_traefik_labels(session, template)

        try:
            container = client.containers.run(
                image=template.docker_image,
                name=container_name,
                detach=True,
                network=network_name,
                environment=env_vars,
                volumes={
                    workspace.volume_name: {
                        "bind": workspace.mount_path,
                        "mode": "rw",
                    }
                },
                tmpfs={"/tmp": "rw,nosuid,size=256m"},  # nosec B108 - container tmpfs mount point
                nano_cpus=nano_cpus,
                mem_limit=mem_limit,
                memswap_limit=mem_limit,
                pids_limit=256,
                privileged=False,
                cap_drop=["ALL"],
                security_opt=["no-new-privileges:true"],
                labels=labels,
                restart_policy={"Name": "unless-stopped"},
            )
            container.reload()
            if container.status != "running":
                raise ContainerOperationError(
                    f"Container created but status is '{container.status}'."
                )
            return {
                "container_id": container.id,
                "container_name": container.name,
                "status": container.status,
                "ide_url": self.build_ide_url(session.session_slug),
            }
        except ImageNotFound as exc:
            raise ContainerOperationError(
                f"Lab image '{template.docker_image}' is not pulled/built on this Docker host."
            ) from exc
        except APIError as exc:
            raise ContainerOperationError(f"Docker API error: {exc.explanation}") from exc

    def stop_lab_container(self, container_ref: str) -> bool:
        if not container_ref:
            return False
        client = self._get_client()
        try:
            container = client.containers.get(container_ref)
            if container.status == "running":
                container.stop(timeout=10)
            return True
        except NotFound:
            return False
        except APIError as exc:
            raise ContainerOperationError(f"Failed to stop container: {exc}") from exc

    def restart_lab_container(self, container_ref: str) -> dict[str, Any]:
        client = self._get_client()
        try:
            container = client.containers.get(container_ref)
            container.restart(timeout=10)
            container.reload()
            if container.status != "running":
                raise ContainerOperationError(
                    f"Container failed to restart (status={container.status})."
                )
            return {"container_id": container.id, "status": container.status}
        except NotFound as exc:
            raise ContainerOperationError("Container no longer exists on Docker host.") from exc
        except APIError as exc:
            raise ContainerOperationError(f"Failed to restart container: {exc}") from exc

    def remove_lab_container(self, container_ref: str) -> bool:
        if not container_ref:
            return False
        client = self._get_client()
        try:
            container = client.containers.get(container_ref)
            container.remove(force=True)
            return True
        except NotFound:
            return False
        except APIError as exc:
            raise ContainerOperationError(f"Failed to remove container: {exc}") from exc

    def remove_volume(self, volume_name: str) -> bool:
        if not volume_name:
            return False
        client = self._get_client()
        try:
            vol = client.volumes.get(volume_name)
            vol.remove(force=False)
            return True
        except NotFound:
            return False
        except APIError as exc:
            raise ContainerOperationError(f"Failed to remove volume: {exc}") from exc

    def get_container_stats(self, container_ref: str) -> dict[str, Any] | None:
        if not container_ref:
            return None
        try:
            client = self._get_client()
            container = client.containers.get(container_ref)
            container.reload()
            if container.status != "running":
                return {
                    "status": container.status,
                    "cpu_percent": 0.0,
                    "memory_usage_mb": 0.0,
                    "memory_limit_mb": 0.0,
                }
            raw = container.stats(stream=False)
            cpu_delta = (
                raw["cpu_stats"]["cpu_usage"]["total_usage"]
                - raw["precpu_stats"]["cpu_usage"]["total_usage"]
            )
            system_delta = (
                raw["cpu_stats"].get("system_cpu_usage", 0)
                - raw["precpu_stats"].get("system_cpu_usage", 0)
            )
            online_cpus = raw["cpu_stats"].get("online_cpus") or len(
                raw["cpu_stats"]["cpu_usage"].get("percpu_usage") or [1]
            )
            cpu_percent = 0.0
            if system_delta > 0 and cpu_delta > 0:
                cpu_percent = round((cpu_delta / system_delta) * online_cpus * 100.0, 2)
            mem_usage = raw["memory_stats"].get("usage", 0)
            mem_limit = raw["memory_stats"].get("limit", 0)
            return {
                "status": container.status,
                "cpu_percent": cpu_percent,
                "memory_usage_mb": round(mem_usage / (1024 * 1024), 2),
                "memory_limit_mb": round(mem_limit / (1024 * 1024), 2),
            }
        except (DockerUnavailableError, NotFound, KeyError, APIError):
            return None

    def list_managed_containers(self) -> list[dict[str, Any]]:
        client = self._get_client()
        containers = client.containers.list(all=True, filters={"label": "labbox.managed=true"})
        return [
            {
                "id": c.id,
                "name": c.name,
                "status": c.status,
                "labels": c.labels,
            }
            for c in containers
        ]
