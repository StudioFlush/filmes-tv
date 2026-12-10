"""Monta o series.json: as séries de Netflix, Prime Video, Disney+, HBO Max, Globoplay, Paramount+ e Apple TV+ no Brasil
(JustWatch, pt-BR), cada uma na sua categoria, no mesmo formato dos filmes (+ "tipo": "serie", "temporadas" e "mais" = outros streamings).
O site carrega este arquivo quando a pessoa escolhe Séries (ou no sorteio). Roda pelo GitHub Actions (.github/workflows/catalogo.yml).
Só usa a biblioteca padrão.  Uso: python ferramentas/series.py [series.json]"""
import datetime, json, os, re, sys, time, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from catalogo import UA, corta, link_ok, poster_id, brasileiro, e_terror   # mesmas regras dos filmes

SAIDA = sys.argv[1] if len(sys.argv) > 1 else "series.json"
PACOTES = ["nfx", "prv", "dnp", "mxx", "gop", "pmp", "atp", "lke", "ptv", "mbi"]
SERV = {"netflix": "netflix", "netflixbasicwithads": "netflix", "amazonprimevideo": "prime", "amazonprimevideowithads": "prime",
        "disneyplus": "disney", "max": "hbomax", "globoplay": "globoplay", "paramountplus": "paramount",
        "paramountpluspremium": "paramount", "appletvplus": "apple",
        "looke": "looke", "plutotv": "plutotv", "mubi": "mubi"}
PREFERE = ["netflix", "prime", "disney", "hbomax", "globoplay", "paramount", "apple", "looke", "mubi", "plutotv"]
GENEROS = ["act", "ani", "cmy", "crm", "doc", "drm", "fnt", "hst", "hrr", "fml", "msc", "trl", "rma", "scf", "spt", "war", "wsn", "rly", "eur"]
Q = """query P($pk: [String!], $g: [String!], $after: String) {
  popularTitles(country: BR, first: 100, after: $after, sortBy: POPULAR,
                filter: {objectTypes: [SHOW], packages: $pk, monetizationTypes: [FLATRATE, ADS], genres: $g}) {
    totalCount pageInfo { endCursor hasNextPage }
    edges { node { ... on Show { objectId totalSeasonCount
      seasons { totalEpisodeCount content(country: BR, language: "pt-BR") { originalReleaseYear } }
      content(country: BR, language: "pt-BR") { title originalTitle originalReleaseYear runtime posterUrl backdrops { backdropUrl } shortDescription
        genres { shortName } productionCountries ageCertification scoring { imdbScore imdbVotes tomatoMeter } upcomingReleases { releaseDate } }
      offers(country: BR, platform: WEB) { monetizationType standardWebURL package { technicalName } } } } } } }"""

# (id, nome, ícone, grupo) — a ordem aqui é a ordem das categorias no site
CATS = [("s-lancamentos", "Séries novas", "🆕", "alta"), ("s-acao", "Ação e Aventura", "💥", "generos"),
        ("s-suspense", "Suspense e Policial", "🕵️", "generos"), ("s-drama", "Drama", "🎭", "generos"),
        ("s-comedia", "Comédia", "😂", "generos"), ("s-romance", "Romance", "💕", "generos"),
        ("s-terror", "Terror", "👻", "generos"), ("s-ficcao", "Ficção Científica", "🚀", "generos"),
        ("s-fantasia", "Fantasia", "🧙", "generos"), ("s-animacao", "Animação", "🎨", "generos"),
        ("s-anime", "Anime", "🍥", "generos"), ("s-familia", "Família e Natureza", "🌿", "generos"),
        ("s-doramas", "Doramas", "🌸", "especiais"), ("s-nacionais", "Nacionais", "🌴", "especiais"),
        ("s-historias", "Época e Histórias Reais", "📜", "especiais"), ("s-documentario", "Documentais", "🎥", "especiais"),
        ("s-reality", "Reality Shows", "🎤", "especiais")]

