-- SUB-001 production cleanup + migration. Review and execute once as one transaction.
BEGIN;
LOCK TABLE public.submission_events, public.game_submissions IN ACCESS EXCLUSIVE MODE;
DO $guard$
BEGIN
  IF EXISTS (
    SELECT 1 FROM pg_constraint
    WHERE contype='f'
      AND confrelid IN ('public.game_submissions'::regclass,'public.submission_events'::regclass)
      AND NOT (conrelid='public.submission_events'::regclass
               AND confrelid='public.game_submissions'::regclass
               AND conname='submission_events_submission_id_fkey')
  ) THEN
    RAISE EXCEPTION 'Unexpected foreign key references submission data; abort cleanup';
  END IF;
  IF EXISTS (
    SELECT 1 FROM pg_trigger
    WHERE NOT tgisinternal AND tgrelid='public.game_submissions'::regclass
      AND (tgtype & 8) = 8
  ) THEN
    RAISE EXCEPTION 'Unexpected DELETE trigger on game_submissions; abort cleanup';
  END IF;
  IF EXISTS (
    SELECT 1 FROM pg_trigger
    WHERE NOT tgisinternal AND tgrelid='public.submission_events'::regclass
      AND (tgtype & 8) = 8
  ) THEN
    RAISE EXCEPTION 'Unexpected DELETE trigger on submission_events; abort cleanup';
  END IF;
END;
$guard$;
DELETE FROM public.submission_events;
DELETE FROM public.game_submissions;
ALTER TABLE public.game_submissions
  DROP CONSTRAINT game_submissions_source_length;

ALTER TABLE public.game_submissions
  ADD CONSTRAINT game_submissions_source_length
  CHECK (octet_length(source_code) BETWEEN 1 AND 5242880);

ALTER TABLE public.game_submissions
  ADD COLUMN cover_image_path text;

-- Project IDs are browser-local identifiers, never authorization credentials.
ALTER TABLE public.game_submissions
  ADD COLUMN source_project_id uuid;
CREATE UNIQUE INDEX game_submissions_user_project_unique
  ON public.game_submissions (user_id, source_project_id)
  WHERE source_project_id IS NOT NULL;

-- Preserve legacy rows and their event history while removing the retired state.
UPDATE public.game_submissions SET status = 'submitted' WHERE status = 'under_review';
ALTER TABLE public.game_submissions DROP CONSTRAINT game_submissions_status_valid;
ALTER TABLE public.game_submissions ADD CONSTRAINT game_submissions_status_valid
  CHECK (status = ANY (ARRAY['submitted'::text, 'changes_requested'::text, 'approved'::text, 'rejected'::text]));

ALTER TABLE public.submission_events DROP CONSTRAINT submission_events_type_valid;
ALTER TABLE public.submission_events ADD CONSTRAINT submission_events_type_valid
  CHECK (event_type = ANY (ARRAY['submitted'::text, 'source_updated'::text, 'metadata_updated'::text,
    'review_started'::text, 'changes_requested'::text, 'approval_recommended'::text,
    'rejection_recommended'::text, 'approved'::text, 'rejected'::text, 'published'::text,
    'resubmitted'::text]));

CREATE OR REPLACE FUNCTION public.set_submission_updated_at()
  RETURNS trigger
  LANGUAGE plpgsql
  SET search_path TO ''
AS $function$
BEGIN
  IF OLD.title IS DISTINCT FROM NEW.title
     OR OLD.description IS DISTINCT FROM NEW.description
     OR OLD.controls IS DISTINCT FROM NEW.controls
     OR OLD.source_code IS DISTINCT FROM NEW.source_code
     OR OLD.cover_image_path IS DISTINCT FROM NEW.cover_image_path
     OR OLD.updated_at IS DISTINCT FROM NEW.updated_at
  THEN
    NEW.updated_at = GREATEST(clock_timestamp(), OLD.updated_at + interval '1 microsecond');
  ELSE
    NEW.updated_at = OLD.updated_at;
  END IF;
  RETURN NEW;
END;
$function$;

CREATE OR REPLACE FUNCTION public.record_submission_changes()
  RETURNS trigger
  LANGUAGE plpgsql
  SECURITY DEFINER
  SET search_path TO ''
AS $function$
BEGIN
  IF TG_OP = 'INSERT' THEN
    INSERT INTO public.submission_events (submission_id, actor_id, event_type)
    VALUES (NEW.id, NEW.user_id, 'submitted');
  ELSIF TG_OP = 'UPDATE' THEN
    IF OLD.source_code IS DISTINCT FROM NEW.source_code THEN
      INSERT INTO public.submission_events (submission_id, actor_id, event_type)
      VALUES (NEW.id, auth.uid(), 'source_updated');
    END IF;
    IF OLD.title IS DISTINCT FROM NEW.title
       OR OLD.description IS DISTINCT FROM NEW.description
       OR OLD.controls IS DISTINCT FROM NEW.controls
       OR OLD.cover_image_path IS DISTINCT FROM NEW.cover_image_path
    THEN
      INSERT INTO public.submission_events (submission_id, actor_id, event_type)
      VALUES (NEW.id, auth.uid(), 'metadata_updated');
    END IF;
  END IF;
  RETURN NEW;
