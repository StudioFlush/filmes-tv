"""Atualiza a aba "Lançamentos" do filmes.json: filmes recentes (lançados neste ano ou no anterior)
que chegaram aos streamings nos últimos 30 dias, segundo o JustWatch (Brasil, pt-BR).
Roda sozinho toda semana pelo GitHub Actions (.github/workflows/lancamentos.yml). Só usa a biblioteca padrão."""
import datetime, json, re, sys, time, urllib.parse, urllib.request

ARQ = sys.argv[1] if len(sys.argv) > 1 else "filmes.json"
DIAS, NA_TELA = 30, 12
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"
SERV = {"netflix": "netflix", "netflixbasicwithads": "netflix", "amazonprimevideo": "prime", "amazonprimevideowithads": "prime",
        "disneyplus": "disney", "max": "hbomax", "appletvplus": "apple", "globoplay": "globoplay",
        "paramountplus": "paramount", "paramountpluspremium": "paramount"}
Q = """query N($date: Date!, $after: String) {
  newTitles(country: BR, date: $date, first: 100, after: $after, filter: {objectTypes: [MOVIE], packages: ["nfx","prv","dnp","atp","mxx","gop","pmp"]}) {
    pageInfo { endCursor hasNextPage }
    edges { node { ... on Movie { objectId
      content(country: BR, language: "pt-BR") { title originalReleaseYear runtime posterUrl backdrops { backdropUrl } shortDescription scoring { imdbScore imdbVotes } }
      offers(country: BR, platform: WEB) { monetizationType standardWebURL package { technicalName } } } } } } }"""

def gql(variaveis):
    corpo = json.dumps({"query": Q, "variables": variaveis}).encode()
    req = urllib.request.Request("https://apis.justwatch.com/graphql", data=corpo, headers={"Content-Type": "application/json", "User-Agent": UA})
    for tentativa in range(3):
        try: return json.load(urllib.request.urlopen(req, timeout=60))
        except Exception as e: print("tentando de novo:", e); time.sleep(5)
    return {}

def link_ok(st, u):
    if st == "prime": return "https://www.primevideo.com/detail?gti=" + re.search(r"gti=([\w.\-]+)", u).group(1)
    if st == "disney": return "https://www.disneyplus.com/pt-br/browse/entity-" + re.search(r"entity-([\w\-]+)", u).group(1)
    if st == "netflix": return "https://www.netflix.com/title/" + re.search(r"title/(\d+)", u).group(1)
    return u.split("?")[0]

def corta(s):
    s = re.sub(r"\s+", " ", s or "").strip()
    if len(s) <= 300: return s
    i = s.rfind(". ", 0, 300)
    return s[:i + 1] if i > 80 else s[:297].rsplit(" ", 1)[0] + "…"

def trailer(nome, ano):
    try:
        req = urllib.request.Request("https://www.youtube.com/results?search_query=" + urllib.parse.quote(f"{nome} {ano} trailer oficial"),
                                     headers={"User-Agent": UA, "Accept-Language": "pt-BR,pt;q=0.9"})
        page = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
        for vid, t in re.findall(r'"videoRenderer":\{"videoId":"([\w\-]{11})".*?"title":\{"runs":\[\{"text":"(.*?)"\}', page)[:8]:
            if re.search(r"trailer|teaser", t, re.I) and not re.search(r"completo|full movie|reação|react|review", t, re.I):
                return "https://www.youtube.com/watch?v=" + vid
    except Exception as e: print("trailer:", nome, e)
    return ""

hoje = datetime.date.today()
vistos, filmes = set(), []
for d in range(DIAS):
    dia = hoje - datetime.timedelta(days=d); after = None
    while True:
        r = gql({"date": dia.isoformat(), "after": after}).get("data") or {}
        p = r.get("newTitles") or {}
        for e in p.get("edges", []):
            n = e.get("node") or {}; c = n.get("content") or {}
            if not n or n["objectId"] in vistos: continue
            if (c.get("originalReleaseYear") or 0) < hoje.year - 1 or (c.get("runtime") or 0) < 60: continue
            if not c.get("posterUrl") or len(c.get("shortDescription") or "") < 40: continue
            ofs = [o for o in n["offers"] if o["monetizationType"] == "FLATRATE" and o["package"]["technicalName"] in SERV]
            if not ofs: continue
            vistos.add(n["objectId"]); o = ofs[0]; st = SERV[o["package"]["technicalName"]]
            s = c.get("scoring") or {}
            if (s.get("imdbScore") or 10) < 5.8 and (s.get("imdbVotes") or 0) >= 300: continue   # muito mal avaliado
            if st == "netflix" and sum(1 for x in filmes if x["streaming"] == "netflix") >= 30: continue   # não deixar a Netflix dominar
            f = {"nome": c["title"], "ano": str(c["originalReleaseYear"]),
                 "duracao": f"{c['runtime'] // 60}h{c['runtime'] % 60:02d}", "streaming": st, "link": link_ok(st, o["standardWebURL"]),
                 "capa": "https://images.justwatch.com" + c["posterUrl"].replace("{profile}", "s332").replace("{format}", "jpg"),
                 "chegou": dia.strftime("%d/%m"), "sinopse": corta(c["shortDescription"])}
            if s.get("imdbScore"): f["imdb"] = f"{s['imdbScore']:.1f}"
            if c.get("backdrops"): f["fundo"] = "https://images.justwatch.com" + c["backdrops"][0]["backdropUrl"].replace("{profile}", "s1440").replace("{format}", "jpg")
            f["_votos"] = s.get("imdbVotes") or 0
            filmes.append(f)
        if not p.get("pageInfo", {}).get("hasNextPage"): break
        after = p["pageInfo"]["endCursor"]
print("lançamentos encontrados:", len(filmes))
# na tela: os mais vistos (votos no IMDb) entre os que chegaram; a reserva segue do mais novo para o mais antigo
filmes.sort(key=lambda f: -f["_votos"])
tela = filmes[:NA_TELA]; resto = [f for f in filmes if f not in tela]
for f in filmes:
    f.pop("_votos", None)
    t = trailer(f["nome"], f["ano"])
    if t: f["trailer"] = t
    time.sleep(0.3)
tema = {"id": "lancamentos", "nome": "Lançamentos", "icone": "🆕", "atualizado": hoje.strftime("%d/%m/%Y"), "filmes": tela}
if resto: tema["reserva"] = resto

cfg = json.load(open(ARQ, encoding="utf-8"))
temas = [t for t in cfg["temas"] if t.get("id") != "lancamentos"]
if tela: temas.insert(0, tema)
cfg["temas"] = temas
def linhas(lst): return ",\n".join("        " + json.dumps(f, ensure_ascii=False) for f in lst)
partes = []
for t in temas:
    cab = {k: v for k, v in t.items() if k not in ("filmes", "reserva")}
    s = "    {\n      " + json.dumps(cab, ensure_ascii=False)[1:-1] + ",\n      \"filmes\": [\n" + linhas(t["filmes"]) + "\n      ]"
    if t.get("reserva"): s += ",\n      \"reserva\": [\n" + linhas(t["reserva"]) + "\n      ]"
    partes.append(s + "\n    }")
open(ARQ, "w", encoding="utf-8").write('{\n  "temas": [\n' + ",\n".join(partes) + "\n  ]\n}\n")
print("aba Lançamentos:", len(tela), "na tela +", len(resto), "na reserva")
