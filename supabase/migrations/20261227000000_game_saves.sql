-- Saved games: campaigns, high scores and anything else a published game keeps for a signed-in player.
-- Private: players can only see and change their own. Used by site-assets/game-saves.js.
CREATE TABLE public.game_saves (
  user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  game_id text NOT NULL CHECK (game_id ~ '^[a-z0-9][a-z0-9-]{0,63}$'),
  slot text NOT NULL CHECK (slot ~ '^[a-z0-9-]{1,40}$'),
  data jsonb NOT NULL CHECK (octet_length(data::text) <= 524288),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (user_id, game_id, slot)
);

ALTER TABLE public.game_saves ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.game_saves FROM anon, authenticated;
GRANT SELECT, DELETE ON public.game_saves TO authenticated;
GRANT INSERT (user_id, game_id, slot, data) ON public.game_saves TO authenticated;
GRANT UPDATE (data) ON public.game_saves TO authenticated;
CREATE POLICY "Players read own saves" ON public.game_saves FOR SELECT TO authenticated USING (user_id = (SELECT auth.uid()));
CREATE POLICY "Players create own saves" ON public.game_saves FOR INSERT TO authenticated WITH CHECK (user_id = (SELECT auth.uid()));
CREATE POLICY "Players update own saves" ON public.game_saves FOR UPDATE TO authenticated USING (user_id = (SELECT auth.uid())) WITH CHECK (user_id = (SELECT auth.uid()));
CREATE POLICY "Players delete own saves" ON public.game_saves FOR DELETE TO authenticated USING (user_id = (SELECT auth.uid()));

-- Every change gets a newer time, which is how a save made on another computer is noticed.
CREATE FUNCTION public.set_game_save_updated_at() RETURNS trigger LANGUAGE plpgsql SET search_path TO '' AS $$
BEGIN
  NEW.updated_at := GREATEST(clock_timestamp(), OLD.updated_at + interval '1 microsecond');
  RETURN NEW;
END;
$$;
CREATE TRIGGER set_game_save_updated_at BEFORE UPDATE ON public.game_saves FOR EACH ROW EXECUTE FUNCTION public.set_game_save_updated_at();

-- At most 300 saves for each player, so nobody can fill the database.
CREATE FUNCTION public.check_game_save_limit() RETURNS trigger LANGUAGE plpgsql SET search_path TO '' AS $$
BEGIN
  PERFORM pg_advisory_xact_lock(hashtextextended('game_saves:' || NEW.user_id::text, 0));
  IF (SELECT count(*) FROM public.game_saves WHERE user_id = NEW.user_id) >= 300 THEN
    RAISE EXCEPTION 'You have too many saved games.' USING ERRCODE = 'check_violation';
  END IF;
  RETURN NEW;
END;
$$;
CREATE TRIGGER check_game_save_limit BEFORE INSERT ON public.game_saves FOR EACH ROW EXECUTE FUNCTION public.check_game_save_limit();