END;
$function$;

CREATE OR REPLACE FUNCTION public.check_submission_limit()
RETURNS trigger LANGUAGE plpgsql SET search_path TO '' AS $function$
DECLARE open_count integer;
BEGIN
  IF (TG_OP = 'INSERT' AND NEW.status IN ('submitted', 'changes_requested'))
     OR (TG_OP = 'UPDATE'
         AND OLD.status NOT IN ('submitted', 'changes_requested')
         AND NEW.status IN ('submitted', 'changes_requested'))
  THEN
    PERFORM 1 FROM public.profiles WHERE id = NEW.user_id FOR UPDATE;
    SELECT count(*) INTO open_count FROM public.game_submissions
      WHERE user_id = NEW.user_id AND status IN ('submitted', 'changes_requested');
    IF open_count >= 3 THEN RAISE EXCEPTION 'You already have three open game submissions'; END IF;
  END IF;
  RETURN NEW;
END;
$function$;

DROP TRIGGER IF EXISTS enforce_submission_limit ON public.game_submissions;
CREATE TRIGGER enforce_submission_limit
  BEFORE INSERT OR UPDATE OF status ON public.game_submissions
  FOR EACH ROW
  EXECUTE FUNCTION public.check_submission_limit();

CREATE OR REPLACE FUNCTION public.review_submission(p_submission_id uuid, p_recommendation text, p_feedback text)
RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path TO '' AS $function$
DECLARE v_user_id uuid := (SELECT auth.uid()); v_role text; v_status text; v_content_updated_at timestamptz;
BEGIN
  SELECT role INTO v_role FROM public.profiles WHERE id=v_user_id;
  IF v_user_id IS NULL OR v_role NOT IN ('admin','super_admin') THEN RAISE EXCEPTION 'Admin permissions required'; END IF;
  IF p_recommendation NOT IN ('approve','reject','request_changes') THEN RAISE EXCEPTION 'Invalid recommendation'; END IF;
  IF p_feedback IS NULL OR char_length(trim(p_feedback)) NOT BETWEEN 1 AND 2000 THEN RAISE EXCEPTION 'Feedback must contain 1-2000 characters'; END IF;
  SELECT status, updated_at INTO v_status, v_content_updated_at FROM public.game_submissions WHERE id=p_submission_id FOR UPDATE;
  IF NOT FOUND OR v_status NOT IN ('submitted','changes_requested') THEN RAISE EXCEPTION 'This submission is no longer open for review'; END IF;
  IF p_recommendation = 'request_changes' THEN
    UPDATE public.game_submissions SET status='changes_requested' WHERE id=p_submission_id;
  END IF;
  INSERT INTO public.submission_events(submission_id,actor_id,event_type,details)
  VALUES (p_submission_id,v_user_id,CASE p_recommendation WHEN 'approve' THEN 'approval_recommended' WHEN 'reject' THEN 'rejection_recommended' ELSE 'changes_requested' END,
    jsonb_build_object('recommendation',p_recommendation,'feedback',trim(p_feedback),'reviewed_submission_updated_at',v_content_updated_at));
END;
$function$;

CREATE OR REPLACE FUNCTION public.decide_submission(p_submission_id uuid, p_decision text, p_feedback text)
RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path TO '' AS $function$
DECLARE v_user_id uuid := (SELECT auth.uid()); v_role text; v_status text; v_content_updated_at timestamptz;
BEGIN
  SELECT role INTO v_role FROM public.profiles WHERE id=v_user_id;
  IF v_user_id IS NULL OR v_role IS DISTINCT FROM 'super_admin' THEN RAISE EXCEPTION 'Super Admin permissions required'; END IF;
  IF p_decision NOT IN ('approve','reject') THEN RAISE EXCEPTION 'Invalid decision'; END IF;
  IF p_feedback IS NULL OR char_length(trim(p_feedback)) NOT BETWEEN 1 AND 2000 THEN RAISE EXCEPTION 'Feedback must contain 1-2000 characters'; END IF;
  SELECT status,updated_at INTO v_status,v_content_updated_at FROM public.game_submissions WHERE id=p_submission_id FOR UPDATE;
  IF NOT FOUND OR v_status NOT IN ('submitted','changes_requested') THEN RAISE EXCEPTION 'This submission already has a final decision'; END IF;
  UPDATE public.game_submissions SET status=CASE p_decision WHEN 'approve' THEN 'approved' ELSE 'rejected' END WHERE id=p_submission_id;
  INSERT INTO public.submission_events(submission_id,actor_id,event_type,details)
  VALUES(p_submission_id,v_user_id,CASE p_decision WHEN 'approve' THEN 'approved' ELSE 'rejected' END,jsonb_build_object('decision',p_decision,'feedback',trim(p_feedback),'reviewed_submission_updated_at',v_content_updated_at));
