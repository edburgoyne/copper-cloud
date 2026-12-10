CREATE TABLE public.game_projects (
  id uuid PRIMARY KEY,
  user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  title text NOT NULL CHECK (char_length(btrim(title)) BETWEEN 3 AND 100),
  source_code text NOT NULL CHECK (octet_length(source_code) <= 5242880),
  cover_image_path text,
  migration_fingerprint text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT game_projects_cover_owner CHECK (cover_image_path IS NULL OR split_part(cover_image_path, '/', 1) = user_id::text)
);

CREATE INDEX game_projects_user_updated_idx ON public.game_projects (user_id, updated_at DESC);
ALTER TABLE public.game_projects ENABLE ROW LEVEL SECURITY;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.game_projects TO authenticated;
REVOKE ALL ON public.game_projects FROM anon;
CREATE POLICY "Owners read projects" ON public.game_projects FOR SELECT TO authenticated USING (user_id = (SELECT auth.uid()));
CREATE POLICY "Owners create projects" ON public.game_projects FOR INSERT TO authenticated WITH CHECK (user_id = (SELECT auth.uid()));
CREATE POLICY "Owners update projects" ON public.game_projects FOR UPDATE TO authenticated USING (user_id = (SELECT auth.uid())) WITH CHECK (user_id = (SELECT auth.uid()));
CREATE POLICY "Owners delete projects" ON public.game_projects FOR DELETE TO authenticated USING (user_id = (SELECT auth.uid()));

CREATE FUNCTION public.set_project_updated_at() RETURNS trigger LANGUAGE plpgsql SET search_path TO '' AS $$
BEGIN
  NEW.updated_at := GREATEST(clock_timestamp(), OLD.updated_at + interval '1 microsecond');
  RETURN NEW;
END;
$$;
CREATE TRIGGER set_project_updated_at BEFORE UPDATE ON public.game_projects FOR EACH ROW EXECUTE FUNCTION public.set_project_updated_at();

INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES ('project-covers', 'project-covers', false, 3145728, ARRAY['image/png', 'image/jpeg', 'image/webp'])
ON CONFLICT (id) DO NOTHING;
CREATE POLICY "Owners upload project covers" ON storage.objects FOR INSERT TO authenticated
WITH CHECK (bucket_id = 'project-covers' AND split_part(name, '/', 1) = (SELECT auth.uid())::text);
CREATE POLICY "Owners read project covers" ON storage.objects FOR SELECT TO authenticated
USING (bucket_id = 'project-covers' AND split_part(name, '/', 1) = (SELECT auth.uid())::text);
CREATE POLICY "Owners delete project covers" ON storage.objects FOR DELETE TO authenticated
USING (bucket_id = 'project-covers' AND split_part(name, '/', 1) = (SELECT auth.uid())::text);
