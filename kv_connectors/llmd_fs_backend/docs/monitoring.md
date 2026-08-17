# Monitoring (KV offload)

User-facing monitoring manifests, Grafana dashboards, and operator deployment guides for `llm-d-kv-cache` are consolidated in [llm-d/llm-d](https://github.com/llm-d/llm-d).

To deploy Prometheus and Grafana or view available dashboards, follow the official llm-d observability guides:
- [llm-d Observability Setup & Dashboards](https://github.com/llm-d/llm-d/blob/main/docs/operations/observability/setup.md)
- [Install Prometheus & Grafana script](https://github.com/llm-d/llm-d/blob/main/guides/recipes/observability/install-prometheus-grafana.sh)
- [Load llm-d Dashboards script](https://github.com/llm-d/llm-d/blob/main/guides/recipes/observability/load-llm-d-dashboards.sh)

## Metrics Catalog

The `llmd_fs_backend` connector exports the following Prometheus metrics:

| Metric Name | Type | Description | Labels |
|---|---|---|---|
| `vllm:kv_offload_total_bytes` | Counter | Total bytes transferred during KV cache offload/restore operations | `transfer_type` (`save`/`load`) |
| `vllm:kv_offload_total_time` | Counter | Total seconds spent in KV cache offload/restore operations | `transfer_type` (`save`/`load`) |
| `vllm:kv_offload_size` | Histogram | Size distribution of KV cache offload transfers | `transfer_type` (`save`/`load`) |

*Note: Dashboard queries target unsuffixed metric names emitted by single-connector / primary registration.*

## Scrape Configuration

KV cache metrics are exported via vLLM's `/metrics` endpoint. Use the model-server PodMonitors provided in `llm-d/llm-d`. If deploying with `docs/deployment/vllm-storage.yaml`, target service label `app: vllm-storage` on port `default`.

## Dashboards

- `llm-d-vllm-kv-offload` (KV offload throughput & transfer metrics)
- `llm-d-performance-kv-cache` (KV cache pool usage & hit rates)
