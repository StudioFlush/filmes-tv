-- Sessão Surpresa — parte social: seguir pessoas, feed com fotos, notas e reviews, curtidas e comentários
-- Rodar uma vez no SQL Editor (depois de setup.sql e avatar.sql). Pode rodar de novo sem estragar nada.

-- ---------- seguir ----------
-- perfil público: seguir é na hora; perfil privado: vira pedido e o dono aprova
create table if not exists public.seguidores (
  seguidor uuid not null references auth.users on delete cascade default auth.uid(),
  seguido uuid not null references auth.users on delete cascade,
  aprovado boolean not null default false,
  criado timestamptz not null default now(),
  primary key (seguidor, seguido),
  check (seguidor <> seguido)
);
create index if not exists seguidores_seguido on public.seguidores (seguido);
alter table public.seguidores alter column seguidor set default auth.uid();   -- quem segue = quem está logado (se o app não mandar)

create or replace function public.ao_seguir() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  new.seguidor := coalesce(new.seguidor, auth.uid());
  new.aprovado := coalesce((select publico from perfis where id = new.seguido), false);
  new.criado := now();
  return new;
end $$;
drop trigger if exists ao_seguir on public.seguidores;
create trigger ao_seguir before insert on public.seguidores for each row execute function public.ao_seguir();

-- quem pode ver os posts de "autor": a própria pessoa, todo mundo se o perfil é público, ou quem a segue (aprovado)
create or replace function public.pode_ver(autor uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select autor = auth.uid()
      or exists (select 1 from perfis where id = autor and publico)
      or exists (select 1 from seguidores where seguidor = auth.uid() and seguido = autor and aprovado);
$$;

-- ---------- posts ----------
create table if not exists public.posts (
  id bigint generated always as identity primary key,
  user_id uuid not null references auth.users on delete cascade default auth.uid(),
  filme text not null check (char_length(filme) <= 120),          -- chave do filme (nome em minúsculas)
  nome_filme text not null check (char_length(nome_filme) <= 120),
  capa text check (capa is null or char_length(capa) <= 300),      -- capa do filme (para post sem foto)
  foto text check (foto is null or char_length(foto) <= 200),      -- caminho no Storage: posts/<id da pessoa>/<arquivo>.jpg
  nota numeric(3,1) check (nota between 0 and 10),
  texto text check (char_length(texto) <= 1000),
  spoiler boolean not null default false,
  criado timestamptz not null default now()
);
create index if not exists posts_recentes on public.posts (criado desc);
create index if not exists posts_autor on public.posts (user_id, criado desc);

create table if not exists public.curtidas (
  post_id bigint not null references public.posts on delete cascade,
  user_id uuid not null references auth.users on delete cascade default auth.uid(),
  criado timestamptz not null default now(),
  primary key (post_id, user_id)
);

create table if not exists public.comentarios (
  id bigint generated always as identity primary key,
  post_id bigint not null references public.posts on delete cascade,
  user_id uuid not null references auth.users on delete cascade default auth.uid(),
  texto text not null check (char_length(texto) between 1 and 300),
  criado timestamptz not null default now()
);
create index if not exists comentarios_post on public.comentarios (post_id, criado);

create table if not exists public.denuncias (          -- só o dono do projeto lê (pelo painel do Supabase)
  id bigint generated always as identity primary key,
  post_id bigint references public.posts on delete set null,
  quem uuid not null references auth.users on delete cascade default auth.uid(),
  motivo text check (char_length(motivo) <= 300),
  criado timestamptz not null default now()
);

alter table public.seguidores enable row level security;
alter table public.posts enable row level security;
alter table public.curtidas enable row level security;
alter table public.comentarios enable row level security;
alter table public.denuncias enable row level security;

-- seguidores: cada um vê quem segue quem (para contar e listar); só eu sigo em meu nome;
-- o seguido aprova; qualquer um dos dois desfaz (deixar de seguir / remover seguidor)
drop policy if exists seg_ver on public.seguidores;
create policy seg_ver on public.seguidores for select to authenticated using (true);
drop policy if exists seg_seguir on public.seguidores;
create policy seg_seguir on public.seguidores for insert to authenticated with check (seguidor = auth.uid());
drop policy if exists seg_aprovar on public.seguidores;
create policy seg_aprovar on public.seguidores for update to authenticated using (seguido = auth.uid()) with check (seguido = auth.uid());
drop policy if exists seg_desfazer on public.seguidores;
create policy seg_desfazer on public.seguidores for delete to authenticated using (auth.uid() in (seguidor, seguido));

drop policy if exists posts_ver on public.posts;
create policy posts_ver on public.posts for select to authenticated using (public.pode_ver(user_id));
drop policy if exists posts_criar on public.posts;
create policy posts_criar on public.posts for insert to authenticated with check (user_id = auth.uid());
drop policy if exists posts_mudar on public.posts;
create policy posts_mudar on public.posts for update to authenticated using (user_id = auth.uid()) with check (user_id = auth.uid());
drop policy if exists posts_apagar on public.posts;
create policy posts_apagar on public.posts for delete to authenticated using (user_id = auth.uid());

drop policy if exists curt_ver on public.curtidas;
create policy curt_ver on public.curtidas for select to authenticated
  using (exists (select 1 from public.posts p where p.id = post_id and public.pode_ver(p.user_id)));
drop policy if exists curt_dar on public.curtidas;
create policy curt_dar on public.curtidas for insert to authenticated
  with check (user_id = auth.uid() and exists (select 1 from public.posts p where p.id = post_id and public.pode_ver(p.user_id)));
drop policy if exists curt_tirar on public.curtidas;
create policy curt_tirar on public.curtidas for delete to authenticated using (user_id = auth.uid());

drop policy if exists com_ver on public.comentarios;
create policy com_ver on public.comentarios for select to authenticated
  using (exists (select 1 from public.posts p where p.id = post_id and public.pode_ver(p.user_id)));
drop policy if exists com_criar on public.comentarios;
create policy com_criar on public.comentarios for insert to authenticated
  with check (user_id = auth.uid() and exists (select 1 from public.posts p where p.id = post_id and public.pode_ver(p.user_id)));
drop policy if exists com_apagar on public.comentarios;   -- quem escreveu ou o dono do post
create policy com_apagar on public.comentarios for delete to authenticated
  using (user_id = auth.uid() or exists (select 1 from public.posts p where p.id = post_id and p.user_id = auth.uid()));

drop policy if exists den_criar on public.denuncias;
create policy den_criar on public.denuncias for insert to authenticated with check (quem = auth.uid());

-- ---------- fotos dos posts (pasta PRIVADA: só abre para quem pode ver os posts da pessoa) ----------
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('posts', 'posts', false, 1572864, array['image/jpeg', 'image/webp'])
on conflict (id) do update set public = false, file_size_limit = 1572864, allowed_mime_types = array['image/jpeg', 'image/webp'];

drop policy if exists "posts_foto_ver" on storage.objects;
create policy "posts_foto_ver" on storage.objects for select to authenticated
  using (bucket_id = 'posts' and public.pode_ver(((storage.foldername(name))[1])::uuid));
drop policy if exists "posts_foto_envia" on storage.objects;
create policy "posts_foto_envia" on storage.objects for insert to authenticated
  with check (bucket_id = 'posts' and (storage.foldername(name))[1] = auth.uid()::text);
drop policy if exists "posts_foto_apaga" on storage.objects;
create policy "posts_foto_apaga" on storage.objects for delete to authenticated
  using (bucket_id = 'posts' and (storage.foldername(name))[1] = auth.uid()::text);