END;
$function$;

INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES ('submission-covers', 'submission-covers', false, 3145728, ARRAY['image/png', 'image/jpeg', 'image/webp'])
ON CONFLICT (id) DO UPDATE
SET public = false,
    file_size_limit = 3145728,
    allowed_mime_types = ARRAY['image/png', 'image/jpeg', 'image/webp'];

DROP POLICY IF EXISTS "Users upload own submission covers" ON storage.objects;
CREATE POLICY "Users upload own submission covers" ON storage.objects
  FOR INSERT TO authenticated
  WITH CHECK (
    bucket_id = 'submission-covers'
    AND name ~ '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\.(png|jpg|webp)$'
    AND split_part(name, '/', 1) = (SELECT auth.uid())::text
  );

DROP POLICY IF EXISTS "Owners and reviewers read submission covers" ON storage.objects;
CREATE POLICY "Owners and reviewers read submission covers" ON storage.objects
  FOR SELECT TO authenticated
  USING (
    bucket_id = 'submission-covers'
    AND (
      split_part(name, '/', 1) = (SELECT auth.uid())::text
      OR EXISTS (
        SELECT 1
        FROM public.game_submissions AS submission
        WHERE submission.cover_image_path = name
          AND public.is_game_reviewer()
      )
    )
  );

DROP POLICY IF EXISTS "Owners delete own submission covers" ON storage.objects;
CREATE POLICY "Owners delete own submission covers" ON storage.objects
  FOR DELETE TO authenticated
  USING (
    bucket_id = 'submission-covers'
    AND split_part(name, '/', 1) = (SELECT auth.uid())::text
  );

CREATE OR REPLACE FUNCTION public.submit_game (
  p_title text,
  p_description text,
  p_controls text,
  p_source_code text,
  p_cover_image_path text,
  p_project_id uuid
)
  RETURNS uuid
  LANGUAGE plpgsql
  SECURITY DEFINER
  SET search_path TO ''
AS $function$
DECLARE
  v_user_id uuid := (SELECT auth.uid());
  v_submission_id uuid;
BEGIN
  IF v_user_id IS NULL THEN
    RAISE EXCEPTION 'You must be logged in to submit a game';
  END IF;

  IF p_project_id IS NULL THEN RAISE EXCEPTION 'A saved project is required'; END IF;
  IF EXISTS (SELECT 1 FROM public.game_submissions WHERE user_id = v_user_id AND source_project_id = p_project_id) THEN
    RAISE EXCEPTION 'This saved project already has a submission; use resubmit';
  END IF;

  IF p_cover_image_path IS NOT NULL AND (
    p_cover_image_path !~ ('^' || v_user_id::text || '/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\.(png|jpg|webp)$')
    OR NOT EXISTS (
      SELECT 1 FROM storage.objects AS stored_file
      WHERE stored_file.bucket_id = 'submission-covers'
        AND stored_file.name = p_cover_image_path
        AND stored_file.metadata ->> 'mimetype' = CASE
          WHEN p_cover_image_path LIKE '%.png' THEN 'image/png'
          WHEN p_cover_image_path LIKE '%.jpg' THEN 'image/jpeg'
          WHEN p_cover_image_path LIKE '%.webp' THEN 'image/webp'
        END
    )
    OR EXISTS (SELECT 1 FROM public.game_submissions WHERE cover_image_path = p_cover_image_path)
  ) THEN
    RAISE EXCEPTION 'The cover image is unavailable or does not belong to this account';
  END IF;

  INSERT INTO public.game_submissions (
    user_id, title, description, controls, source_code, cover_image_path, source_project_id, status
  ) VALUES (
    v_user_id, p_title, p_description, p_controls, p_source_code, p_cover_image_path, p_project_id, 'submitted'
  ) RETURNING id INTO v_submission_id;

  RETURN v_submission_id;
END;
$function$;

REVOKE ALL ON FUNCTION public.submit_game(text, text, text, text, text, uuid) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.submit_game(text, text, text, text, text, uuid) TO authenticated;

-- New clients use only the project-linked creation and resubmission entry points.
DROP FUNCTION IF EXISTS public.submit_game(text, text, text, text);
DROP FUNCTION IF EXISTS public.submit_game(text, text, text, text, text);
DROP FUNCTION IF EXISTS public.edit_submission(uuid, text, text, text, text);
DROP FUNCTION IF EXISTS public.edit_submission(uuid, text, text, text, text, text, boolean);
-- Remove any earlier 8-argument resubmit_game so only the cover-aware signature remains.
DROP FUNCTION IF EXISTS public.resubmit_game(uuid, uuid, timestamptz, text, text, text, text, text);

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
  IF v_status NOT IN ('submitted', 'changes_requested', 'rejected') THEN
    RAISE EXCEPTION 'Approved submissions are finalized';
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
