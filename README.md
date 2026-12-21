# HTTP Monitor Cloud Coursework

A Flask service that registers HTTP endpoints, checks them on a schedule and stores success and failure counters in PostgreSQL. The project provides a Docker Compose setup, standalone Kubernetes manifests and a Helm chart.

![Flask routes read and write PostgreSQL. A scheduled worker loads each address, requests its endpoint and updates the counters.](docs/monitor-architecture.png)

## Local run

Start from the repository root in PowerShell.

```powershell
$env:MONITOR_DB_PASSWORD = 'local-development-value'
docker compose up --build
```

Compose exposes the API at `http://localhost:5000` and configures one check per minute. Wait for PostgreSQL and the API to be available. The example registers the monitor's own list route using the Compose service name, which is reachable from inside the container.

```powershell
$api = 'http://localhost:5000/api/server'
$body = @{ address = 'http://web:5000/api/server/all' } | ConvertTo-Json
$record = Invoke-RestMethod -Uri $api -Method Post -ContentType 'application/json' -Body $body
Invoke-RestMethod -Uri "${api}?id=$($record.id)"
```

| Method and path | Result |
| --- | --- |
| `POST /api/server` | Registers the JSON `address` and returns its `id` |
| `GET /api/server?id=…` | Returns one record and its counters, or HTTP 404 for an unknown ID |
| `GET /api/server/all` | Lists registered addresses and their latest counters |

A new record starts with `success: 0` and `failure: 0`. After the checker receives HTTP 200, the success counter increases. A non-200 response or a connection error increases the failure counter and records `last_failure`. The checks record counters and timestamps. [Service code](main.py)

## Read the counters across checks

```mermaid
flowchart LR
    start["Register endpoint · success 0, failure 0"] --> check["Run one scheduled check"]
    check -->|"HTTP 200"| ok["Increment success"]
    check -->|"Other status or connection error"| fail["Increment failure and set last_failure"]
    ok --> commit["Persist counters"]
    fail --> commit
    commit --> read["Read back via GET"]
```

The table shows the counter transitions verified by calling the checker with one in-memory record and controlled HTTP responses. You can inspect these fields independently with `GET /api/server?id=…`. A later success preserves the most recent failure timestamp.

| Event | `success` | `failure` | `last_failure` |
| --- | ---: | ---: | --- |
| Registration | 0 | 0 | `null` |
| HTTP 200 | 1 | 0 | `null` |
| HTTP 503 | 1 | 1 | Time of this check, recorded in UTC |
| HTTP 200 | 2 | 1 | Previous failure time |

Both counters measure cumulative checks since registration. The Compose stack uses a one-minute interval. [Storage and scheduler code](main.py) · [Compose settings](docker-compose.yml)

## Kubernetes and Helm

The [Helm chart](kuber/http-monitor/) defines the API Deployment, Service and CPU-based HorizontalPodAutoscaler and the PostgreSQL StatefulSet with persistent storage. Supply your own image and database Secret values. The PostgreSQL manifest represents the coursework deployment and requires deployment-specific configuration.

```powershell
helm lint kuber/http-monitor --set-string database.secret.password=docs-local-value
helm template monitor kuber/http-monitor --set-string database.secret.password=docs-local-value
```

The [standalone manifests](kuber/) show the corresponding resource definitions. The visual architecture describes one checking process. Every application replica started through the service entry point starts its own scheduler.

## License

The original Flask service and its Docker, Kubernetes, and Helm configuration are licensed under the [MIT License](LICENSE). External dependencies and container images follow their respective licenses.
