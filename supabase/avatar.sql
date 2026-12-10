-- Sessão Surpresa — foto / avatar do perfil
-- perfis.avatar: "e:<emoji>:<cor>" (avatar pronto) ou o endereço público da foto enviada
alter table public.perfis add column if not exists avatar text;
alter table public.perfis drop constraint if exists perfis_avatar_ok;
alter table public.perfis add constraint perfis_avatar_ok check (avatar is null or length(avatar) <= 300);

-- pasta pública de fotos (até 512 KB; o site já reduz a foto para 256x256 antes de enviar)
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('avatares', 'avatares', true, 524288, array['image/jpeg', 'image/png', 'image/webp'])
on conflict (id) do update set public = true, file_size_limit = 524288, allowed_mime_types = array['image/jpeg', 'image/png', 'image/webp'];

-- cada pessoa só mexe na própria pasta: avatares/<id da pessoa>/...
drop policy if exists "avatar_ve_o_seu" on storage.objects;
drop policy if exists "avatar_envia" on storage.objects;
drop policy if exists "avatar_troca" on storage.objects;
drop policy if exists "avatar_apaga" on storage.objects;
create policy "avatar_ve_o_seu" on storage.objects for select to authenticated
  using (bucket_id = 'avatares' and (storage.foldername(name))[1] = auth.uid()::text);
create policy "avatar_envia" on storage.objects for insert to authenticated
  with check (bucket_id = 'avatares' and (storage.foldername(name))[1] = auth.uid()::text);
create policy "avatar_troca" on storage.objects for update to authenticated
  using (bucket_id = 'avatares' and (storage.foldername(name))[1] = auth.uid()::text)
  with check (bucket_id = 'avatares' and (storage.foldername(name))[1] = auth.uid()::text);
create policy "avatar_apaga" on storage.objects for delete to authenticated
  using (bucket_id = 'avatares' and (storage.foldername(name))[1] = auth.uid()::text);
