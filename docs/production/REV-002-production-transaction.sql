-- REV-002/REV-003/REV-004 production migration. Owner-only. Review, then execute once as one transaction.
-- Body below the guard is an exact copy of supabase/migrations/20261209000000_review_permissions_lifecycle.sql.
-- No rows are deleted or rewritten; only constraints and functions change.
BEGIN;
LOCK TABLE public.submission_events, public.game_submissions IN SHARE ROW EXCLUSIVE MODE;
DO $guard$
BEGIN
  -- SUB-001 (20261126000000) schema must already be applied.
  IF (SELECT count(*) FROM information_schema.columns
      WHERE table_schema='public' AND table_name='game_submissions'
        AND column_name IN ('cover_image_path','source_project_id')) <> 2 THEN
    RAISE EXCEPTION 'Prerequisite missing: SUB-001 columns cover_image_path/source_project_id';
  END IF;
  IF to_regprocedure('public.resubmit_game(uuid,uuid,timestamp with time zone,text,text,text,text,text,boolean)') IS NULL
     OR to_regprocedure('public.submit_game(text,text,text,text,text,uuid)') IS NULL
     OR to_regprocedure('public.review_submission(uuid,text,text)') IS NULL
     OR to_regprocedure('public.decide_submission(uuid,text,text)') IS NULL
     OR to_regprocedure('public.get_submission_feedback(uuid)') IS NULL THEN
    RAISE EXCEPTION 'Prerequisite missing: SUB-001 submission RPC signatures';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid='public.game_submissions'::regclass AND conname='game_submissions_status_valid')
     OR NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid='public.submission_events'::regclass AND conname='submission_events_type_valid'
                    AND pg_get_constraintdef(oid) LIKE '%resubmitted%') THEN
    RAISE EXCEPTION 'Prerequisite missing: SUB-001 status/event constraints';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgrelid='public.game_submissions'::regclass AND tgname='enforce_submission_limit'
                 AND NOT tgisinternal AND pg_get_triggerdef(oid) LIKE '%UPDATE OF status%') THEN
    RAISE EXCEPTION 'Prerequisite missing: SUB-001 enforce_submission_limit (INSERT OR UPDATE OF status) trigger';
  END IF;
  IF EXISTS (SELECT 1 FROM public.game_submissions
             WHERE status NOT IN ('submitted','changes_requested','approved','rejected','implemented')) THEN
    RAISE EXCEPTION 'Unexpected submission status values exist; review before migrating';
  END IF;
END;
$guard$;

-- REV-002 / REV-003 / REV-004: reviewer permissions, submission lifecycle and implemented tracking.
-- Incremental on top of 20261126000000_submission_source_images. Preserves all rows and event history.

-- 1. Allow the internal 'implemented' status and event type.
ALTER TABLE public.game_submissions DROP CONSTRAINT game_submissions_status_valid;
ALTER TABLE public.game_submissions ADD CONSTRAINT game_submissions_status_valid
  CHECK (status = ANY (ARRAY['submitted'::text, 'changes_requested'::text, 'approved'::text,
    'rejected'::text, 'implemented'::text]));

ALTER TABLE public.submission_events DROP CONSTRAINT submission_events_type_valid;
ALTER TABLE public.submission_events ADD CONSTRAINT submission_events_type_valid
  CHECK (event_type = ANY (ARRAY['submitted'::text, 'source_updated'::text, 'metadata_updated'::text,
    'review_started'::text, 'changes_requested'::text, 'approval_recommended'::text,
    'rejection_recommended'::text, 'approved'::text, 'rejected'::text, 'published'::text,
    'resubmitted'::text, 'implemented'::text]));

-- 2. Admin (or Super Admin) internal recommendations only. Never changes status.
CREATE OR REPLACE FUNCTION public.review_submission(p_submission_id uuid, p_recommendation text, p_feedback text)
RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path TO '' AS $function$
DECLARE v_user_id uuid := (SELECT auth.uid()); v_role text; v_status text; v_content_updated_at timestamptz;
BEGIN
  SELECT role INTO v_role FROM public.profiles WHERE id = v_user_id;
  IF v_user_id IS NULL OR v_role IS NULL OR v_role NOT IN ('admin', 'super_admin') THEN
    RAISE EXCEPTION 'Admin permissions required';
  END IF;
  IF p_recommendation IS NULL OR p_recommendation NOT IN ('approve', 'reject') THEN
    RAISE EXCEPTION 'Invalid recommendation';
  END IF;
  IF p_feedback IS NULL OR char_length(trim(p_feedback)) NOT BETWEEN 1 AND 2000 THEN
    RAISE EXCEPTION 'Feedback must contain 1-2000 characters';
  END IF;
  SELECT status, updated_at INTO v_status, v_content_updated_at
  FROM public.game_submissions WHERE id = p_submission_id FOR UPDATE;
  IF NOT FOUND OR v_status NOT IN ('submitted', 'changes_requested') THEN
    RAISE EXCEPTION 'This submission is no longer open for review';
  END IF;
  INSERT INTO public.submission_events (submission_id, actor_id, event_type, details)
  VALUES (p_submission_id, v_user_id,
    CASE p_recommendation WHEN 'approve' THEN 'approval_recommended' ELSE 'rejection_recommended' END,
    jsonb_build_object('recommendation', p_recommendation, 'feedback', trim(p_feedback),
      'reviewed_submission_updated_at', v_content_updated_at));
