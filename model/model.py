import networkx as nx
from database.dao import DAO
from model.magazzino import Magazzino

class Model:
    def __init__(self):
        """Definire le strutture dati utili"""
        self.G = nx.Graph()
        self._id_map: dict[int, Magazzino] = {}
        self._fattori_strada = {
            "autostrada": 1.0,
            "statale": 1.5,
            "sterrata": 2.0
        }
        # Attributi di supporto per la ricorsione
        self._best_path: list[Magazzino] = []
        self._best_weight: float = float("inf")

        self._load_magazzini()

    def _load_magazzini(self):
        magazzini = DAO.get_all_magazzini()
        self._id_map = {m.id: m for m in magazzini}

    def build_weighted_graph(self, year: int):
        """
        Costruisce il grafo pesato dei magazzini considerando solo le rotte con campo `anno` <= year passato
        come argomento.
        Il peso del grafo è dato dal prodotto "distanza * fattore_strada"
        """
        self.G.clear()
        rotte = DAO.get_rotte_fino_ad_anno(year)

        for r in rotte:
            m1 = self._id_map.get(r.id_magazzino1)
            m2 = self._id_map.get(r.id_magazzino2)
            if m1 is not None and m2 is not None:
                fattore = self._fattori_strada.get(r.tipo_strada, 1.0)
                peso = r.distanza * fattore
                # Aggiungendo l'arco, NetworkX aggiunge automaticamente i due nodi coinvolti
                self.G.add_edge(m1, m2, weight=peso)

    def get_edges_weight_min_max(self):
        """
        Restituisce min e max peso degli archi nel grafo
        :return: il peso minimo degli archi nel grafo
        :return: il peso massimo degli archi nel grafo
        """
        if self.G.number_of_edges() == 0:
            return None, None

        pesi = [data["weight"] for _, _, data in self.G.edges(data=True)]
        return min(pesi), max(pesi)

    def count_edges_by_threshold(self, soglia: float):
        """
        Conta il numero di archi con peso < soglia e > soglia
        :param soglia: soglia da considerare nel conteggio degli archi
        :return minori: archi con peso < soglia
        :return maggiori: archi con peso > soglia
        """
        minori = 0
        maggiori = 0
        for _, _, data in self.G.edges(data=True):
            peso = data["weight"]
            if peso < soglia:
                minori += 1
            elif peso > soglia:
                maggiori += 1
        return minori, maggiori

    def _get_filtered_graph(self, soglia: float) -> nx.Graph:
        """Crea un sottografo contenente solo gli archi con peso > soglia."""
        G_sub = nx.Graph()
        for u, v, data in self.G.edges(data=True):
            if data["weight"] > soglia:
                G_sub.add_edge(u, v, weight=data["weight"])
        return G_sub

    """Implementare la parte di ricerca del cammino minimo"""

    #TECNICA 1
    def get_shortest_path_networkx(self, soglia: float) -> list[tuple[Magazzino, Magazzino, float]]:
        """
        Trova il cammino minimo (somma dei pesi minima) composto da almeno 2 archi
        e solo da archi con peso > soglia, utilizzando i metodi di NetworkX.
        Restituisce una lista di tuple (nodo_u, nodo_v, peso_arco) oppure [].
        """
        G_sub = self._get_filtered_graph(soglia)
        if G_sub.number_of_nodes() < 3 or G_sub.number_of_edges() < 2:
            return []

        best_path = []
        best_weight = float("inf")

        nodes = list(G_sub.nodes())
        for i in range(len(nodes)):
            for j in range(i + 1, len(nodes)):
                u = nodes[i]
                v = nodes[j]

                # Se esiste un arco diretto (u, v), lo rimuoviamo temporaneamente
                # per forzare Dijkstra a cercare un cammino di almeno 2 archi
                has_direct_edge = G_sub.has_edge(u, v)
                saved_weight = None
                if has_direct_edge:
                    saved_weight = G_sub[u][v]["weight"]
                    G_sub.remove_edge(u, v)

                try:
                    length, path = nx.single_source_dijkstra(G_sub, source=u, target=v, weight="weight")
                    if len(path) >= 3 and length < best_weight:
                        best_weight = length
                        best_path = path
                except nx.NetworkXNoPath:
                    pass
                finally:
                    if has_direct_edge:
                        G_sub.add_edge(u, v, weight=saved_weight)

        return self._format_path_edges(best_path)

    #TECNICA 2
    def get_shortest_path_ricorsivo(self, soglia: float) -> list[tuple[Magazzino, Magazzino, float]]:
        """
        Trova il cammino minimo (somma dei pesi minima) composto da almeno 2 archi
        e solo da archi con peso > soglia, tramite ricerca ricorsiva.
        Restituisce una lista di tuple (nodo_u, nodo_v, peso_arco) oppure [].
        """
        G_sub = self._get_filtered_graph(soglia)
        if G_sub.number_of_nodes() < 3 or G_sub.number_of_edges() < 2:
            return []

        self._best_path = []
        self._best_weight = float("inf")

        for start_node in G_sub.nodes():
            self._ricorsione(G_sub, [start_node], 0.0)

        return self._format_path_edges(self._best_path)

    def _ricorsione(self, G_sub: nx.Graph, parziale: list[Magazzino], peso_corrente: float):
        # Pruning: se il peso accumulato supera già il miglior cammino trovato, interrompo
        if peso_corrente >= self._best_weight:
            return

        # Se il cammino ha almeno 2 archi (3 nodi), aggiorno la soluzione ottima
        if len(parziale) >= 3:
            self._best_weight = peso_corrente
            self._best_path = list(parziale)
            # Poiché i pesi sono tutti > 0, aggiungere ulteriori archi aumenterebbe solo il peso:
            # possiamo fermare questo ramo qui!
            return

        ultimo_nodo = parziale[-1]
        for vicino in G_sub.neighbors(ultimo_nodo):
            if vicino not in parziale:
                peso_arco = G_sub[ultimo_nodo][vicino]["weight"]
                parziale.append(vicino)
                self._ricorsione(G_sub, parziale, peso_corrente + peso_arco)
                parziale.pop()

    def _format_path_edges(self, path: list[Magazzino]) -> list[tuple[Magazzino, Magazzino, float]]:
        """Converte la sequenza di nodi in lista di archi (u, v, peso)."""
        if len(path) < 3:
            return []
        edges = []
        for i in range(len(path) - 1):
            u = path[i]
            v = path[i + 1]
            peso = self.G[u][v]["weight"]
            edges.append((u, v, peso))
        return edges


