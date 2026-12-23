-- ADM-002: games that Super Admins publish from the Admin area.
-- The site build reads the published rows; see scripts/fetch_published_games.py.
CREATE TABLE public.published_games (
  id text PRIMARY KEY CHECK (char_length(id) <= 64 AND id ~ '^[a-z0-9]+(-[a-z0-9]+)*$' AND id !~ '^(con|prn|aux|nul|com[1-9]|lpt[1-9])$'),
  title text NOT NULL CHECK (char_length(btrim(title)) BETWEEN 1 AND 100),
  description text NOT NULL CHECK (char_length(btrim(description)) BETWEEN 1 AND 2000),
  category text NOT NULL CHECK (char_length(btrim(category)) BETWEEN 1 AND 40),
  creator text NOT NULL CHECK (char_length(creator) <= 60),
  controls text[] NOT NULL CHECK (cardinality(controls) BETWEEN 1 AND 20 AND array_position(controls, NULL) IS NULL AND array_position(controls, '') IS NULL),
  aspect_width integer NOT NULL CHECK (aspect_width BETWEEN 1 AND 8192),
  aspect_height integer NOT NULL CHECK (aspect_height BETWEEN 1 AND 8192),
  version text NOT NULL CHECK (char_length(btrim(version)) BETWEEN 1 AND 20),
  thumbnail_alt text NOT NULL CHECK (char_length(btrim(thumbnail_alt)) BETWEEN 1 AND 300),
  featured boolean NOT NULL DEFAULT false,
  explore boolean NOT NULL DEFAULT true,
  -- Empty means: keep the source or cover from the site's own files.
  source_code text CHECK (btrim(source_code) <> '' AND octet_length(source_code) <= 5242880),
  cover_path text,
  published boolean NOT NULL DEFAULT true,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT published_games_cover_folder CHECK (split_part(cover_path, '/', 1) = id)
);

