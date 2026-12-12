# Multi-component Cloud Native Application in a Realistic Environment (Ajánlott jegy)

| Adat | Érték | 
| ----- | ----- | 
| **Hallgató neve** | Ravetzky Anna | 
| **Neptun kód** | X5NK3P | 
| **Docker Hub felhasználónév** | `annaravetzky` | 
| **Kubernetes Namespace** | `x5nk3p` | 
| **Klaszter elérése** | `kube@130.127.132.222` (SSH) | 
| **Helm Chart neve** | `X5NK3PHW` (`helm/x5nk3phw`) | 
| **GitHub Repository** | *https://github.com/RavetzkyAnna/kubernetes-homework.git* | 

## 1. Alkalmazás áttekintése (Application Overview)

A házi feladat célja egy többrétegű, felhőnatív (cloud-native) webalkalmazás tervezése, konténerizálása és telepítése Kubernetes környezetben, kiegészítve automatikus terhelésgenerálással, horizontális automatikus skálázással (HPA) és Helm alapú csomagkezeléssel.

A rendszer három fő komponensből áll, amelyek mindegyike az **`x5nk3p`** Kubernetes namespace-ben fut:

1. **Nginx Frontend (`nginx-frontend`):** Fordított proxyként (reverse proxy) és statikus webkiszolgálóként működik. Kiszolgálja a felhasználói felületet (`index.html`), és a `/api/*` valamint `/health` végpontokra érkező kéréseket a belső Kubernetes DNS néven keresztül továbbítja a Python backend felé. Konfigurációja és HTML tartalma külső `ConfigMap`-ekből származik.

2. **Python Backend (`python-backend`):** Flask alapú REST API szolgáltatás, amely JSON válaszokat ad vissza (`/api/message`, `/api/info`, `/api/compute`, `/health`). Kezdetben 2 replikával indul, a terhelés függvényében pedig a Kubernetes HPA automatikusan 2 és 5 replika között skálázza.

3. **Python Load Generator (`python-load-generator`):** Ugyanazt a Docker image-et használja, mint a backend, de `APP_MODE=load-generator` környezeti változóval indítva. Párhuzamos HTTP-kérésekkel terheli a `python-backend` ClusterIP Service-t, paraméterei (`BACKEND_URL`, `REQUEST_INTERVAL`, `COMPUTE_DURATION`, `CONCURRENT_REQUESTS`) pedig `ConfigMap`-ből vezérelhetők.

## 2. Rendszerarchitektúra (Architecture)

```
+---------------------------------------------------------------------------------+
|                      Kubernetes Klaszter (130.127.132.222)                      |
|                              Namespace: x5nk3p                                  |
|                                                                                 |
|   Böngésző / Kliens                                                             |
|          |  HTTP (:30532)                                                       |
|          v                                                                      |
|  +-------------------------------+      +------------------------------------+  |
|  | Service: nginx-frontend       |      | ConfigMaps:                        |  |
|  | Típus: NodePort (80 -> 30532) |      | - nginx-config (reverse proxy)     |  |
|  +---------------+---------------+      | - nginx-html (index.html)          |  |
|                  |                      +-----------------+------------------+  |
|                  v                                        | (volumeMount)       |
|  +-------------------------------+                        |                     |
|  | Deployment: nginx-frontend    |<-----------------------+                     |
|  | (1 replika, nginx:1.27-alpine)|                                              |
|  +---------------+---------------+                                              |
|                  |  HTTP (http://python-backend:5001)                           |
|                  v                                                              |
|  +-------------------------------+      +------------------------------------+  |
|  | Service: python-backend       |<-----| Deployment: python-load-generator  |  |
|  | Típus: ClusterIP (5001->5000) |      | (1 replika, APP_MODE=load-generator)|  |
|  +---------------+---------------+      +-----------------+------------------+  |
|                  |                                        ^                     |
|                  v                                        | (envFrom)           |
|  +-------------------------------+      +-----------------+------------------+  |
|  | Deployment: python-backend    |      | ConfigMap: load-generator-config   |  |
|  | (2-5 replika, APP_MODE=server)|      +------------------------------------+  |
|  +---------------+---------------+                                              |
|                  ^                                                              |
|                  |  CPU metrikák alapján skáláz (target: 50%)                   |
|  +---------------+---------------+                                              |
|  | HPA: python-hpa               |                                              |
|  | (min: 2, max: 5 replika)      |                                              |
|  +-------------------------------+                                              |
+---------------------------------------------------------------------------------+

```