END;
$function$;

-- 3. Super Admin official actions: request changes, approve, reject. Feedback is submitter-visible.
CREATE OR REPLACE FUNCTION public.decide_submission(p_submission_id uuid, p_decision text, p_feedback text)
RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path TO '' AS $function$
DECLARE v_user_id uuid := (SELECT auth.uid()); v_role text; v_status text; v_content_updated_at timestamptz;
  v_new_status text;
BEGIN
  SELECT role INTO v_role FROM public.profiles WHERE id = v_user_id;
  IF v_user_id IS NULL OR v_role IS DISTINCT FROM 'super_admin' THEN
    RAISE EXCEPTION 'Super Admin permissions required';
  END IF;
  IF p_decision IS NULL OR p_decision NOT IN ('approve', 'reject', 'request_changes') THEN
    RAISE EXCEPTION 'Invalid decision';
  END IF;
  IF p_feedback IS NULL OR char_length(trim(p_feedback)) NOT BETWEEN 1 AND 2000 THEN
    RAISE EXCEPTION 'Feedback must contain 1-2000 characters';
  END IF;
  SELECT status, updated_at INTO v_status, v_content_updated_at
  FROM public.game_submissions WHERE id = p_submission_id FOR UPDATE;
  IF NOT FOUND OR v_status NOT IN ('submitted', 'changes_requested') THEN
    RAISE EXCEPTION 'This submission already has a final decision';
  END IF;
  v_new_status := CASE p_decision
    WHEN 'approve' THEN 'approved'
    WHEN 'reject' THEN 'rejected'
    ELSE 'changes_requested'
  END;
  UPDATE public.game_submissions SET status = v_new_status WHERE id = p_submission_id;
  INSERT INTO public.submission_events (submission_id, actor_id, event_type, details)
  VALUES (p_submission_id, v_user_id, v_new_status,
    jsonb_build_object('decision', p_decision, 'feedback', trim(p_feedback),
      'reviewed_submission_updated_at', v_content_updated_at));
END;
$function$;

-- 4. Super Admin marks an approved submission as manually implemented. Never publishes anything.
CREATE OR REPLACE FUNCTION public.mark_submission_implemented(p_submission_id uuid)
RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path TO '' AS $function$
DECLARE v_user_id uuid := (SELECT auth.uid()); v_role text; v_status text; v_content_updated_at timestamptz;
BEGIN
  SELECT role INTO v_role FROM public.profiles WHERE id = v_user_id;
  IF v_user_id IS NULL OR v_role IS DISTINCT FROM 'super_admin' THEN
    RAISE EXCEPTION 'Super Admin permissions required';
  END IF;
  SELECT status, updated_at INTO v_status, v_content_updated_at
  FROM public.game_submissions WHERE id = p_submission_id FOR UPDATE;
  IF NOT FOUND OR v_status IS DISTINCT FROM 'approved' THEN
    RAISE EXCEPTION 'Only approved submissions can be marked as implemented';
  END IF;
  UPDATE public.game_submissions SET status = 'implemented' WHERE id = p_submission_id;
  INSERT INTO public.submission_events (submission_id, actor_id, event_type, details)
  VALUES (p_submission_id, v_user_id, 'implemented',
    jsonb_build_object('reviewed_submission_updated_at', v_content_updated_at));
END;
$function$;
REVOKE ALL ON FUNCTION public.mark_submission_implemented(uuid) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.mark_submission_implemented(uuid) TO authenticated;

-- 5. Submitters see only official Super Admin feedback, never internal recommendations
--    or the internal implemented event.
CREATE OR REPLACE FUNCTION public.get_submission_feedback(p_submission_id uuid)
RETURNS TABLE (event_type text, feedback text, created_at timestamp with time zone)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path TO '' AS $function$
  SELECT e.event_type, e.details ->> 'feedback', e.created_at
  FROM public.submission_events AS e
  JOIN public.game_submissions AS s ON s.id = e.submission_id
  WHERE s.id = p_submission_id
    AND s.user_id = (SELECT auth.uid())
    AND e.event_type IN ('changes_requested', 'approved', 'rejected')
  ORDER BY e.created_at DESC, e.id DESC;
$function$;

