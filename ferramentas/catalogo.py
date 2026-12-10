"""Monta o catalogo.json: TODOS os filmes de Netflix, Prime Video, HBO Max e Globoplay no Brasil (JustWatch, pt-BR),
cada um na sua categoria. O site carrega o filmes.json (vitrine) primeiro e junta este catálogo por trás.
Roda pelo GitHub Actions (.github/workflows/catalogo.yml). Só usa a biblioteca padrão.
Uso: python ferramentas/catalogo.py [filmes.json] [catalogo.json]"""
import datetime, json, re, sys, time, urllib.request

VITRINE = sys.argv[1] if len(sys.argv) > 1 else "filmes.json"
SAIDA = sys.argv[2] if len(sys.argv) > 2 else "catalogo.json"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"
PACOTES = ["nfx", "prv", "dnp", "mxx", "gop", "pmp", "atp", "lke", "ptv", "mbi"]
SERV = {"netflix": "netflix", "netflixbasicwithads": "netflix", "amazonprimevideo": "prime", "amazonprimevideowithads": "prime",
        "disneyplus": "disney", "max": "hbomax", "globoplay": "globoplay", "paramountplus": "paramount",
        "paramountpluspremium": "paramount", "appletvplus": "apple", "looke": "looke", "plutotv": "plutotv", "mubi": "mubi"}
PREFERE = ["netflix", "prime", "disney", "hbomax", "globoplay", "paramount", "apple", "looke", "mubi", "plutotv"]
NICHO = {"looke", "mubi", "plutotv"}   # acervo grande de filme obscuro: só entra o que tem público (votos no IMDb)
GENEROS = ["act", "ani", "cmy", "crm", "doc", "drm", "fnt", "hst", "hrr", "fml", "msc", "trl", "rma", "scf", "spt", "war", "wsn", "eur"]
Q = """query P($pk: [String!], $g: [String!], $after: String) {
  popularTitles(country: BR, first: 100, after: $after, sortBy: POPULAR,
                filter: {objectTypes: [MOVIE], packages: $pk, monetizationTypes: [FLATRATE, ADS], genres: $g}) {
    totalCount pageInfo { endCursor hasNextPage }
    edges { node { ... on Movie { objectId
      content(country: BR, language: "pt-BR") { title originalTitle originalReleaseYear runtime posterUrl backdrops { backdropUrl } shortDescription
        genres { shortName } productionCountries ageCertification scoring { imdbScore imdbVotes } }
      offers(country: BR, platform: WEB) { monetizationType standardWebURL package { technicalName } } } } } } }"""

# novas categorias (as antigas já existem no filmes.json)
NOVAS = [("anime", "Anime", "🍥", "generos"), ("fantasia", "Fantasia", "🧙", "generos"), ("guerra", "Guerra", "🎖️", "generos"),
         ("faroeste", "Faroeste", "🤠", "generos"), ("musicais", "Musicais", "🎵", "especiais"), ("esporte", "Esporte", "⚽", "especiais"),
         ("classicos", "Clássicos", "🎞️", "especiais")]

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

def link_ok(st, u):
    try:
        if st == "prime": return "https://www.primevideo.com/detail?gti=" + re.search(r"gti=([\w.\-]+)", u).group(1)
        if st == "netflix": return "https://www.netflix.com/title/" + re.search(r"title/(\d+)", u).group(1)
    except AttributeError: return ""
    return u.split("?")[0]

def corta(s, n=240):
    s = re.sub(r"\s+", " ", s or "").strip()
    if len(s) <= n: return s
    i = s.rfind(". ", 0, n)
    return s[:i + 1] if i > 80 else s[:n - 3].rsplit(" ", 1)[0] + "…"

def poster_id(u):
    m = re.search(r"/poster/(\d+)/", u or ""); return "p" + m.group(1) if m else u

def dur(m): return f"{m // 60}h{m % 60:02d}" if m >= 60 else f"{m} min"

def brasileiro(paises):   # coprodução com EUA/Reino Unido (ex.: Ad Astra) não conta como nacional
    return "BR" in paises and not {"US", "GB"} & set(paises) and len(paises) <= 3

