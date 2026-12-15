from datetime import datetime, timedelta, timezone
from typing import Any
import requests
from flask import current_app
from app.services.docker_service import DockerService, DockerUnavailableError


class MonitoringService:
    def __init__(self, docker_service: DockerService | None = None):
        self.docker_service = docker_service or DockerService()

    def _query_prometheus(self, promql: str) -> tuple[bool, list[dict], str | None]:
        base_url = current_app.config.get("PROMETHEUS_URL", "").rstrip("/")
        if not base_url:
            return False, [], "PROMETHEUS_URL is not configured."
        try:
            resp = requests.get(
                f"{base_url}/api/v1/query",
                params={"query": promql},
                timeout=(0.5, 1.5),
            )
            resp.raise_for_status()
            payload = resp.json()
            if payload.get("status") != "success":
                return False, [], payload.get("error", "Prometheus query failed.")
            return True, payload.get("data", {}).get("result", []), None
        except requests.RequestException as exc:
            return False, [], f"Prometheus unreachable: {exc}"

    def _query_prometheus_range(
        self, promql: str, minutes: int = 60, step: str = "5m"
    ) -> tuple[bool, list[dict], str | None]:
        base_url = current_app.config.get("PROMETHEUS_URL", "").rstrip("/")
        if not base_url:
            return False, [], "PROMETHEUS_URL is not configured."
        end = datetime.now(timezone.utc)
        start = end - timedelta(minutes=minutes)
        try:
            resp = requests.get(
                f"{base_url}/api/v1/query_range",
                params={
                    "query": promql,
                    "start": int(start.timestamp()),
                    "end": int(end.timestamp()),
                    "step": step,
                },
                timeout=(0.5, 1.5),
            )
            resp.raise_for_status()
            payload = resp.json()
            if payload.get("status") != "success":
                return False, [], payload.get("error", "Prometheus range query failed.")
            return True, payload.get("data", {}).get("result", []), None
        except requests.RequestException as exc:
            return False, [], f"Prometheus unreachable: {exc}"

    def check_cadvisor(self) -> dict[str, Any]:
        url = current_app.config.get("CADVISOR_URL", "").rstrip("/")
        if not url:
            return {"available": False, "error": "CADVISOR_URL not configured."}
        try:
            resp = requests.get(f"{url}/healthz", timeout=(0.5, 1.5))
            return {
                "available": resp.status_code == 200,
                "status_code": resp.status_code,
                "error": None if resp.status_code == 200 else f"HTTP {resp.status_code}",
            }
        except requests.RequestException as exc:
            return {"available": False, "error": f"cAdvisor unreachable: {exc}"}

    def get_telemetry(self, running_sessions: list) -> dict[str, Any]:
        docker_health = self.docker_service.health_check()
        cadvisor_health = self.check_cadvisor()

        prom_ok, cpu_series, prom_err = self._query_prometheus_range(
            'avg(rate(container_cpu_usage_seconds_total{container_label_labbox_managed="true"}[2m])) * 100'
        )
        mem_ok, mem_series, _ = (
            self._query_prometheus_range(
                'sum(container_memory_working_set_bytes{container_label_labbox_managed="true"}) / 1024 / 1024'
            )
            if prom_ok
            else (False, [], prom_err)
        )

        timeseries = []
        if prom_ok and (cpu_series or mem_series):
            cpu_vals = {
                int(ts): round(float(val), 2)
                for ts, val in (cpu_series[0].get("values", []) if cpu_series else [])
            }
            mem_vals = {
                int(ts): round(float(val), 2)
                for ts, val in (mem_series[0].get("values", []) if mem_series else [])
            }
            all_ts = sorted(set(cpu_vals.keys()) | set(mem_vals.keys()))
            for ts in all_ts:
                dt = datetime.fromtimestamp(ts, tz=timezone.utc)
                timeseries.append(
                    {
                        "timestamp": dt.isoformat(),
                        "label": dt.strftime("%H:%M"),
                        "cpu_percent": cpu_vals.get(ts),
                        "memory_mb": mem_vals.get(ts),
                    }
                )

        container_metrics = []
        total_cpu_percent = None
        total_memory_mb = None

        if docker_health["available"]:
            cpu_acc = 0.0
            mem_acc = 0.0
            measured = 0
            for sess in running_sessions:
                if not sess.container_id and not sess.container_name:
                    continue
                stats = self.docker_service.get_container_stats(
                    sess.container_id or sess.container_name
                )
                if stats:
                    measured += 1
                    cpu_acc += stats["cpu_percent"]
                    mem_acc += stats["memory_usage_mb"]
                    container_metrics.append(
                        {
                            "session_id": sess.id,
                            "session_slug": sess.session_slug,
                            "container_name": sess.container_name,
                            **stats,
                        }
                    )
            if measured > 0:
                total_cpu_percent = round(cpu_acc / measured, 2)
                total_memory_mb = round(mem_acc, 2)

        return {
            "telemetry_source": (
                "prometheus"
                if prom_ok
                else ("docker_stats" if docker_health["available"] else "unavailable")
            ),
            "prometheus": {
                "available": prom_ok,
                "url": current_app.config.get("PROMETHEUS_URL"),
                "error": prom_err,
            },
            "cadvisor": cadvisor_health,
            "grafana": {
                "url": current_app.config.get("GRAFANA_URL"),
            },
            "docker": docker_health,
            "summary": {
                "running_containers": docker_health["running_lab_containers"],
                "avg_cpu_percent": total_cpu_percent,
                "total_memory_mb": total_memory_mb,
            },
            "timeseries": timeseries,
            "containers": container_metrics,
        }