CREATE TABLE public.published_game_events (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  game_id text NOT NULL,
  event_type text NOT NULL CHECK (event_type IN ('published', 'updated', 'unpublished')),
  version text NOT NULL,
  source_changed boolean NOT NULL DEFAULT false,
  cover_changed boolean NOT NULL DEFAULT false,
  submission_id uuid REFERENCES public.game_submissions(id) ON DELETE SET NULL,
  actor_id uuid REFERENCES public.profiles(id) ON DELETE SET NULL,
  actor_username text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE public.published_games ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.published_game_events ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.published_games, public.published_game_events FROM PUBLIC, anon, authenticated;
-- Published games are public, exactly like the games in the site's repository.
GRANT SELECT ON public.published_games TO anon, authenticated;
GRANT SELECT ON public.published_game_events TO authenticated;
CREATE POLICY "Anyone reads published games" ON public.published_games
  FOR SELECT TO anon, authenticated USING (published);
CREATE POLICY "Super Admins read all games" ON public.published_games
  FOR SELECT TO authenticated USING ((SELECT public.is_super_admin()));
CREATE POLICY "Super Admins read publishing history" ON public.published_game_events
  FOR SELECT TO authenticated USING ((SELECT public.is_super_admin()));

INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES ('published-covers', 'published-covers', true, 3145728, ARRAY['image/png', 'image/jpeg', 'image/webp'])
ON CONFLICT (id) DO NOTHING;
CREATE POLICY "Super Admins upload published covers" ON storage.objects FOR INSERT TO authenticated
WITH CHECK (bucket_id = 'published-covers' AND (SELECT public.is_super_admin())
  AND name ~ '^[a-z0-9]+(-[a-z0-9]+)*/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\.(png|jpg|webp)$');
CREATE POLICY "Super Admins read published covers" ON storage.objects FOR SELECT TO authenticated
USING (bucket_id = 'published-covers' AND (SELECT public.is_super_admin()));

-- Adds a game or updates it. A null source or cover keeps the current one.
CREATE FUNCTION public.publish_game(
  p_id text, p_title text, p_description text, p_category text, p_creator text, p_controls text[],
  p_aspect_width integer, p_aspect_height integer, p_version text, p_thumbnail_alt text,
  p_featured boolean, p_explore boolean, p_source_code text, p_cover_path text, p_submission_id uuid
)
RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path TO '' AS $function$
DECLARE
  v_actor uuid := (SELECT auth.uid());
  v_actor_name text;
  v_was_published boolean;
  v_status text;
BEGIN
  SELECT username INTO v_actor_name FROM public.profiles WHERE id = v_actor AND role = 'super_admin';
  IF v_actor IS NULL OR v_actor_name IS NULL THEN
    RAISE EXCEPTION 'Super Admin permissions required';
  END IF;
  IF p_cover_path IS NOT NULL AND NOT EXISTS (
    SELECT 1 FROM storage.objects WHERE bucket_id = 'published-covers' AND name = p_cover_path
  ) THEN
    RAISE EXCEPTION 'The cover image was not uploaded';
  END IF;
  IF p_submission_id IS NOT NULL THEN
    SELECT status INTO v_status FROM public.game_submissions WHERE id = p_submission_id FOR UPDATE;
    IF v_status IS NULL OR v_status NOT IN ('approved', 'implemented') THEN
      RAISE EXCEPTION 'Only approved submissions can be published';
    END IF;
  END IF;

  SELECT published INTO v_was_published FROM public.published_games WHERE id = p_id FOR UPDATE;
  INSERT INTO public.published_games AS game (id, title, description, category, creator, controls,
    aspect_width, aspect_height, version, thumbnail_alt, featured, explore, source_code, cover_path)
  VALUES (p_id, btrim(p_title), btrim(p_description), btrim(p_category), btrim(p_creator), p_controls,
    p_aspect_width, p_aspect_height, btrim(p_version), btrim(p_thumbnail_alt), p_featured, p_explore, p_source_code, p_cover_path)
  ON CONFLICT (id) DO UPDATE SET
    title = EXCLUDED.title, description = EXCLUDED.description, category = EXCLUDED.category,
    creator = EXCLUDED.creator, controls = EXCLUDED.controls, aspect_width = EXCLUDED.aspect_width,
    aspect_height = EXCLUDED.aspect_height, version = EXCLUDED.version, thumbnail_alt = EXCLUDED.thumbnail_alt,
    featured = EXCLUDED.featured, explore = EXCLUDED.explore,
    source_code = coalesce(EXCLUDED.source_code, game.source_code),
    cover_path = coalesce(EXCLUDED.cover_path, game.cover_path),
    published = true, updated_at = clock_timestamp();

  INSERT INTO public.published_game_events (game_id, event_type, version, source_changed, cover_changed, submission_id, actor_id, actor_username)
  VALUES (p_id, CASE WHEN v_was_published THEN 'updated' ELSE 'published' END, btrim(p_version),
    p_source_code IS NOT NULL, p_cover_path IS NOT NULL, p_submission_id, v_actor, v_actor_name);
  IF v_status = 'approved' THEN
    PERFORM public.mark_submission_implemented(p_submission_id);
  END IF;
END;
$function$;
REVOKE ALL ON FUNCTION public.publish_game(text, text, text, text, text, text[], integer, integer, text, text, boolean, boolean, text, text, uuid) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.publish_game(text, text, text, text, text, text[], integer, integer, text, text, boolean, boolean, text, text, uuid) TO authenticated;

CREATE FUNCTION public.unpublish_game(p_id text)
RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path TO '' AS $function$
DECLARE
  v_actor uuid := (SELECT auth.uid());
  v_actor_name text;
  v_version text;
BEGIN
  SELECT username INTO v_actor_name FROM public.profiles WHERE id = v_actor AND role = 'super_admin';
  IF v_actor IS NULL OR v_actor_name IS NULL THEN
    RAISE EXCEPTION 'Super Admin permissions required';
  END IF;
  UPDATE public.published_games SET published = false, updated_at = clock_timestamp()
  WHERE id = p_id AND published RETURNING version INTO v_version;
  IF NOT FOUND THEN
    RAISE EXCEPTION 'This game is not published from the Admin area';
  END IF;
  INSERT INTO public.published_game_events (game_id, event_type, version, actor_id, actor_username)
  VALUES (p_id, 'unpublished', v_version, v_actor, v_actor_name);
END;
$function$;
REVOKE ALL ON FUNCTION public.unpublish_game(text) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.unpublish_game(text) TO authenticated;