# ---- terror de verdade (pedido do usuário, 10/12/2026: "tem alguns que não são de terror") ----
PAL = re.compile(r"terror|horror|assombr|fantasma|esp[ií]rit|dem[oô]n|diab|possess|possu[ií]|exorc|maldi[cç]|amaldi[cç]|sobrenatura|paranorma|zumbi|mortos?[- ]vivos?|vampir|lobisom|bruxa|feiti[cç]|monstr|criatura|entidade|assassin|serial killer|psicopata|massacre|carnific|sangr|macabr|sinistr|pesadelo|canibal|seita|culto|ritual|ocult|aterroriz|apavor|infest|parasita|mutante|cad[aá]ver|cemit[eé]rio|hosp[ií]cio|manic[oô]mio|boneca|palha[cç]o|matan[cç]a|estripador|lenda urbana|medo|morte|mortos|sombri|amea[cç]a", re.I)
SOBRENATURAL = re.compile(r"assombr|poltergeist|fantasma|esp[ií]rit|dem[oô]n|diab|possess|possu[ií]|exorc|maldi[cç]|sobrenatura|paranorma|zumbi|vampir|lobisom|bruxa|monstr|criatura|entidade|ritual|ocult", re.I)
REAL = re.compile(r"hist[óo]ria real|fatos reais|caso real|ver[ií]dic|reais|verdadeir|document", re.I)
FORA_NOME = re.compile(r"^(monstros: |dahmer|devil in disguise|kamen rider|every witch way|pretty little liars|lista negra|the a list|a fam[ií]lia hunter|coven academy|virei vampira|a fam[ií]lia hathaway|o conto de nove caudas|todo mundo em p[aâ]nico|tipos de gentileza|the rocky horror|vidro$)", re.I)
FORCA_NOME = re.compile(r"^(z nation|buffy|o po[cç]o$|o massacre da serra)", re.I)                            # terror que o JustWatch marca como comédia/documentário
def e_terror(gs, sinopse="", nome=""):
    """Terror de verdade. O JustWatch marca 'hrr' em muita coisa que não é terror (true crime, reality, comédia ou
    aventura infantil com monstrinho): nesses casos a sinopse precisa ter pistas de terror; o resto segue o gênero."""
    g, txt = set(gs), (sinopse or "") + " " + (nome or "")
    if "hrr" not in g or "rly" in g or FORA_NOME.search(nome or ""): return False
    if FORCA_NOME.search(nome or ""): return True
    if "fml" in g and ("cmy" in g or "rma" in g or "ani" in g): return False      # infantil
    if {"rma", "cmy"} <= g: return False                                      # comédia romântica com fantasma
    sob = bool(SOBRENATURAL.search(txt))
    if "doc" in g: return sob                                                  # documentário só de assombração
    if "crm" in g and REAL.search(txt) and not sob: return False               # true crime (Dahmer, Gacy…) é suspense
    if g & {"cmy", "rma"}: return bool(PAL.search(txt))                         # terrir/romance só com pista de terror
    return True

def categoria(nome, ano, gs, paises, minutos, sinopse=""):
    g = set(gs)
    if re.search(r"\b(natal|natalin|noel|christmas|xmas)\b", nome, re.I): return "natal"
    if "doc" in g and not g & {"act", "fnt", "scf", "hrr", "rma", "cmy", "ani", "wsn", "war", "trl", "crm", "fml"}: return "documentario"
    if "ani" in g: return "anime" if "JP" in paises else "animacao"
    if e_terror(gs, sinopse, nome): return "terror"                  # antes de nacionais/clássicos: terror nacional e clássico do terror ficam no Terror
    if brasileiro(paises): return "nacionais"
    if ano and ano < 1980: return "classicos"
    if "wsn" in g: return "faroeste"
    if "war" in g: return "guerra"
    if "msc" in g: return "musicais"
    if "spt" in g: return "esporte"
    if "scf" in g: return "ficcao"
    if "fnt" in g: return "fantasia"
    if "hst" in g: return "historias"
    if "act" in g: return "acao"
    if "crm" in g or "trl" in g: return "suspense"
    if "fml" in g: return "familia"
    if "rma" in g: return "romance"
    if "cmy" in g: return "comedia"
    if "drm" in g: return "drama"
    return None

def baixar():
    vistos = {}
    for pk in PACOTES:
        # o JustWatch corta a paginação em ~2.000: busca por gênero para chegar em todos
        for gen in [None] + GENEROS:
            after, n = None, 0
            while True:
                r = (gql({"pk": [pk], "g": [gen] if gen else None, "after": after}).get("data") or {}).get("popularTitles") or {}
                for e in r.get("edges", []):
                    nd = e.get("node") or {}
                    if nd.get("objectId") and nd["objectId"] not in vistos: vistos[nd["objectId"]] = nd
                    n += 1
                pi = r.get("pageInfo") or {}
                if not pi.get("hasNextPage") or not r.get("edges"): break
                after = pi["endCursor"]; time.sleep(0.3)
            print(pk, gen or "todos", n, "-> total", len(vistos), flush=True)
    return list(vistos.values())