> **\[ ![alt text](image.png)\]**
> *Kép tartalma:* A Kubernetes klaszter csomópontjainak, a `kubectl top nodes` (Metrics Server) és a `helm version` parancsok kimenete.

## 3. Docker image készítése (Docker Image Creation)

A Python alkalmazás egyetlen kódbázisban (`python-app/app.py`) valósítja meg mind a Flask API szervert (`APP_MODE=server`), mind a `ThreadPoolExecutor` alapú terhelésgenerátort (`APP_MODE=load-generator`). A `Dockerfile` a hivatalos `python:3.11-slim` alap-image-re épül.

Mivel a fejlesztés Apple Silicon (MacBook M1, `arm64`) architektúrájú munkagépen történt, a távoli Kubernetes klaszter csomópontjai pedig `linux/amd64` architektúrájúak, a `docker buildx` eszközzel `linux/amd64` célplatformra fordítottam és töltöttem fel az image-et a Docker Hub repómba (`annaravetzky/python-homework`):

```
docker buildx build --platform linux/amd64 \
  -t annaravetzky/python-homework:1.0 \
  --push ./python-app

```

> **\[![alt text](image-1.png)\]**
> *Kép tartalma:* A `docker buildx build` parancs sikeres lefutása és az `annaravetzky/python-homework:1.0` image feltöltése a Docker Hub-ra.

## 4. Kubernetes telepítés és működés ellenőrzése (Kubernetes Deployment)

A Helm csomagolás előtt elkészítettem a nyers Kubernetes YAML manifesteket (`k8s-manifests/`), és telepítettem az erőforrásokat az `x5nk3p` namespace-be:

* **`python-backend` Deployment és ClusterIP Service (`5001` -> `5000`):** 2 replikával, `/health` végpontra mutató `readinessProbe` és `livenessProbe` ellenőrzésekkel.

* **`nginx-frontend` Deployment és NodePort Service (`80` -> `30532`):** A `nginx-config` és `nginx-html` ConfigMap-ek csatolásával.

* **`python-load-generator` Deployment és `load-generator-config` ConfigMap:** Az `envFrom` direktívával beolvasott környezeti változókkal.

* **`python-hpa` (`autoscaling/v2`):** A `python-backend` skálázására 2 és 5 replika között, 50%-os CPU-kihasználtsági célértékkel.

```
kubectl apply -f ~/k8s-manifests/
kubectl get all -n x5nk3p

```

> **\[![alt text](image-2.png)\]**
> *Kép tartalma:* A `kubectl get all -n x5nk3p` parancs kimenete az összes futó Poddal, Service-szel, Deploymenttel és HPA erőforrással.

### Frontend elérése és terheléselosztás igazolása

A `http://130.127.132.222:30532` címen elérhető weboldalon keresztül teszteltem a végpontokat (`/api/message`, `/api/info`, `/api/compute`, `/health`). A `/api/info` végpont ismételt meghívásával igazoltam, hogy a `python-backend` Service elosztja a kéréseket a futó backend Podok (`hostname`) között.

> **\[![alt text](image-3.png)\]**
> *Kép tartalma:* A böngészőben megnyitott Nginx frontend felület és a Python backendtől érkező JSON válasz.

> **\[![alt text](image-4.png)\]**
> *Kép tartalma:* A `/api/info` végpont ismételt lekérdezésének eredménye, amelyen látható a különböző backend Pod `hostname`-ek váltakozása.

## 5. Terhelésgenerálás és erőforrás-menedzsment (Load Generation & Resource Management)

### Konfigurált erőforráskorlátok (Requests & Limits)

| Komponens | CPU Request | CPU Limit | Memory Request | Memory Limit | 
| ----- | ----- | ----- | ----- | ----- | 
| **Python backend** | `100m` | `500m` | `128Mi` | `256Mi` | 
| **Nginx frontend** | `50m` | `250m` | `64Mi` | `128Mi` | 
| **Load generator** | `50m` | `200m` | `64Mi` | `128Mi` | 

### Elméleti kérdések megválaszolása (5. fejezet)

1. **Mi a különbség a CPU request és a CPU limit között?**
   A **CPU request** az a garantált minimális CPU-kapacitás, amelyet a Kubernetes ütemezője (`kube-scheduler`) lefoglal a konténer számára a csomóponton – csak olyan Node-ra ütemezi a Podot, ahol ennyi szabad kapacitás rendelkezésre áll. A **CPU limit** ezzel szemben a felső korlát, amelynél több CPU-időt a konténer még akkor sem használhat fel, ha a fizikai gépen egyébként van szabad erőforrás.

