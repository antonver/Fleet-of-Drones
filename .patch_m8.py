#!/usr/bin/env python3
"""Replace Module 8 in drone-delivery-course.md preserving UTF-8 Cyrillic."""

from pathlib import Path

PATH = Path(__file__).resolve().parent / "drone-delivery-course.md"

M8_START = "## Модуль 8. Kubernetes: деплой всей системы в Kind"
M9_START = "## Модуль 9. ClickHouse: аналитическое хранилище событий"

MODULE_8 = r"""## Модуль 8. Kubernetes: деплой всей системы в Kind

### Теория

К этому моменту у тебя уже есть отдельные куски манифестов. Модуль 8 — это про то, чтобы собрать их в целостную, воспроизводимую систему с правильными Kubernetes-примитивами.

#### `kubectl apply`: control plane vs data plane

Когда ты делаешь `kubectl apply -f ...`, ты общаешься с **control plane** (kube-apiserver → etcd). Ты **не** запускаешь контейнеры напрямую — ты записываешь *желаемое состояние* (desired state) в API.

**Data plane** — это kubelet на каждом узле + CNI + container runtime (containerd в Kind). Kubelet сравнивает фактическое состояние пода с манифестом PodSpec и создаёт/убивает контейнеры.

**Reconciliation loop** — сердце Kubernetes. Каждый контроллер (Deployment controller, ReplicaSet controller, EndpointSlice controller, Ingress controller) в бесконечном цикле:

```
observe (list/watch API) → diff (desired vs actual) → act (create/update/delete) → repeat
```

Пример: ты меняешь `replicas: 2 → 3` в Deployment. Deployment controller видит расхождение, создаёт ReplicaSet-задачу на третий под, scheduler назначает его на worker, kubelet тянет образ и стартует контейнер. Если под падает — ReplicaSet controller создаёт замену. Ты не «перезапускаешь сервис» — ты меняешь декларацию, а кластер сам сходится.

Полезные команды наблюдения за циклом:

```bash
kubectl get deploy,rs,pod -n drone-delivery -w          # watch: видишь RS и поды при rollout
kubectl describe deploy backend -n drone-delivery       # Events: scaling, rollout
kubectl get events -n drone-delivery --sort-by='.lastTimestamp' | tail -20
```

#### Примитивы, которые собираем в `deploy/k8s/base`

- **ConfigMap** — некритичная конфигурация (адреса брокеров, топики, пороги батареи). **Без паролей.**
- **Secret** — пароли БД, JWT-секрет, connection string с credentials.
- **Deployment** — stateless сервисы (backend, dispatcher, frontend): реплики, rolling update.
- **StatefulSet** — Postgres (1 реплика + PVC в учебном проекте; в проде — Patroni/CloudNativePG), Kafka (Strimzi CRD → StatefulSet под капотом), Drone Simulator (стабильная идентичность = стабильный «дрон»).
- **Service** — `ClusterIP` для внутренней коммуникации; headless Service (`clusterIP: None`) для StatefulSet, где нужны стабильные DNS-имена подов.
- **Ingress** — единая точка входа для фронта и `/api` (path-based routing на backend).
- **Liveness/Readiness Probes** — обязательны: без них Kubernetes не знает, готов ли под принимать трафик (критично для Dispatcher — gRPC-сервер должен подняться до того, как Service направит туда дронов).
- **Resource requests/limits** — на каждый под, иначе Spark-джоба или runaway-горутина съест кластер.
- **Kustomize** — сборка и оверлеи для **собственных** манифестов курса (`deploy/k8s/base` + `overlays/dev`).

#### Service discovery: DNS → ClusterIP → Endpoints → Pod

Внутри кластера сервис `backend` в namespace `drone-delivery` доступен по DNS:

```
backend.drone-delivery.svc.cluster.local:8080
```

Короткая форма в том же namespace: `backend:8080`.

Цепочка разрешения:

```
Pod вызывает backend:8080
    → CoreDNS (kube-dns) резолвит в ClusterIP Service (виртуальный IP, стабильный)
        → kube-proxy / eBPF перенаправляет на EndpointSlice (список IP:port готовых подов)
            → конкретный Pod (IP меняется при рестарте — поэтому никогда не хардкодь IP пода)
```

**Readiness probe** фильтрует поды: неготовый под **не попадает** в Endpoints → трафик на него не идёт, даже если контейнер уже запущен.

Команды отладки service discovery:

```bash
# DNS изнутри кластера
kubectl run -it --rm debug --image=busybox:1.36 --restart=Never -n drone-delivery -- \
  nslookup backend.drone-delivery.svc.cluster.local

# ClusterIP и порты Service
kubectl get svc backend -n drone-delivery -o wide

# Какие поды реально получают трафик (готовые endpoints)
kubectl get endpointslices -n drone-delivery -l kubernetes.io/service-name=backend
kubectl get endpoints backend -n drone-delivery -o yaml   # legacy view, то же самое

# Совпадают ли labels Service selector ↔ Pod labels
kubectl get pods -n drone-delivery -l app=backend --show-labels
kubectl describe svc backend -n drone-delivery | grep -A5 Selector

# Прямой запрос с другого пода
kubectl run -it --rm curl --image=curlimages/curl:8.5.0 --restart=Never -n drone-delivery -- \
  curl -s http://backend:8080/healthz
```

Типичные поломки: selector не матчит labels (`app: backend` vs `app: backend-api`), под `Running`, но не `Ready` (probe падает), Service в другом namespace (нужен FQDN).

#### Rolling update и `imagePullPolicy`

Deployment по умолчанию делает **RollingUpdate**: новые поды поднимаются, старые гасятся постепенно. Параметры `maxSurge` / `maxUnavailable` управляют «сколько лишних» и «сколько можно убить» во время выката.

Для локального registry `localhost:5001` с тегом `:dev` **обязательно** `imagePullPolicy: Always` — иначе kubelet закеширует первый слой образа и не подтянет свежий билд после `docker push` (дефолт `IfNotPresent` для тегов, отличных от `latest`, как раз про это).

```yaml
strategy:
  type: RollingUpdate
  rollingUpdate:
    maxSurge: 1
    maxUnavailable: 0   # zero-downtime: сначала новый под Ready, потом убиваем старый
```

Проверка rollout:

```bash
kubectl rollout status deployment/backend -n drone-delivery
kubectl rollout history deployment/backend -n drone-delivery
kubectl rollout undo deployment/backend -n drone-delivery   # откат на предыдущую RS
```

#### Resources: CPU throttle vs OOMKill, QoS-классы

| Ресурс | Что происходит при превышении limit |
|---|---|
| **CPU** | **Throttling** — cgroup ограничивает долю CPU, процесс замедляется, под **не** перезапускается. Симптом: высокий latency при «нормальном» CPU% в `kubectl top`. |
| **Memory** | **OOMKill** — ядро убивает контейнер (exit 137), kubelet перезапускает под. Симптом: `OOMKilled` в `kubectl describe pod`, restart count растёт. |

**Requests** — scheduler использует для размещения («на этом узле хватает 100m CPU»). **Limits** — cgroup ceiling во время работы.

**QoS-классы** (влияют на eviction при нехватке ресурсов на узле):

| QoS | Условие | Кто умирает первым при давлении на узел |
|---|---|---|
| **Guaranteed** | `requests == limits` на все контейнеры и все ресурсы | Последним |
| **Burstable** | requests заданы, но limits выше (наш типичный случай) | Средним |
| **BestEffort** | requests/limits не заданы | Первым |

Практика для курса: ставь **requests** по наблюдениям `kubectl top pod`, **limits** с запасом 2× для memory (Go-сервисы редко OOM, но Kafka/Spark — да).

```bash
kubectl top pod -n drone-delivery
kubectl describe pod <name> -n drone-delivery | grep -A3 "QoS Class"
kubectl get pod <name> -n drone-delivery -o jsonpath='{.status.containerStatuses[0].lastState.terminated.reason}'
```

#### Helm vs Kustomize — что использовать в этом курсе

| | **Helm** | **Kustomize** |
|---|---|---|
| Формат | Chart (шаблоны Go + `values.yaml`) | Плоские YAML + патчи/оверлеи |
| Сильная сторона | Установка **сторонних** продуктов с десятками опций | **Свои** манифесты, git-friendly diff, без шаблонной магии |
| Версионирование | Chart version + app version | Git + kustomize `images:`/`patches:` |
| Примеры в курсе | Strimzi Kafka (M4), Airflow (M10), kube-prometheus-stack (M13) | `deploy/k8s/base` — backend, dispatcher, dronesim, postgres, ingress |
| Команда | `helm install/upgrade` | `kubectl apply -k` |

> **Согласование с вводным курсом:** в модулях 1 и 4 мы ставим **Helm-чарты** для готовых продуктов (Strimzi, позже Airflow и Prometheus). Это не противоречит выбору **Kustomize** для *собственных* сервисов DroneDelivery — наоборот, так делают в проде: Helm для vendor charts, Kustomize/plain YAML для своего кода. Не смешивай: не заворачивай backend в Helm только ради переменных — для этого достаточно ConfigMap/Secret + Kustomize overlay.

#### Граф зависимостей деплоя (не линейный чеклист)

Вместо «делай шаг 1, потом 2» держи в голове **DAG** — что от чего зависит:

```
                    ┌─────────────────┐
                    │ Kind + registry │
                    │ ingress-nginx   │
                    └────────┬────────┘
                             │
              ┌──────────────┼──────────────┐
              ▼              ▼              ▼
        ┌──────────┐  ┌──────────┐   ┌──────────┐
        │ Strimzi  │  │ Postgres │   │  Redis   │
        │  Kafka   │  │  (SS+PVC)│   │ (Deploy) │
        └────┬─────┘  └────┬─────┘   └────┬─────┘
             │             │              │
             └──────┬──────┴──────┬───────┘
                    ▼             ▼
              ┌──────────┐  ┌────────────┐
              │ Backend  │  │ Dispatcher │
              └────┬─────┘  └─────┬──────┘
                   │              │
                   └──────┬───────┘
                          ▼
                   ┌────────────┐
                   │  dronesim  │ (StatefulSet, DISPATCHER_ADDR=dispatcher:50051)
                   └─────┬──────┘
                         ▼
                   ┌────────────┐
                   │  Ingress   │ + /etc/hosts drone.local
                   └────────────┘
        (позже, отдельные модули: ClickHouse M9, Airflow M10)
```

`kubectl apply -k deploy/k8s/base` применяет всё разом — Kubernetes сам дождётся readiness зависимостей через probes и CrashLoopBackOff/retry. Ты не обязан деплоить строго по порядку, но **образы должны быть в registry**, а **Kafka/Postgres должны стать Ready** до того, как backend перестанет падать на connect.

#### HPA и metrics-server

**HorizontalPodAutoscaler** смотрит на метрики (CPU, memory, custom) и меняет `replicas` в Deployment/StatefulSet. Без **metrics-server** в кластере `kubectl top` и HPA по CPU **не работают** — Kind не ставит его по умолчанию.

```bash
# Установка metrics-server для Kind (упрощённо, с --kubelet-insecure-tls)
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
# для Kind часто нужен patch:
kubectl patch deployment metrics-server -n kube-system --type=json \
  -p='[{"op":"add","path":"/spec/template/spec/containers/0/args/-","value":"--kubelet-insecure-tls"}]'
kubectl top nodes
kubectl top pod -n drone-delivery
```

HPA (пример для Dispatcher — **только учебная механика**):

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: dispatcher
  namespace: drone-delivery
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: dispatcher
  minReplicas: 1
  maxReplicas: 3
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 70
```

> **HPA для Dispatcher:** in-memory реестр **не шарится** между репликами. HPA в учебных целях — только чтобы пройти механику; в проде сначала Redis-реестр (модуль 5 stretch), потом масштабирование.

(Добавь `127.0.0.1 drone.local` в `/etc/hosts`, обращайся через `http://drone.local:8080` с учётом проброшенных портов из `kind-config.yaml`.)

### Пример

`deploy/k8s/base/backend-deployment.yaml`:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: backend
  namespace: drone-delivery
spec:
  replicas: 2
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  selector:
    matchLabels: { app: backend }
  template:
    metadata:
      labels: { app: backend }
    spec:
      containers:
        - name: backend
          image: localhost:5001/backend:dev
          imagePullPolicy: Always
          ports: [{ containerPort: 8080 }]
          envFrom:
            - configMapRef: { name: backend-config }
            - secretRef: { name: backend-secrets }
          readinessProbe:
            httpGet: { path: /healthz, port: 8080 }
            initialDelaySeconds: 3
            periodSeconds: 5
          livenessProbe:
            httpGet: { path: /healthz, port: 8080 }
            initialDelaySeconds: 10
            periodSeconds: 10
          resources:
            requests: { cpu: "100m", memory: "128Mi" }
            limits:   { cpu: "500m", memory: "256Mi" }
---
apiVersion: v1
kind: Service
metadata:
  name: backend
  namespace: drone-delivery
spec:
  selector: { app: backend }
  ports: [{ port: 8080, targetPort: 8080 }]
```

`deploy/k8s/base/ingress.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: drone-delivery
  namespace: drone-delivery
  annotations:
    nginx.ingress.kubernetes.io/rewrite-target: /api/$2
spec:
  ingressClassName: nginx
  rules:
    - host: drone.local
      http:
        paths:
          - path: /healthz
            pathType: Exact
            backend:
              service: { name: backend, port: { number: 8080 } }
          - path: /api(/|$)(.*)
            pathType: ImplementationSpecific
            backend:
              service: { name: backend, port: { number: 8080 } }
          - path: /()(.*)
            pathType: Prefix
            backend:
              service: { name: frontend, port: { number: 80 } }
```

> **Важно про `/healthz`:** это единственный REST-путь без префикса `/api/v1` (см. роутер в разделе «Перед началом» и Приложение A). Через Ingress он маршрутизируется отдельным правилом `path: /healthz` **до** правила `/api(...)`, потому что `nginx.ingress.kubernetes.io/rewrite-target: /api/$2` применяется только к путям, начинающимся с `/api` — без этого правила `curl http://drone.local:8080/healthz` попал бы на frontend, а не на backend. Не путай с `/api/v1/healthz` — такого пути в роутере нет.

`deploy/k8s/base/configmap.yaml` (K8s DNS для сервисов; **пароли — только в Secret**):

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: backend-config
  namespace: drone-delivery
data:
  HTTP_ADDR: ":8080"
  DATABASE_HOST: "postgres"
  DATABASE_PORT: "5432"
  DATABASE_NAME: "drone"
  DATABASE_USER: "drone"
  KAFKA_BROKERS: "drone-kafka-kafka-bootstrap.kafka:9092"
  REDIS_URL: "redis://redis:6379/0"
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: dispatcher-config
  namespace: drone-delivery
data:
  GRPC_ADDR: ":50051"
  KAFKA_BROKERS: "drone-kafka-kafka-bootstrap.kafka:9092"
  BACKEND_URL: "http://backend:8080"
  MIN_BATTERY_PCT: "25"
```

`deploy/k8s/base/secrets.yaml` (в git **не коммить** реальные значения — используй Sealed Secrets / SOPS в проде):

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: backend-secrets
  namespace: drone-delivery
type: Opaque
stringData:
  DATABASE_PASSWORD: "drone"
  DATABASE_URL: "postgres://drone:drone@postgres:5432/drone?sslmode=disable"
  JWT_SECRET: "change-me-in-prod-use-long-random-string"
---
apiVersion: v1
kind: Secret
metadata:
  name: dispatcher-secrets
  namespace: drone-delivery
type: Opaque
stringData:
  JWT_SECRET: "change-me-in-prod-use-long-random-string"
```

`deploy/k8s/base/postgres-statefulset.yaml` (минимальный StatefulSet + PVC):

```yaml
apiVersion: v1
kind: Service
metadata:
  name: postgres
  namespace: drone-delivery
spec:
  ports: [{ port: 5432, name: postgres }]
  clusterIP: None
  selector: { app: postgres }
---
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: postgres
  namespace: drone-delivery
spec:
  serviceName: postgres
  replicas: 1
  selector:
    matchLabels: { app: postgres }
  template:
    metadata:
      labels: { app: postgres }
    spec:
      containers:
        - name: postgres
          image: postgres:16-alpine
          ports: [{ containerPort: 5432 }]
          env:
            - { name: POSTGRES_USER, value: "drone" }
            - { name: POSTGRES_PASSWORD, valueFrom: { secretKeyRef: { name: backend-secrets, key: DATABASE_PASSWORD } } }
            - { name: POSTGRES_DB, value: "drone" }
            - { name: PGDATA, value: "/var/lib/postgresql/data/pgdata" }
          volumeMounts:
            - { name: data, mountPath: /var/lib/postgresql/data }
          readinessProbe:
            exec: { command: ["pg_isready", "-U", "drone"] }
            periodSeconds: 5
          resources:
            requests: { cpu: "100m", memory: "256Mi" }
            limits:   { cpu: "500m", memory: "512Mi" }
  volumeClaimTemplates:
    - metadata:
        name: data
      spec:
        accessModes: ["ReadWriteOnce"]
        resources:
          requests:
            storage: 1Gi
```

`kustomization.yaml`:

```yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
namespace: drone-delivery
resources:
  - backend-deployment.yaml
  - dispatcher-deployment.yaml
  - dronesim-statefulset.yaml
  - postgres-statefulset.yaml
  - frontend-deployment.yaml
  - ingress.yaml
  - configmap.yaml
  - secrets.yaml
```

### Чеклист «понял теорию»

Перед заданием убедись, что можешь своими словами ответить:

- [ ] Чем **control plane** отличается от **data plane** и что делает reconciliation loop при `kubectl apply`?
- [ ] Проследить цепочку **DNS → ClusterIP → Endpoints → Pod** и объяснить, почему под `Running` может не получать трафик?
- [ ] Зачем `maxUnavailable: 0` и `imagePullPolicy: Always` для локального registry?
- [ ] В чём разница **CPU throttle** и **OOMKill**? Какой QoS у пода с `requests: 100m` / `limits: 500m`?
- [ ] Когда в курсе **Helm**, когда **Kustomize** — и почему это не противоречие?
- [ ] Почему `DATABASE_URL` с паролем в Secret, а не в ConfigMap?
- [ ] Зачем StatefulSet + `volumeClaimTemplates` для Postgres, а Deployment для backend?
- [ ] Что даст установка **metrics-server** и почему HPA на Dispatcher опасен без Redis?

### Задание

1. Переведи все манифесты из предыдущих модулей в структуру `deploy/k8s/base` + `kustomization.yaml`. Разверни всё одной командой: `kubectl apply -k deploy/k8s/base`.
2. Добавь `readinessProbe`/`livenessProbe` каждому сервису (для backend/dispatcher — HTTP `/healthz`; для Postgres — `pg_isready`; для дронов — можно TCP-probe на технический health-порт, который ты добавишь рядом с gRPC).
3. Настрой `resources.requests/limits` для всех подов — подбери значения, глядя на `kubectl top pod` под нагрузкой.
4. Настрой `HorizontalPodAutoscaler` для Dispatcher (по CPU, `minReplicas: 1 maxReplicas: 3`) — тебе не нужен реальный масштаб для обучения, но важно пройти механику: metrics-server в Kind (`kind` не ставит его по умолчанию — установи отдельно).
5. Напиши `Makefile` или `deploy/deploy.sh`: build → push `localhost:5001` → `kubectl apply -k` → `rollout status`.

### Чекпоинт

```bash
curl -s http://drone.local:8080/healthz   # правило Ingress /healthz → backend :8080/healthz (без /api/v1!)
kubectl get pods -n drone-delivery
curl -s -H "Host: drone.local" http://127.0.0.1:8080/ | head
```

### Troubleshooting

| Симптом | Команды / что проверить |
|---|---|
| Под `CrashLoopBackOff` | `kubectl logs <pod> -n drone-delivery --previous`; `kubectl describe pod <pod> -n drone-delivery` → Events, `Last State` |
| Под `Running`, но не `Ready` | `kubectl describe pod <pod> -n drone-delivery` → Readiness probe failed; `kubectl logs <pod>` |
| `ImagePullBackOff` | `docker push localhost:5001/...`; проверь `containerdConfigPatches` в kind-config; `kubectl describe pod` → Failed to pull |
| Сервис недоступен из другого пода | `kubectl get endpointslices -l kubernetes.io/service-name=<svc> -n drone-delivery`; `nslookup <svc>` из debug-pod |
| `connection refused` на `backend:8080` | Endpoints пустые? Labels selector? Под слушает тот же `targetPort`? |
| 404 на `/api/v1/...` через Ingress | `kubectl describe ingress drone-delivery -n drone-delivery`; проверь `rewrite-target: /api/$2` и path regex |
| Двойной `/api/api` в URL | Неверный rewrite — должен быть `/api/$2`, не `/api/api/$2` |
| Дроны не коннектятся к Dispatcher | `kubectl logs deploy/dispatcher`; `DISPATCHER_ADDR=dispatcher:50051`; readiness dispatcher; `kubectl get endpoints dispatcher` |
| Высокий latency, CPU < limit | CPU **throttling** — `kubectl describe pod` → CPU throttled; подними `limits.cpu` или снизь нагрузку |
| Под перезапускается, `OOMKilled` | `kubectl get pod <pod> -o jsonpath='{.status.containerStatuses[0].lastState.terminated.reason}'`; подними `limits.memory` |
| HPA `unknown` / не скейлит | `kubectl get apiservice v1beta1.metrics.k8s.io`; `kubectl top pod`; metrics-server Running? |
| Rollout завис `Progressing` | `kubectl rollout status deployment/<name> -n drone-delivery`; `kubectl get rs -n drone-delivery`; старые поды не терминируются — probe? |

### Частые ошибки

- Забыли `drone.local` в `/etc/hosts`.
- Ingress до того, как ingress-nginx Ready.
- HPA масштабирует Dispatcher — заказы «теряются» между репликами (ожидаемо без Redis).

---

"""