def montar(nodes, ja):
    por_cat, ordem = {}, []
    for nd in nodes:
        c = nd.get("content") or {}
        nome, ano, minutos = (c.get("title") or "").strip(), c.get("originalReleaseYear") or 0, c.get("runtime") or 0
        sc = c.get("scoring") or {}; votos = sc.get("imdbVotes") or 0; nota = sc.get("imdbScore")
        paises = c.get("productionCountries") or []
        if brasileiro(paises) and c.get("originalTitle"): nome = c["originalTitle"].strip()   # o JustWatch às vezes dá o título em inglês
        if not nome or not c.get("posterUrl") or minutos < 60: continue
        if (c.get("ageCertification") or "") == "18" and votos < 5000: continue      # tira filme adulto obscuro
        if votos < 300 and "BR" not in paises and ano < datetime.date.today().year - 1: continue   # sem público nenhum
        ofertas = {}
        for o in nd.get("offers") or []:
            st = SERV.get((o.get("package") or {}).get("technicalName"))
            if st and o.get("monetizationType") in ("FLATRATE", "ADS") and st not in ofertas:
                l = link_ok(st, o.get("standardWebURL") or "")
                if l: ofertas[st] = l
        st = next((s for s in PREFERE if s in ofertas), None)
        if not st: continue
        gs0 = {g["shortName"] for g in c.get("genres") or []}
        if st in NICHO:                                                   # Looke/MUBI/Pluto TV: só o que tem público e é bem avaliado
            if brasileiro(paises): ok = votos >= 80 and (nota or 0) >= 6      # filme nacional tem poucos votos no IMDb
            elif "doc" in gs0: ok = votos >= 250 and (nota or 0) >= 6.5
            else: ok = votos >= 1500
            if not ok: continue
        cat = categoria(nome, ano, [g["shortName"] for g in c.get("genres") or []], paises, minutos, c.get("shortDescription") or "")
        if not cat: continue
        f = {"nome": nome, "ano": str(ano or ""), "duracao": dur(minutos), "streaming": st, "link": ofertas[st],
             "capa": "https://images.justwatch.com" + c["posterUrl"].replace("{profile}", "s332").replace("{format}", "jpg"),
             "sinopse": corta(c.get("shortDescription"))}
        if nota: f["imdb"] = f"{nota:.1f}"
        if votos: f["votos"] = int(votos)                                 # popularidade real (vitrines: joias escondidas, queridinhos)
        bd = (c.get("backdrops") or [{}])[0].get("backdropUrl")
        if bd: f["fundo"] = "https://images.justwatch.com" + bd.replace("{profile}", "s1440").replace("{format}", "jpg")
        k, kp = (nome.lower(), f["ano"]), poster_id(f["capa"])
        if k in ja or kp in ja: continue
        ja.add(k); ja.add(kp)
        por_cat.setdefault(cat, []).append((votos, f))
    return {c: [f for v, f in sorted(l, key=lambda x: -x[0])] for c, l in por_cat.items()}   # os mais conhecidos (votos no IMDb) primeiro

if __name__ == "__main__":
    vit = json.load(open(VITRINE, encoding="utf-8"))
    ja = set()
    for t in vit["temas"]:
        for k in ("filmes", "reserva"):
            for f in t.get(k, []): ja.add((f["nome"].lower(), str(f.get("ano", "")))); ja.add(poster_id(f.get("capa")))
    import os
    cru = os.environ.get("CATALOGO_CRU")            # para testes: guarda/relê o que veio do JustWatch
    if cru and os.path.exists(cru): nodes = json.load(open(cru, encoding="utf-8"))
    else:
        nodes = baixar()
        if cru: json.dump(nodes, open(cru, "w", encoding="utf-8"))
    cats = montar(nodes, ja)
    temas = []
    ids = {t["id"] for t in vit["temas"]}
    for t in vit["temas"]:
        if t["id"] in cats: temas.append({"id": t["id"], "filmes": cats[t["id"]]})
    for i, nome, ic, gr in NOVAS:
        if i in cats and i not in ids and len(cats[i]) >= 12: temas.append({"id": i, "nome": nome, "icone": ic, "grupo": gr, "filmes": cats[i]})
    saida = {"atualizado": datetime.date.today().isoformat(), "total": sum(len(t["filmes"]) for t in temas), "temas": temas}
    json.dump(saida, open(SAIDA, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("filmes novos:", saida["total"], {t["id"]: len(t["filmes"]) for t in temas})