2. **Mi történik, ha egy konténer több CPU-t próbál fogyasztani a limitjénél?**
   A CPU tömöríthető (compressible) erőforrás: a Linux kernel CFS (Completely Fair Scheduler) mechanizmusa **fojtja (CPU throttling)** a konténert. A folyamat nem áll le és nem indul újra, csupán lassabban fut tovább a megengedett időszeleten belül.

3. **Mi történik, ha egy konténer túllépi a memória limitjét?**
   A memória nem tömöríthető (incompressible) erőforrás: ha a konténer memóriahasználata eléri a `memory limit` értékét, a kernel OOM Killer mechanizmusa azonnal leállítja a folyamatot, a Kubernetes pedig **`OOMKilled` (Exit Code 137)** állapottal újraindítja a konténert.

4. **Miért fontosak a CPU requestek a HPA működéséhez?**
   A Horizontal Pod Autoscaler a kihasználtsági százalékot a **tényleges CPU-fogyasztás és a konfigurált CPU request hányadosaként** számolja ki ($\text{Utilization} = \frac{\text{Current CPU}}{\text{CPU Request}} \times 100\%$). Ha nincs megadva `CPU request`, a HPA nem tudja kiszámítani a relatív terhelést, és nem képes skálázni.

5. **Melyik komponens fogyasztja a legtöbb CPU-t a magas terhelésű kísérlet során?**
   A **`python-backend`** konténerek fogyasztják a legtöbb CPU-t, mivel ezek végzik a számításigényes prímszámkeresést (`/api/compute`), míg a `python-load-generator` csupán hálózati I/O várakozást végez a HTTP-kérések kiküldése közben.

## 6. Horizontal Pod Autoscaling (HPA) kísérletek

A `load-generator-config` ConfigMap paramétereinek módosításával és a `python-load-generator` Deployment újraindításával (`kubectl rollout restart`) három terhelési szintet vizsgáltam:

* **Experiment A (Low load – `INTERVAL=3`, `DURATION=1`, `CONCURRENCY=1`):** A backend Podok CPU-terhelése az 50%-os küszöb alatt maradt, így a HPA megtartotta a minimális **2 replikát**.

* **Experiment B (High load – `INTERVAL=1`, `DURATION=10`, `CONCURRENCY=10`):** A `python-backend` Podok CPU-használata 50% fölé emelkedett, mire a HPA automatikusan új replikákat indított (legfeljebb 5-ig), szétosztva ezzel az egy Podra jutó terhelést.

* **Experiment C (Scale down – visszaállítás alacsony terhelésre):** A terhelés csökkentése és az alapértelmezett 5 perces stabilizációs ablak lejárta után a HPA fokozatosan visszacsökkentette a replikaszámot **2-re**.

> **\[![alt text](image-6.png)\]**
> *Kép tartalma:* Low load kísérlet – `kubectl top pods -n x5nk3p` és `kubectl get hpa -n x5nk3p` alacsony CPU-fogyasztással és 2 replikával.

> **\[![alt text](image-7.png)\]**
> *Kép tartalma:* High load kísérlet – `kubectl top pods -n x5nk3p` a megnövekedett `python-backend` CPU-fogyasztással.

> **\[![alt text](image-8.png)\]**
> *Kép tartalma:* HPA Scale Up – `kubectl get hpa -n x5nk3p` és `kubectl describe hpa python-hpa -n x5nk3p`, amely igazolja a replikák számának növekedését.

> **\[![alt text](image-9.png)\]**
> *Kép tartalma:* HPA Scale Down – `kubectl get hpa -n x5nk3p` és `kubectl get pods -n x5nk3p` a 2 replikára történő visszaállás után.

## 7. Hibatűrés és önjavítás (Fault Tolerance & Recovery)

Teszteltem a rendszer hibatűrését egy futó `python-backend` Pod és az `nginx-frontend` Pod manuális törlésével (`kubectl delete pod`). A Kubernetes azonnal érzékelte az eltérést a kívánt és a tényleges állapot között, létrehozta a helyettesítő Podokat, és az alkalmazás megszakítás nélkül elérhető maradt.

> **\[![alt text](image-10.png)\]**
> *Kép tartalma:* A `python-backend` és `nginx-frontend` Podok törlése, automatikus újragenerálása (`Running`) és a szolgáltatás folytonos elérhetősége.

