-- ADM-001: Super Admins can make a player an Admin, or an Admin a player.
-- New Super Admins can only be added directly in Supabase by the site owner.
CREATE TABLE public.role_changes (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id uuid REFERENCES public.profiles(id) ON DELETE SET NULL,
  username text NOT NULL,
  old_role text NOT NULL,
  new_role text NOT NULL,
  changed_by uuid REFERENCES public.profiles(id) ON DELETE SET NULL,
  changed_by_username text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE public.role_changes ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.role_changes FROM PUBLIC, anon, authenticated;
GRANT SELECT ON public.role_changes TO authenticated;
CREATE POLICY "Super Admins read role changes" ON public.role_changes
  FOR SELECT TO authenticated USING ((SELECT public.is_super_admin()));

CREATE FUNCTION public.search_user_accounts(p_search text)
RETURNS TABLE (user_id uuid, username text, role text, created_at timestamptz)
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path TO '' AS $function$
BEGIN
  IF NOT public.is_super_admin() THEN
    RAISE EXCEPTION 'Super Admin permissions required';
  END IF;
  RETURN QUERY
    SELECT account.id, account.username, account.role, account.created_at
    FROM public.profiles AS account
    WHERE CASE WHEN btrim(coalesce(p_search, '')) = '' THEN account.role <> 'player'
      ELSE strpos(lower(account.username), lower(btrim(p_search))) > 0 END
    ORDER BY lower(account.username)
    LIMIT 50;
END;
$function$;
REVOKE ALL ON FUNCTION public.search_user_accounts(text) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.search_user_accounts(text) TO authenticated;

-- p_expected_role stops a change that was based on an out-of-date list.
CREATE FUNCTION public.set_user_role(p_user_id uuid, p_role text, p_expected_role text)
RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path TO '' AS $function$
DECLARE
  v_actor uuid := (SELECT auth.uid());
  v_actor_name text;
  v_username text;
  v_role text;
BEGIN
  -- Lock both accounts in a fixed order so simultaneous changes cannot conflict.
  PERFORM 1 FROM public.profiles WHERE id IN (v_actor, p_user_id) ORDER BY id FOR UPDATE;
  SELECT username INTO v_actor_name FROM public.profiles WHERE id = v_actor AND role = 'super_admin';
  IF v_actor IS NULL OR v_actor_name IS NULL THEN
    RAISE EXCEPTION 'Super Admin permissions required';
  END IF;
  IF p_role IS NULL OR p_role NOT IN ('player', 'admin') THEN
    RAISE EXCEPTION 'Only the player and admin roles can be assigned here';
  END IF;
  IF p_user_id = v_actor THEN
    RAISE EXCEPTION 'You cannot change your own role';
  END IF;
  SELECT username, role INTO v_username, v_role FROM public.profiles WHERE id = p_user_id;
  IF v_username IS NULL THEN
    RAISE EXCEPTION 'Account not found';
  END IF;
  IF v_role = 'super_admin' THEN
    RAISE EXCEPTION 'Super Admin accounts cannot be changed here';
  END IF;
  IF v_role IS DISTINCT FROM p_expected_role OR v_role = p_role THEN
    RAISE EXCEPTION 'This account changed. Reload the list and try again';
  END IF;
  UPDATE public.profiles SET role = p_role WHERE id = p_user_id;
  INSERT INTO public.role_changes (user_id, username, old_role, new_role, changed_by, changed_by_username)
  VALUES (p_user_id, v_username, v_role, p_role, v_actor, v_actor_name);
END;
$function$;
REVOKE ALL ON FUNCTION public.set_user_role(uuid, text, text) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.set_user_role(uuid, text, text) TO authenticated;
