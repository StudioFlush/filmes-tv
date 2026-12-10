-- Sessão Surpresa — banco no Supabase (rodar uma vez no SQL Editor)
-- Perfil, listas sincronizadas, notas/opiniões, amigos e indicações ("Pega essa pipoca").

create table if not exists public.perfis (
  id uuid primary key references auth.users on delete cascade,
  apelido text unique not null check (apelido ~ '^[a-z0-9_.]{3,20}$'),
  nome text check (char_length(nome) <= 40),
  publico boolean not null default false,
  criado timestamptz not null default now()
);

create table if not exists public.dados (            -- favoritos, assistidos, abas próprias etc.
  user_id uuid primary key references auth.users on delete cascade,
  conteudo jsonb not null default '{}'::jsonb,
  atualizado timestamptz not null default now()
);

create table if not exists public.avaliacoes (
  user_id uuid not null references auth.users on delete cascade,
  filme text not null,                                -- nome do filme em minúsculas (a "chave" do app)
  nome_filme text not null,
  nota numeric(3,1) check (nota between 0 and 10),
  opiniao text check (char_length(opiniao) <= 1000),
  spoiler boolean not null default false,
  atualizado timestamptz not null default now(),
  primary key (user_id, filme)
);
create index if not exists avaliacoes_recentes on public.avaliacoes (atualizado desc);

create table if not exists public.amizades (
  de uuid not null references auth.users on delete cascade,
  para uuid not null references auth.users on delete cascade,
  aceita boolean not null default false,
  criado timestamptz not null default now(),
  primary key (de, para),
  check (de <> para)
);

create table if not exists public.indicacoes (       -- "Pega essa pipoca"
  id bigint generated always as identity primary key,
  de uuid not null references auth.users on delete cascade,
  para uuid not null references auth.users on delete cascade,
  filme text not null,
  nome_filme text not null,
  mensagem text check (char_length(mensagem) <= 280),
  vista boolean not null default false,
  criado timestamptz not null default now()
);

create or replace function public.sao_amigos(a uuid, b uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from amizades where aceita and ((de = a and para = b) or (de = b and para = a)));
$$;

-- perfil criado sozinho no primeiro login (apelido provisório, dá para trocar no app)
create or replace function public.novo_perfil() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  insert into perfis (id, apelido) values (new.id, 'pipoca' || substr(replace(new.id::text, '-', ''), 1, 8))
  on conflict do nothing;
  return new;
end $$;
drop trigger if exists ao_criar_usuario on auth.users;
create trigger ao_criar_usuario after insert on auth.users for each row execute function public.novo_perfil();

alter table public.perfis enable row level security;
alter table public.dados enable row level security;
alter table public.avaliacoes enable row level security;
alter table public.amizades enable row level security;
alter table public.indicacoes enable row level security;

-- perfis: qualquer pessoa logada acha perfis pelo apelido (para adicionar amigo); só o dono muda o seu
drop policy if exists perfis_ver on public.perfis;
create policy perfis_ver on public.perfis for select to authenticated using (true);
drop policy if exists perfis_mudar on public.perfis;
create policy perfis_mudar on public.perfis for update to authenticated using (id = auth.uid()) with check (id = auth.uid());

-- dados: só o dono
drop policy if exists dados_dono on public.dados;
create policy dados_dono on public.dados for all to authenticated using (user_id = auth.uid()) with check (user_id = auth.uid());

-- avaliações: o dono vê e muda; amigos veem; perfil público = todos veem
drop policy if exists aval_ver on public.avaliacoes;
create policy aval_ver on public.avaliacoes for select using (
  user_id = auth.uid() or public.sao_amigos(user_id, auth.uid())
  or exists (select 1 from public.perfis p where p.id = user_id and p.publico));
drop policy if exists aval_dono on public.avaliacoes;
create policy aval_dono on public.avaliacoes for all to authenticated using (user_id = auth.uid()) with check (user_id = auth.uid());

-- amizades: pedir (de = eu), aceitar (para = eu), desfazer (qualquer um dos dois)
drop policy if exists amiz_ver on public.amizades;
create policy amiz_ver on public.amizades for select to authenticated using (auth.uid() in (de, para));
drop policy if exists amiz_pedir on public.amizades;
create policy amiz_pedir on public.amizades for insert to authenticated with check (de = auth.uid() and not aceita);
drop policy if exists amiz_aceitar on public.amizades;
create policy amiz_aceitar on public.amizades for update to authenticated using (para = auth.uid()) with check (para = auth.uid());
drop policy if exists amiz_desfazer on public.amizades;
create policy amiz_desfazer on public.amizades for delete to authenticated using (auth.uid() in (de, para));

-- indicações: só entre amigos
drop policy if exists ind_ver on public.indicacoes;
create policy ind_ver on public.indicacoes for select to authenticated using (auth.uid() in (de, para));
drop policy if exists ind_enviar on public.indicacoes;
create policy ind_enviar on public.indicacoes for insert to authenticated with check (de = auth.uid() and public.sao_amigos(de, para));
drop policy if exists ind_marcar on public.indicacoes;
create policy ind_marcar on public.indicacoes for update to authenticated using (para = auth.uid()) with check (para = auth.uid());
drop policy if exists ind_apagar on public.indicacoes;
create policy ind_apagar on public.indicacoes for delete to authenticated using (auth.uid() in (de, para));

-- acesso pela API (as regras acima é que decidem o que cada um vê)
grant usage on schema public to anon, authenticated;
grant select on public.avaliacoes, public.perfis to anon;
grant select, insert, update, delete on public.perfis, public.dados, public.avaliacoes, public.amizades, public.indicacoes to authenticated;
grant execute on function public.sao_amigos(uuid, uuid) to anon, authenticated;