### Elméleti magyarázat (7.3. fejezet – `README` összefoglaló)

* **Deployment szerepe:** Deklaratív módon írja le az alkalmazás kívánt állapotát (image, replikaszám, frissítési stratégia), és vezérli a ReplicaSet-eket a gördülő frissítések (rolling update) és visszaállítások során.

* **ReplicaSet szerepe:** Folyamatosan figyeli a futó Podok számát a címkeszelektorok alapján, és garantálja, hogy minden pillanatban pontosan a kívánt számú egészséges Pod fusson.

* **Service szerepe:** Állandó virtuális IP-címet és belső DNS-nevet biztosít az átmeneti életciklusú Podok elé, és automatikusan elosztja a hálózati forgalmat az aktuálisan elérhető (`Ready`) Podok között.

* **Miért nem okoz tartós leállást egy Pod törlése?** Mert a Podot egy ReplicaSet felügyeli: törléskor a ReplicaSet azonnal elindít egy új példányt, a Service pedig automatikusan frissíti a végpontlistáját (`Endpoints`), így a forgalom az egészséges példányokra irányul.

* **Mi történik a HPA replikaszámmal egy Python Pod törlésekor?** A HPA továbbra is a kívánt replikaszámot tartja fenn a Deploymenten, a ReplicaSet pedig azonnal pótolja a törölt Podot. Amíg az új Pod elindul, a megmaradt Podokra ideiglenesen nagyobb CPU-terhelés juthat, de az új példány belépése után a terhelés újra kiegyenlítődik.

## 8. Konfiguráció- és alkalmazásfrissítések (Updates)

1. **Nginx konfiguráció frissítése:** A `nginx-html` ConfigMap módosítása és a `kubectl rollout restart deployment/nginx-frontend` parancs futtatása után az Nginx az új HTML-oldalt szolgálta ki Docker image újrabuildelése nélkül.

2. **Python alkalmazás frissítése (`1.0` → `2.0`):** A `python-app/app.py` módosítása után elkészítettem az `annaravetzky/python-homework:2.0` image-et, majd a `kubectl set image` paranccsal gördülő frissítést (rolling update) hajtottam végre leállás nélkül.

> **\[![alt text](image-11.png)\]**
> *Kép tartalma:* Az Nginx HTML oldal frissítése a ConfigMap módosításával és a Deployment újraindításával.

> **\[![alt text](image-12.png)\]**
> *Kép tartalma:* A Python backend frissítése `2.0` verzióra (rolling update) és az új `/api/message` válasz ellenőrzése.

## 9. Helm Chart (`X5NK3PHW`) és automatizált telepítés

A teljes alkalmazást becsomagoltam a `helm/x5nk3phw` Helm chartba (`Chart.yaml`, `values.yaml`, valamint 8 sablonfájl a `templates/` könyvtárban), és elkészítettem a `deploy.sh` telepítőszkriptet, amely a `helm upgrade --install --namespace x5nk3p --create-namespace` paranccsal egyetlen lépésben telepíti vagy frissíti az alkalmazást.

### Helm műveletek igazolása

* **Validálás és sablonrenderelés:** `helm lint ./helm/x5nk3phw` és `helm template x5nk3phw ./helm/x5nk3phw --namespace x5nk3p`

* **Telepítés:** `./deploy.sh`

* **Frissítés (`upgrade`):** A `values.yaml` fájlban a `loadGenerator.config.requestInterval` érték módosítása (`2` → `10`), majd a `./deploy.sh` újbóli futtatása (a Deploymentben elhelyezett `checksum/config` annotáció automatikusan újraindította a terhelésgenerátor Podot).

* **Eltávolítás (`uninstall`):** A `helm uninstall x5nk3phw -n x5nk3p` parancs eltávolította a Helm chart által menedzselt összes Kubernetes erőforrást (Deploymentek, Service-ek, ConfigMap-ek, HPA), míg maga az `x5nk3p` namespace – mivel a `--create-namespace` kapcsolóval jött létre és nem része a chart sablonjainak – megmaradt, így a `./deploy.sh` futtatásával az alkalmazás azonnal újra telepíthető volt.

> **\[![alt text](image-13.png)\]**
> *Kép tartalma:* A `helm lint` és `helm template` parancsok sikeres futtatása.

> **\[![alt text](image-14.png)\]**
> *Kép tartalma:* A `./deploy.sh` szkript futtatása, valamint a `helm list -n x5nk3p` és `helm get values x5nk3phw -n x5nk3p` kimenete.

