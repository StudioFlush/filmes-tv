# Filmes TV (Fire TV / Android TV)

Landing page de filmes: aparece uma fileira de capas, você escolhe com o controle e aperta **OK** —
o app abre o filme no streaming (Netflix, Prime Video, Disney+, Max, Globoplay…).

## Instalar no Firestick

1. Firestick: **Configurações → Minha Fire TV → Opções do desenvolvedor → Instalar apps desconhecidos** → ligar para o **Downloader**
   (instale o Downloader pela loja da Amazon se ainda não tiver).
2. No Downloader, digite o link:
   `https://github.com/StudioFlush/filmes-tv/releases/latest/download/FilmesTV.apk`
3. Instalar → Abrir. O app aparece em **Apps e canais** como "Filmes TV".

## Trocar os filmes (sem reinstalar)

Edite o arquivo **`filmes.json`** aqui no GitHub (ícone de lápis → "Commit changes").
O app pega a lista nova toda vez que abre (ou quando você volta do streaming; pode levar ~5 min para o GitHub atualizar).

```json
{
  "titulo": "Sessão de Cinema",          // a última palavra fica colorida
  "subtitulo": "Escolha o filme de hoje",
  "corDestaque": "#2ED3C0",              // cor da borda/realce
  "fundo": "",                           // imagem de fundo opcional (ex.: "capas/fundo.jpg")
  "formato": "vertical",                 // "vertical" (pôster 2:3) ou "horizontal" (banner 16:9)
  "mostrarSelo": true,                   // selo do streaming no canto da capa
  "filmes": [
    {
      "nome": "Nome do filme",
      "descricao": "opcional",
      "streaming": "netflix",            // netflix, prime, disney, max, globoplay, youtube, paramount, apple, telecine
      "link": "https://www.netflix.com/title/81234567",
      "capa": "capas/meu-filme.jpg"      // arquivo na pasta capas/ ou um link https://
    }
  ]
}
```

- **Capas:** envie a imagem para a pasta `capas/` ("Add file → Upload files") e escreva o caminho em `"capa"`.
- **Link:** abra o filme no site do streaming no computador e copie o endereço (ex.: `netflix.com/title/…`,
  `disneyplus.com/…`, `play.max.com/…`, `primevideo.com/detail/…`). Se o app do streaming não aceitar o link direto,
  ele abre o app e avisa para procurar o filme lá dentro. Sem link = abre só o app.
- Streaming fora da lista: use `"app": "nome.do.pacote"` no filme.

## Como é compilado

O GitHub compila sozinho (`.github/workflows/build.yml`) a cada mudança no código e publica o APK em **Releases**.
Mudar só `filmes.json`/`capas/` não precisa de APK novo.
