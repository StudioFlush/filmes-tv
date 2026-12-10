# Sessão Surpresa — O seu guia de entretenimento com aquele toque de surpresa. (Fire TV / Android TV + site)

**A tela fica online:** https://studioflush.github.io/filmes-tv/ (arquivo `index.html`). O app só abre essa página,
então mudar `index.html`, `filmes.json`, `capas/` ou `tema/` atualiza a TV sem reinstalar (ao reabrir o app).
Sem internet, o app usa a cópia que veio dentro dele.

**Temas (abas no topo):** Natal, Romance, Comédia, Terror e Filmes de 2026. Cada tema fica em `"temas"` no
`filmes.json` (`id`, `nome`, `icone`, `faixa` = imagem do título, opcional `fundo`, e a lista `filmes`).
Tema novo = mais um bloco na lista; a faixa do título se faz com `arte/faixas.py`.
O sorteio nunca escolhe filmes marcados como já assistidos.

**Filmes e Séries:** no alto do Início e no menu (☰) a pessoa escolhe **🎬 Filmes** ou **📺 Séries** — a tela inteira muda
(destaques, categorias, fileiras) e a escolha fica lembrada no aparelho. O sorteio do Início pergunta antes:
**Filme, Série ou Tanto faz**. As séries ficam em `series.json`, feito pelo robô (`ferramentas/series.py`, toda semana junto
com o `catalogo.json`): Netflix, Prime Video, Disney+, HBO Max, Globoplay, Paramount+ e Apple TV+, com temporadas e
"também em" (outros streamings). Busca, Favoritos, Já assistidos e Meus streamings valem para os dois.

Menu da tela: **Sortear filme**, **Ver Seleção** (todos), **Meus Favoritos**, **Já Assistidos** e **Adicionar Filme**.
Favoritos, assistidos e filmes adicionados ficam salvos na própria TV. OK num filme abre as opções
(assistir, favoritar, marcar assistido); Voltar fecha a janela ou volta para a seleção.

Landing page de filmes: aparece uma fileira de capas, você escolhe com o controle e aperta **OK** —
o app abre o filme no streaming (Netflix, Prime Video, Disney+, Max, Globoplay…).

## Instalar no Firestick

1. Firestick: **Configurações → Minha Fire TV → Opções do desenvolvedor → Instalar apps desconhecidos** → ligar para o **Downloader**
   (instale o Downloader pela loja da Amazon se ainda não tiver).
2. No Downloader, digite o link:
   `https://github.com/StudioFlush/filmes-tv/releases/latest/download/FilmesTV.apk`
3. Instalar → Abrir. O app aparece em **Apps e canais** como "Sessão Surpresa".

## Trocar os filmes (sem reinstalar)

Edite o arquivo **`filmes.json`** aqui no GitHub (ícone de lápis → "Commit changes").
O app pega a lista nova toda vez que abre (ou quando você volta do streaming; pode levar ~5 min para o GitHub atualizar).

```json
{
  "tema": {                                   // visual da tela (hoje: Especial de Natal)
    "fundo": "tema/natal/fundo.jpg",          // arte de fundo (1536x1024) sem os filmes
    "botaoSortear": "tema/natal/botao-sortear.png"
  },
  "filmes": [
    {
      "nome": "Aquele Natal",
      "ano": "2024",                          // texto da fita vermelha abaixo da capa
      "duracao": "1h31",
      "streaming": "netflix",                 // netflix, prime, disney, hbomax, globoplay, youtube, paramount, apple, telecine
      "link": "https://www.netflix.com/title/81309564",
      "capa": "capas/aquele-natal.jpg"        // arquivo na pasta capas/ ou um link https://
    }
  ]
}
```

- **Quantidade de filmes:** livre (até ~18 cabem bem). A tela se arruma sozinha em fileiras de até 6.
- **Sortear filme:** desça até o botão e aperte OK — a luz passa pelas capas e para numa.
- Para refazer o fundo a partir de uma arte nova: `arte/preparar_arte.py` (recorta capas, logos e botão).

- **Capas:** envie a imagem para a pasta `capas/` ("Add file → Upload files") e escreva o caminho em `"capa"`.
- **Link:** abra o filme no site do streaming no computador e copie o endereço (ex.: `netflix.com/title/…`,
  `disneyplus.com/…`, `play.max.com/…`, `primevideo.com/detail/…`). Se o app do streaming não aceitar o link direto,
  ele abre o app e avisa para procurar o filme lá dentro. Sem link = abre só o app.
- Streaming fora da lista: use `"app": "nome.do.pacote"` no filme.

## Como é compilado

O GitHub compila sozinho (`.github/workflows/build.yml`) a cada mudança no código e publica o APK em **Releases**.
Mudar só `filmes.json`/`capas/` não precisa de APK novo.

## Vitrines da página inicial (`vitrines.json`)

As fileiras do Início (Em alta, Joias escondidas, Nada é o que parece, maratonas…) vêm do arquivo `vitrines.json` —
para criar, reordenar, ligar/desligar ou mudar o período de uma vitrine, edite só esse arquivo no GitHub (o site e o
app da TV leem na hora; não precisa mexer no `index.html`). O próprio arquivo explica os campos em `_ajuda`.

- **Automática** (`fonte: "filtro"`, `"tema"`, `"lancamentos"`…): o site escolhe pelos dados reais do catálogo
  (nota IMDb, votos, popularidade na categoria, ano, duração, categorias).
- **Editorial** (`fonte: "lista"`): os filmes que vocês escolherem, em ordem (`"Nome do filme|ano"`).
- **Sazonal** (`tipo: "sazonal"` + `periodos`): aparece só nas datas, todo ano (ex.: Natal 15/11–31/12).
- Regras do motor: sem filme repetido na vitrine, evita repetir entre vitrines, some se ficar com poucos filmes,
  esconde stand-up/shows nas automáticas. Fonte desconhecida (ex.: futuras `pessoal:...`) simplesmente não aparece.