VERIFY_MARKERS = [
    ("1 kubectl apply / reconciliation", ["control plane", "data plane", "reconciliation loop"]),
    ("2 Service discovery", ["DNS", "ClusterIP", "Endpoints"]),
    ("3 Rolling update + imagePullPolicy", ["RollingUpdate", "imagePullPolicy: Always"]),
    ("4 Debug runbook", ["CrashLoopBackOff", "OOMKilled", "HPA `unknown`"]),
    ("5 Resources QoS", ["Throttling", "OOMKill", "QoS"]),
    ("6 Helm vs Kustomize", ["Helm vs Kustomize", "Helm-чарты"]),
    ("7 secrets.yaml + no password in ConfigMap", ["secrets.yaml", "DATABASE_HOST"]),
    ("8 StatefulSet PVC postgres", ["volumeClaimTemplates", "StatefulSet"]),
    ("9 HPA metrics-server", ["metrics-server", "HorizontalPodAutoscaler"]),
    ("10 no duplicate deploy order", []),  # checked negatively
    ("11 theory checklist", ["Чеклист «понял теорию»"]),
]

FORBIDDEN = "Порядок деплоя (один раз настроить)"


def main() -> None:
    raw = PATH.read_bytes()
    start_b = raw.find(M8_START.encode("utf-8"))
    end_b = raw.find(M9_START.encode("utf-8"))
    if start_b == -1 or end_b == -1:
        raise SystemExit(f"Markers not found: start={start_b}, end={end_b}")

    new_body = MODULE_8.encode("utf-8")
    new_raw = raw[:start_b] + new_body + raw[end_b:]

    text = new_body.decode("utf-8")
    line_count = text.count("\n") + (0 if text.endswith("\n") else 1)

    # Verify all items
    errors = []
    for label, markers in VERIFY_MARKERS:
        if label.startswith("10"):
            if FORBIDDEN in text:
                errors.append(f"FAIL {label}: still contains '{FORBIDDEN}'")
            else:
                print(f"OK   {label}: '{FORBIDDEN}' removed")
            if "Граф зависимостей" not in text:
                errors.append(f"FAIL {label}: missing dependency graph")
            continue
        missing = [m for m in markers if m not in text]
        if missing:
            errors.append(f"FAIL {label}: missing {missing}")
        else:
            print(f"OK   {label}")

    # Preserve ingress.yaml
    if "nginx.ingress.kubernetes.io/rewrite-target: /api/$2" not in text:
        errors.append("FAIL: ingress.yaml example missing or altered")

    # Preserve assignment items
    for item in [
        "kubectl apply -k deploy/k8s/base",
        "HorizontalPodAutoscaler",
        "deploy/deploy.sh",
    ]:
        if item not in text:
            errors.append(f"FAIL: assignment missing '{item}'")

    # Preserve HPA dispatcher warning
    if "in-memory реестр **не шарится**" not in text:
        errors.append("FAIL: HPA dispatcher in-memory warning missing")

    if errors:
        raise SystemExit("\n".join(errors))

    PATH.write_bytes(new_raw)
    print(f"\nModule 8 replaced: {line_count} lines")
    print(f"File written: {PATH}")


if __name__ == "__main__":
    main()