> **\[![alt text](image-15.png)\]**
> *Kép tartalma:* Konfigurációmódosítás (`values.yaml`) utáni Helm upgrade (`./deploy.sh`) és a frissült `load-generator-config` ConfigMap.

> **\[![alt text](image-16.png)\]**
> *Kép tartalma:* A `helm uninstall x5nk3phw -n x5nk3p` eredménye (erőforrások törlődtek, a namespace megmaradt), majd a sikeres visszatelepítés.

## 10. Tesztelési eredmények (Test Results)

Az alábbi összefoglaló táblázat a feladatkiírás 10.1 pontjában szereplő 16 tesztforgatókönyvet gyűjti össze. Minden teszthez megadtam, hogy a dokumentáció melyik fejezetében, melyik képernyőképen (terminálkimeneten) igazolható az eredmény.

| Nr. | Teszt | Elvárt eredmény | Státusz | Igazolás (fejezet / kép) |
| :-: | :---- | :-------------- | :-----: | :----------------------- |
| 1 | Frontend elérése | Az Nginx visszaadja a HTML oldalt | ✅ | 4. fejezet – `image-3.png` |
| 2 | `/api/message` hívása | A Python JSON-t ad vissza | ✅ | 4. fejezet – `image-3.png` |
| 3 | `/api/info` ismételt hívása | Különböző backend hostnevek láthatók | ✅ | 4. fejezet – `image-4.png` |
| 4 | `/api/compute` hívása | CPU-intenzív számítás fut le | ✅ | 4. fejezet – `image-3.png`; terhelés alatt: 6. fejezet – `image-7.png` |
| 5 | Backend replikák ellenőrzése | Legalább két Python Pod fut | ✅ | 4. fejezet – `image-2.png`; 6. fejezet – `image-6.png` |
| 6 | Erőforrás-fogyasztás vizsgálata | CPU- és memóriametrikák elérhetők | ✅ | 2. fejezet – `image.png` (`kubectl top nodes`); 6. fejezet – `image-6.png`, `image-7.png` (`kubectl top pods`) |
| 7 | Load-generator terhelés növelése | A Python CPU-kihasználtsága nő | ✅ | 6. fejezet – `image-7.png` |
| 8 | HPA megfigyelése | A replikák száma nő, legfeljebb 5-ig | ✅ | 6. fejezet – `image-8.png` |
| 9 | Terhelés csökkentése | A replikák száma visszaáll 2-re | ✅ | 6. fejezet – `image-9.png` |
| 10 | Python Pod törlése | A Kubernetes új Podot hoz létre | ✅ | 7. fejezet – `image-10.png` |
| 11 | Nginx Pod törlése | A Kubernetes új Podot hoz létre | ✅ | 7. fejezet – `image-10.png` |
| 12 | ConfigMap módosítása | A módosított konfiguráció érvénybe lép | ✅ | 8. fejezet – `image-11.png` (Nginx HTML); 9. fejezet – `image-15.png` (load-generator ConfigMap) |
| 13 | Python image frissítése | A Kubernetes gördülő frissítést (rolling update) hajt végre | ✅ | 8. fejezet – `image-12.png` |
| 14 | Telepítés Helmmel | Minden erőforrás települ | ✅ | 9. fejezet – `image-13.png`, `image-14.png` |
| 15 | Frissítés Helmmel | A konfigurációváltozás érvénybe lép | ✅ | 9. fejezet – `image-15.png` |
| 16 | Eltávolítás Helmmel | A Helm release törlődik, a namespace megmarad | ✅ | 9. fejezet – `image-16.png` |

### Kötelező bizonyítékok (10.2 pont) – gyors útmutató

| Követelmény | Hol látható |
| :---------- | :---------- |
| Működő Nginx frontend | 4. fejezet – `image-3.png` |
| Sikeres kommunikáció a Python backenddel | 4. fejezet – `image-3.png` |
| Két vagy több különböző Python backend hostname | 4. fejezet – `image-4.png` |
| CPU-fogyasztás terhelésgenerálás közben | 6. fejezet – `image-7.png` |
| HPA skálázás 2 replikáról többre | 6. fejezet – `image-8.png` |
| HPA visszaskálázás 2 replikára | 6. fejezet – `image-9.png` |
| Sikeres Helm telepítés és frissítés | 9. fejezet – `image-14.png`, `image-15.png` |