def gql(v):
    corpo = json.dumps({"query": Q, "variables": v}).encode()
    req = urllib.request.Request("https://apis.justwatch.com/graphql", data=corpo, headers={"Content-Type": "application/json", "User-Agent": UA})
    for tentativa in range(4):
        try:
            r = json.load(urllib.request.urlopen(req, timeout=60))
            if r.get("errors"): raise RuntimeError(str(r["errors"])[:200])
            return r
        except Exception as e: print("tentando de novo:", e); time.sleep(4 + 4 * tentativa)
    return {}

def categoria(gs, paises, sinopse="", nome=""):
    g = set(gs)
    if "rly" in g and not g & {"drm", "scf", "crm", "hrr", "fnt", "ani"}: return "s-reality"
    if "doc" in g and not g & {"act", "fnt", "scf", "hrr", "rma", "cmy", "ani", "wsn", "war", "trl", "crm", "fml"}: return "s-documentario"
    if "ani" in g: return "s-anime" if "JP" in paises else "s-animacao"
    if e_terror(gs, sinopse, nome): return "s-terror"               # antes de doramas/nacionais: terror coreano e nacional no Terror
    if "KR" in paises and not {"US", "GB"} & set(paises): return "s-doramas"
    if brasileiro(paises): return "s-nacionais"
    if "fnt" in g: return "s-fantasia"
    if "scf" in g: return "s-ficcao"
    if "act" in g or "war" in g: return "s-acao"
    if "crm" in g or "trl" in g: return "s-suspense"
    if g & {"hst", "wsn"}: return "s-historias"
    if "cmy" in g: return "s-comedia"
    if "fml" in g: return "s-familia"
    if "rma" in g: return "s-romance"
    if "drm" in g: return "s-drama"
    return None

def baixar():
    vistos, pop = {}, {}
    for pk in PACOTES:
        for gen in [None] + GENEROS:         # o JustWatch corta a paginação em ~2.000: busca por gênero para chegar em todas
            after, n = None, 0
            while True:
                r = (gql({"pk": [pk], "g": [gen] if gen else None, "after": after}).get("data") or {}).get("popularTitles") or {}
                for e in r.get("edges", []):
                    nd = e.get("node") or {}
                    oid = nd.get("objectId")
                    if not oid: continue
                    if oid not in vistos: vistos[oid] = nd
                    if gen is None: pop[oid] = min(pop.get(oid, 1e9), n)     # posição no "mais populares" do streaming
                    n += 1
                pi = r.get("pageInfo") or {}
                if not pi.get("hasNextPage") or not r.get("edges"): break
                after = pi["endCursor"]; time.sleep(0.3)
            print(pk, gen or "todas", n, "-> total", len(vistos), flush=True)
    for oid, nd in vistos.items(): nd["_pop"] = pop.get(oid, 1e9)
    return list(vistos.values())