-- 6. Reviewer-only username lookup for submitters. Does not broaden direct profile access.
CREATE OR REPLACE FUNCTION public.get_submission_creator_usernames(p_user_ids uuid[])
RETURNS TABLE (user_id uuid, username text)
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path TO '' AS $function$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM public.profiles
    WHERE id = (SELECT auth.uid()) AND role IN ('admin', 'super_admin')
  ) THEN
    RAISE EXCEPTION 'Admin permissions required';
  END IF;
  RETURN QUERY
    SELECT p.id, p.username
    FROM public.profiles AS p
    WHERE p.id = ANY (COALESCE(p_user_ids, ARRAY[]::uuid[]))
      AND EXISTS (SELECT 1 FROM public.game_submissions AS s WHERE s.user_id = p.id);
END;
$function$;
REVOKE ALL ON FUNCTION public.get_submission_creator_usernames(uuid[]) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.get_submission_creator_usernames(uuid[]) TO authenticated;

-- 7. Owners may resubmit from any status. Re-entering 'submitted' from approved, rejected or
--    implemented is counted by enforce_submission_limit (three open submissions).
CREATE OR REPLACE FUNCTION public.resubmit_game (
  p_submission_id uuid,
  p_project_id uuid,
  p_expected_updated_at timestamptz,
  p_title text,
  p_description text,
  p_controls text,
  p_source_code text,
  p_cover_image_path text,
  p_remove_cover boolean DEFAULT false
)
RETURNS timestamptz
LANGUAGE plpgsql SECURITY DEFINER SET search_path TO ''
AS $function$
DECLARE
  v_user_id uuid := (SELECT auth.uid());
  v_status text;
  v_project_id uuid;
  v_updated_at_before timestamptz;
  v_updated_at timestamptz;
BEGIN
  IF v_user_id IS NULL THEN RAISE EXCEPTION 'You must be logged in'; END IF;
  IF p_cover_image_path IS NOT NULL AND COALESCE(p_remove_cover, false) THEN
    RAISE EXCEPTION 'Choose either a replacement cover image or cover removal, not both';
  END IF;
  PERFORM 1 FROM public.profiles WHERE id = v_user_id FOR UPDATE;
  SELECT status, source_project_id, updated_at INTO v_status, v_project_id, v_updated_at_before
  FROM public.game_submissions
  WHERE id = p_submission_id AND user_id = v_user_id FOR UPDATE;
  IF NOT FOUND OR v_project_id IS DISTINCT FROM p_project_id THEN
    RAISE EXCEPTION 'Submission is not linked to this project or is unavailable';
  END IF;
  IF v_updated_at_before IS DISTINCT FROM p_expected_updated_at THEN RAISE EXCEPTION 'Submission changed; refresh before resubmitting'; END IF;
  IF v_status NOT IN ('submitted', 'changes_requested', 'rejected', 'approved', 'implemented') THEN
    RAISE EXCEPTION 'This submission cannot be resubmitted';
  END IF;
  IF p_cover_image_path IS NOT NULL AND (
    p_cover_image_path !~ ('^' || v_user_id::text || '/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\.(png|jpg|webp)$')
    OR NOT EXISTS (SELECT 1 FROM storage.objects o WHERE o.bucket_id='submission-covers' AND o.name=p_cover_image_path
      AND o.metadata->>'mimetype'=CASE WHEN p_cover_image_path LIKE '%.png' THEN 'image/png' WHEN p_cover_image_path LIKE '%.jpg' THEN 'image/jpeg' WHEN p_cover_image_path LIKE '%.webp' THEN 'image/webp' END)
    OR EXISTS (SELECT 1 FROM public.game_submissions s WHERE s.cover_image_path=p_cover_image_path AND s.id<>p_submission_id)
  ) THEN RAISE EXCEPTION 'Cover image is unavailable or does not belong to this account'; END IF;
  UPDATE public.game_submissions SET title=p_title, description=p_description, controls=p_controls,
    source_code=p_source_code,
    cover_image_path=CASE
      WHEN p_cover_image_path IS NOT NULL THEN p_cover_image_path
      WHEN COALESCE(p_remove_cover, false) THEN NULL
      ELSE cover_image_path
    END,
    status='submitted',
    updated_at=GREATEST(clock_timestamp(), v_updated_at_before + interval '1 microsecond')
  WHERE id=p_submission_id RETURNING updated_at INTO v_updated_at;
  INSERT INTO public.submission_events(submission_id,actor_id,event_type,details)
  VALUES (p_submission_id,v_user_id,'resubmitted',jsonb_build_object('previous_status',v_status,
    'reviewed_submission_updated_at',v_updated_at_before,'resubmitted_submission_updated_at',v_updated_at));
  RETURN v_updated_at;
END;
$function$;
REVOKE ALL ON FUNCTION public.resubmit_game(uuid, uuid, timestamptz, text, text, text, text, text, boolean) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.resubmit_game(uuid, uuid, timestamptz, text, text, text, text, text, boolean) TO authenticated;

COMMIT;
