-- Pareamento da TV: a TV pede um código, o celular (logado) aprova pela função "parear", a TV entra.
create table if not exists public.pareamentos (
  codigo text primary key,
  segredo uuid not null default gen_random_uuid(),
  token_hash text,
  criado timestamptz not null default now()
);
alter table public.pareamentos enable row level security;   -- sem regras: ninguém acessa direto, só pelas funções abaixo
revoke all on public.pareamentos from anon, authenticated;

create or replace function public.parear_criar() returns json
language plpgsql security definer set search_path = public as $$
declare c text; s uuid; letras text := 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
begin
  delete from pareamentos where criado < now() - interval '15 minutes';
  loop
    c := '';
    for i in 1..6 loop c := c || substr(letras, 1 + floor(random() * length(letras))::int, 1); end loop;
    exit when not exists (select 1 from pareamentos where codigo = c);
  end loop;
  insert into pareamentos (codigo) values (c) returning segredo into s;
  return json_build_object('codigo', c, 'segredo', s);
end $$;

create or replace function public.parear_pegar(c text, s uuid) returns text
language plpgsql security definer set search_path = public as $$
declare t text;
begin
  select token_hash into t from pareamentos
   where codigo = c and segredo = s and token_hash is not null and criado > now() - interval '15 minutes';
  if t is not null then delete from pareamentos where codigo = c; end if;
  return t;
end $$;

grant execute on function public.parear_criar() to anon, authenticated;
grant execute on function public.parear_pegar(text, uuid) to anon, authenticated;
