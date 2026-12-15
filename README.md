# HTTP Monitor Cloud Coursework

A Flask service that records HTTP endpoint status and latency in PostgreSQL. The coursework includes a Docker Compose development environment, Kubernetes manifests, and a Helm chart with autoscaling.

## Local run

From the repository root, set `MONITOR_DB_PASSWORD` to a development-only password and start the services.

```powershell
$env:MONITOR_DB_PASSWORD = 'local-development-value'
docker compose up --build
```

The service uses `POST /api/server` to register an endpoint and `GET /api/server/all` to read the current observations. Only add endpoints you manage or are allowed to monitor.

## Kubernetes

The chart is in `kuber/http-monitor`. Supply your own values for the database secret and the application image. The flat manifests in `kuber` document the original deployment; fill in the database Secret for your environment before applying those manifests.

```powershell
helm lint kuber/http-monitor --set-string database.secret.password=local-development-value
```

The chart groups the stateless monitor, a persistent PostgreSQL backend, the service endpoints, and the autoscaling definition.