def montar(nodes):
    por_cat, novas, ja = {}, [], set()
    hoje = datetime.date.today().year
    for nd in sorted(nodes, key=lambda x: x.get("_pop", 1e9)):
        c = nd.get("content") or {}
        nome, ano = (c.get("title") or "").strip(), c.get("originalReleaseYear") or 0
        sc = c.get("scoring") or {}; votos = sc.get("imdbVotes") or 0; nota = sc.get("imdbScore")
        paises = c.get("productionCountries") or []
        if brasileiro(paises) and c.get("originalTitle"): nome = c["originalTitle"].strip()
        if not nome or not c.get("posterUrl"): continue
        if (c.get("ageCertification") or "") == "18" and votos < 5000: continue        # tira série adulta obscura
        regional = bool({"BR", "KR", "JP"} & set(paises))
        terror = "hrr" in [g["shortName"] for g in c.get("genres") or []]   # terror: público de nicho, corte de votos menor
        if votos < (150 if regional else 300 if terror else 800) and not (ano >= hoje - 1 and nd.get("_pop", 1e9) < 300): continue   # sem público
        ofertas = {}
        for o in nd.get("offers") or []:
            st = SERV.get((o.get("package") or {}).get("technicalName"))
            if st and o.get("monetizationType") in ("FLATRATE", "ADS") and st not in ofertas:
                l = link_ok(st, o.get("standardWebURL") or "")
                if l and l.rstrip("/") not in ("https://tv.apple.com", "https://www.disneyplus.com"): ofertas[st] = l
        st = next((s for s in PREFERE if s in ofertas), None)
        if not st: continue
        gs = [g["shortName"] for g in c.get("genres") or []]
        cat = categoria(gs, paises, c.get("shortDescription") or "", nome)
        if not cat: continue
        temp = nd.get("totalSeasonCount") or 0
        f = {"nome": nome, "tipo": "serie", "ano": str(ano or ""), "streaming": st, "link": ofertas[st],
             "capa": "https://images.justwatch.com" + c["posterUrl"].replace("{profile}", "s332").replace("{format}", "jpg"),
             "sinopse": corta(c.get("shortDescription"))}
        if temp: f["temporadas"] = temp
        # dados para o "Qual série ver hoje?" — só o que a fonte informa; o que não dá para saber fica de fora
        eps = [s.get("totalEpisodeCount") or 0 for s in nd.get("seasons") or []]
        if eps and all(eps): f["episodios"] = sum(eps)
        anos = [((s.get("content") or {}).get("originalReleaseYear") or 0) for s in nd.get("seasons") or []]
        ult = max(anos) if anos and all(anos) else 0
        if ult: f["ultima"] = ult                       # ano da temporada mais recente
        if c.get("upcomingReleases") or ult >= hoje: f["situacao"] = "andamento"   # episódios novos anunciados ou temporada deste ano
        elif ult and ult <= hoje - 3: f["situacao"] = "finalizada"                # 3 anos sem temporada nova e nada anunciado
        f["generos"] = gs
        if paises: f["paises"] = paises[:3]
        if votos: f["votos"] = int(votos)
        if sc.get("tomatoMeter"): f["critica"] = sc["tomatoMeter"]
        if c.get("runtime"): f["duracao"] = f"{c['runtime']} min"
        if nota: f["imdb"] = f"{nota:.1f}"
        mais = {s: ofertas[s] for s in PREFERE if s in ofertas and s != st}
        if mais: f["mais"] = mais
        bd = (c.get("backdrops") or [{}])[0].get("backdropUrl")
        if bd: f["fundo"] = "https://images.justwatch.com" + bd.replace("{profile}", "s1440").replace("{format}", "jpg")
        kp = poster_id(f["capa"])
        if nome.lower() in ja or kp in ja: continue
        ja.add(nome.lower()); ja.add(kp)
        por_cat.setdefault(cat, []).append((votos, f))
        if ano >= hoje - 1 and len(novas) < 150 and (nota or 0) >= 6: novas.append(f)   # já vem na ordem de popularidade
    cats = {k: [f for v, f in sorted(l, key=lambda x: -x[0])] for k, l in por_cat.items()}   # as mais conhecidas (votos no IMDb) primeiro
    cats["s-lancamentos"] = novas
    return cats

if __name__ == "__main__":
    cru = os.environ.get("SERIES_CRU")            # para testes: guarda/relê o que veio do JustWatch
    if cru and os.path.exists(cru): nodes = json.load(open(cru, encoding="utf-8"))
    else:
        nodes = baixar()
        if cru: json.dump(nodes, open(cru, "w", encoding="utf-8"))
    cats = montar(nodes)
    temas = [{"id": i, "nome": n, "icone": ic, "grupo": g, "filmes": cats[i]} for i, n, ic, g in CATS if len(cats.get(i, [])) >= 12]
    unicas = {f["nome"].lower() for t in temas for f in t["filmes"]}
    saida = {"atualizado": datetime.date.today().isoformat(), "total": len(unicas), "temas": temas}
    json.dump(saida, open(SAIDA, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("séries:", saida["total"], {t["id"]: len(t["filmes"]) for t in temas})
