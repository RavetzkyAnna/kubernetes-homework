# X5NK3PHW – Multi-component Two-Tier Web Application Helm Chart

**Hallgató:** Ravetzky Anna (`X5NK3P`)  
**Chart név:** `x5nk3phw`  
**Alkalmazás verzió:** `2.0`  
**Alapértelmezett Namespace:** `x5nk3p`

---

## 1. Áttekintés

Ez a Helm chart a többrétegű, felhőnatív webalkalmazás teljes Kubernetes infrastruktúráját csomagolja és kezeli. A sablonok (`templates/`) minden lényeges beállítást a `values.yaml` fájlból olvasnak be, így az alkalmazás paraméterei a sablonok módosítása nélkül testreszabhatók.

### Telepített Kubernetes erőforrások
* **`python-backend` (Deployment):** Flask REST API szerver (`APP_MODE=server`), kezdetben 2 replikával, `/health` readiness és liveness probe-okkal.
* **`python-backend` (Service – ClusterIP):** Belső kommunikációs végpont az `5001`-es porton (`http://python-backend:5001`).
* **`python-hpa` (HorizontalPodAutoscaler – `autoscaling/v2`):** A `python-backend` Deployment automatikus skálázása 2 és 5 replika között, 50%-os CPU-kihasználtsági célértékkel.
* **`nginx-frontend` (Deployment):** Fordított proxy és statikus webkiszolgáló (`nginx:1.27-alpine`).
* **`nginx-frontend` (Service – NodePort):** Külső elérést biztosító szolgáltatás a `30532`-es NodePorton.
* **`nginx-config` és `nginx-html` (ConfigMaps):** Az Nginx reverse proxy konfigurációját és a kiszolgált `index.html` oldalt külső erőforrásként tároló objektumok.
* **`python-load-generator` (Deployment):** Ugyanazt a Python image-et használó terhelésgenerátor (`APP_MODE=load-generator`), amely `checksum/config` annotációval automatikusan újraindul a ConfigMap módosításakor.
* **`load-generator-config` (ConfigMap):** A terhelésgenerátor futásidejű paramétereit (`BACKEND_URL`, `REQUEST_INTERVAL`, `COMPUTE_DURATION`, `CONCURRENT_REQUESTS`) tartalmazó konfiguráció.

---

## 2. Konfigurálható paraméterek (`values.yaml`)

| Paraméter | Leírás | Alapértelmezett érték |
| :--- | :--- | :--- |
| `python.image.repository` | Python backend / load-generator Docker image | `annaravetzky/python-homework` |
| `python.image.tag` | Használt Docker image címke | `"2.0"` |
| `python.replicas` | Kezdeti backend replikaszám | `2` |
| `python.service.port` | Backend ClusterIP Service port | `5001` |
| `python.resources.requests` | Backend CPU / memória kérés | `100m` / `128Mi` |
| `python.resources.limits` | Backend CPU / memória korlát | `500m` / `256Mi` |
| `python.hpa.minReplicas` | HPA minimális replikaszám | `2` |
| `python.hpa.maxReplicas` | HPA maximális replikaszám | `5` |
| `python.hpa.targetCPUUtilizationPercentage` | HPA CPU skálázási küszöb | `50` |
| `nginx.image.repository` | Nginx Docker image | `nginx` |
| `nginx.image.tag` | Nginx verzió címke | `"1.27-alpine"` |
| `nginx.replicas` | Nginx replikaszám | `1` |
| `nginx.service.nodePort` | Külső NodePort | `30532` |
| `nginx.resources.requests` | Nginx CPU / memória kérés | `50m` / `64Mi` |
| `nginx.resources.limits` | Nginx CPU / memória korlát | `250m` / `128Mi` |
| `nginx.htmlTitle` | A weboldal megjelenített címe | `Kubernetes Two-Tier App (Helm) – Ravetzky Anna (X5NK3P)` |
| `loadGenerator.replicas` | Terhelésgenerátor replikaszám | `1` |
| `loadGenerator.resources.requests` | Terhelésgenerátor CPU / memória kérés | `50m` / `64Mi` |
| `loadGenerator.resources.limits` | Terhelésgenerátor CPU / memória korlát | `200m` / `128Mi` |
| `loadGenerator.config.requestInterval` | Kéréscsomagok közötti várakozás (mp) | `2` |
| `loadGenerator.config.computeDuration` | Prímszámkeresés időtartama kérésenként (mp) | `3` |
| `loadGenerator.config.concurrentRequests` | Egyidejű kérések száma csomagonként | `2` |

---

## 3. Használat és Helm parancsok

A parancsokat a projekt gyökérkönyvtárából (`kubernetes-homework/`) érdemes futtatni.

### Validálás és sablonrenderelés
```bash
helm lint ./helm/x5nk3phw
helm template x5nk3phw ./helm/x5nk3phw --namespace x5nk3p
```

### Telepítés és frissítés automatizált szkripttel
A gyökérkönyvtárban található `deploy.sh` ellenőrzi a Helm meglétét, validálja a chartot, majd létrehozza a namespace-t és telepíti vagy frissíti a kiadást:
```bash
./deploy.sh
```

### Manuális telepítés / frissítés
```bash
helm upgrade --install x5nk3phw ./helm/x5nk3phw \
  --namespace x5nk3p \
  --create-namespace
```

### Kiadás (Release) ellenőrzése
```bash
helm list -n x5nk3p
helm status x5nk3phw -n x5nk3p
helm get values x5nk3phw -n x5nk3p
```

### Alkalmazás eltávolítása
```bash
helm uninstall x5nk3phw -n x5nk3p
```
*(Megjegyzés: Az eltávolítás törli a chart által létrehozott Deploymenteket, Service-eket, ConfigMap-eket és a HPA-t, de maga az `x5nk3p` namespace megmarad, mivel a `--create-namespace` kapcsolóval jött létre és nem része a chart sablonjainak.)*