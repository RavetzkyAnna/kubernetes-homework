Hibatűrés és alkalmazás-helyreállítás (7.3. fejezet)
Hallgató: Ravetzky Anna (X5NK3P)
====================================================================

1. Mi a role-ja (szerepe) egy Deploymentnek?
A Deployment deklaratív módon írja le az alkalmazás kívánt állapotát (melyik Docker image-ből, hány replikával és milyen erőforrás-beállításokkal fusson). Feladata a ReplicaSet-ek létrehozása és kezelése, valamint az alkalmazás verzióváltásainak (gördülő frissítés / rolling update) és esetleges visszaállításainak (rollback) lebonyolítása leállás nélkül.

2. Mi a szerepe egy ReplicaSetnek?
A ReplicaSet folyamatosan figyeli a klaszterben futó Podok számát a megadott címkeszelektorok (labels) alapján, és gondoskodik arról, hogy minden pillanatban pontosan a kívánt számú egészséges Pod példány fusson. Ha egy Pod leáll vagy törlődik, a ReplicaSet azonnal elindít helyette egy újat; ha pedig túl sok fut belőle, leállítja a feleslegeseket.

3. Mi a szerepe egy Service-nek?
Mivel a Podok átmeneti életciklusúak és az újraindításukkor új belső IP-címet kapnak, a Service egy állandó virtuális IP-címet (ClusterIP) és egy stabil belső DNS-nevet (pl. http://python-backend:5001) biztosít eléjük. Emellett automatikusan elosztja a beérkező hálózati forgalmat az aktuálisan elérhető (Ready állapotú) Pod példányok között.

4. Miért nem okoz tartós leállást egy Pod törlése?
Azért, mert a Pod nem önmagában fut, hanem egy Deployment által vezérelt ReplicaSet felügyeli. Amikor egy Pod törlődik, a Kubernetes vezérlősík (control plane) azonnal észleli, hogy a futó példányok száma a kívánt érték alá csökkent, és a ReplicaSet haladéktalanul létrehoz egy helyettesítő Podot. Mindeközben a Service automatikusan kiveszi a törölt Podot a végpontlistájából (Endpoints), és csak az egészséges példányokra irányítja a kéréseket.

5. Mi történik a HPA replikaszámmal egy Python Pod törlésekor?
A Horizontal Pod Autoscaler (HPA) továbbra is fenntartja az aktuálisan kiszámított kívánt replikaszámot a python-backend Deploymenten, így a ReplicaSet azonnal pótolja a törölt Podot. Amíg az új Pod el nem indul és el nem éri a Ready állapotot, a megmaradt példányokra ideiglenesen magasabb CPU-terhelés juthat, ám az új Pod belépése után a terhelés ismét kiegyenlítődik a példányok között.