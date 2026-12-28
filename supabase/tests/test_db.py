"""Integration tests for the local Copper Cloud Supabase baseline."""

import json
import base64
import os
import threading
import unittest
import urllib.error
import urllib.request
from urllib.parse import quote
import uuid
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

try:
    import psycopg
except ImportError as error:
    raise ImportError(
        "psycopg is not installed. Install the database test requirements into the active venv: "
        "python -m pip install -r requirements-db.txt"
    ) from error


BASE_URL = os.environ.get("SUPABASE_TEST_URL")
ANON_KEY = os.environ.get("SUPABASE_TEST_ANON_KEY")
DB_URL = os.environ.get("SUPABASE_TEST_DATABASE_URL")
VALID = {
    "p_title": "Cloud Hopper",
    "p_description": "A tiny arcade game",
    "p_controls": "Arrow keys move",
    "p_source_code": "print('safe test source')",
}
lock = threading.Lock()


def api(path, body=None, token=None, method=None):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(
        f"{BASE_URL}{path}",
        data=data,
        method=method or ("POST" if data is not None else "GET"),
        headers={
            "apikey": ANON_KEY,
            "Authorization": f"Bearer {token or ANON_KEY}",
            "Content-Type": "application/json",
            "Prefer": "return=representation",
        },
    )
    try:
        with urllib.request.urlopen(request) as response:
            payload = response.read()
            return response.status, json.loads(payload) if payload else None
    except urllib.error.HTTPError as error:
        payload = error.read()
        try:
            details = json.loads(payload)
        except ValueError:
            details = {"message": payload.decode(errors="replace")}
        return error.code, details


class SupabaseDatabaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not all((BASE_URL, ANON_KEY, DB_URL)):
            raise RuntimeError("Run this suite via python tests/test_supabase_db.py")
        cls.db = psycopg.connect(DB_URL)
        cls.api_base = "/rest/v1"

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def account(self, role="player"):
        suffix = uuid.uuid4().hex
        username = f"p{suffix[:12]}"
        status, result = api("/auth/v1/signup", {
            "email": f"db-test-{suffix}@example.invalid",
            "password": f"Test-{suffix}-Password!",
            "data": {"username": username},
        })
        self.assertEqual(status, 200, result)
        self.assertIn("access_token", result, "email confirmations must be disabled locally")
        user = {"id": result["user"]["id"], "username": username, "token": result["access_token"]}
        if role != "player":
            with lock, self.db.cursor() as cursor:
                cursor.execute("UPDATE public.profiles SET role=%s WHERE id=%s", (role, user["id"]))
                self.db.commit()
        return user

    def rpc(self, user, name, body):
        if name == "submit_game" and "p_project_id" not in body:
            body = body | {"p_project_id": str(uuid.uuid4())}
        if name == "submit_game":
            # submit_game has no SQL default for the cover; the frontend always sends it (null when absent).
            body = dict(body)
            body.setdefault("p_cover_image_path", None)
        if name == "resubmit_game" and "p_project_id" not in body and body.get("p_submission_id"):
            row = self.sql("SELECT source_project_id,updated_at FROM public.game_submissions WHERE id=%s", (body["p_submission_id"],))
            body = body | {"p_project_id": str(row[0][0]) if row and row[0][0] else str(uuid.uuid4()), "p_expected_updated_at": row[0][1].isoformat() if row else None}
        if name == "resubmit_game":
            body = dict(body)
            body.setdefault("p_cover_image_path", None)
        return api(f"{self.api_base}/rpc/{name}", body, user.get("token") if user else None)

    def storage_request(self, user, path, payload=None, mime="application/octet-stream", method="POST"):
        request = urllib.request.Request(
            f"{BASE_URL}/storage/v1/{path}",
            data=payload,
            method=method,
            headers={
                "apikey": ANON_KEY,
                "Authorization": f"Bearer {user.get('token') if user else ANON_KEY}",
                "Content-Type": mime,
            },
        )
        try:
            with urllib.request.urlopen(request) as response:
                result = response.read()
                return response.status, json.loads(result) if result else None
        except urllib.error.HTTPError as error:
            result = error.read()
            try:
                body = json.loads(result)
            except ValueError:
                body = {"message": result.decode(errors="replace")}
            return error.code, body

    def submit(self, user, **overrides):
        values = VALID | {"p_project_id": str(uuid.uuid4())} | overrides
        status, data = self.rpc(user, "submit_game", values)
        return status, data

    def create_submission(self, user, **overrides):
        status, data = self.submit(user, **overrides)
        self.assertEqual(status, 200, data)
        return data

    def sql(self, query, params=()):
        with lock, self.db.cursor() as cursor:
            cursor.execute(query, params)
            rows = cursor.fetchall() if cursor.description else []
            self.db.commit()
            return rows

    def events(self, submission_id):
        return self.sql(
            "SELECT event_type, details, created_at FROM public.submission_events WHERE submission_id=%s ORDER BY created_at,id",
            (submission_id,),
        )

    def assert_rpc_error(self, user, name, body, message=None):
        status, data = self.rpc(user, name, body)
        self.assertGreaterEqual(status, 400, data)
        if message:
            self.assertRegex(str(data), message)

    def test_baseline_objects_and_rpc_grants(self):
        row = self.sql("""
            SELECT
              (SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_name IN ('profiles','game_submissions','submission_events')),
              (SELECT count(*) FROM pg_constraint WHERE conrelid IN ('public.profiles'::regclass,'public.game_submissions'::regclass,'public.submission_events'::regclass)),
              (SELECT count(*) FROM pg_policies WHERE schemaname='public'),
              (SELECT count(*) FROM pg_trigger WHERE tgrelid IN ('auth.users'::regclass,'public.game_submissions'::regclass) AND NOT tgisinternal),
              has_function_privilege('authenticated','public.submit_game(text,text,text,text,text,uuid)','EXECUTE'),
              has_function_privilege('anon','public.submit_game(text,text,text,text,text,uuid)','EXECUTE'),
              has_function_privilege('authenticated','public.decide_submission(uuid,text,text)','EXECUTE')
        """)[0]
        self.assertEqual(row[0], 3)
        self.assertGreaterEqual(row[1], 12)
        self.assertGreaterEqual(row[2], 4)
        self.assertGreaterEqual(row[3], 4)
        self.assertEqual(row[4:], (True, False, True))
        rpc_grants = self.sql("""
            SELECT
              has_function_privilege('authenticated','public.change_username(text)','EXECUTE'),
              has_function_privilege('anon','public.change_username(text)','EXECUTE'),
              has_function_privilege('authenticated','public.resubmit_game(uuid,uuid,timestamp with time zone,text,text,text,text,text,boolean)','EXECUTE'),
              has_function_privilege('anon','public.resubmit_game(uuid,uuid,timestamp with time zone,text,text,text,text,text,boolean)','EXECUTE'),
              has_function_privilege('authenticated','public.submit_game(text,text,text,text,text,uuid)','EXECUTE'),
              has_function_privilege('anon','public.submit_game(text,text,text,text,text,uuid)','EXECUTE'),
              to_regprocedure('public.submit_game(text,text,text,text)') IS NULL,
              to_regprocedure('public.submit_game(text,text,text,text,text)') IS NULL,
              to_regprocedure('public.edit_submission(uuid,text,text,text,text)') IS NULL,
              to_regprocedure('public.edit_submission(uuid,text,text,text,text,text,boolean)') IS NULL,
              to_regprocedure('public.resubmit_game(uuid,uuid,timestamp with time zone,text,text,text,text,text)') IS NULL,
              has_function_privilege('authenticated','public.review_submission(uuid,text,text)','EXECUTE'),
              has_function_privilege('anon','public.review_submission(uuid,text,text)','EXECUTE'),
              has_function_privilege('authenticated','public.get_submission_feedback(uuid)','EXECUTE'),
              has_function_privilege('anon','public.get_submission_feedback(uuid)','EXECUTE'),
              has_function_privilege('authenticated','public.mark_submission_implemented(uuid)','EXECUTE'),
              has_function_privilege('anon','public.mark_submission_implemented(uuid)','EXECUTE'),
              has_function_privilege('authenticated','public.get_submission_creator_usernames(uuid[])','EXECUTE'),
              has_function_privilege('anon','public.get_submission_creator_usernames(uuid[])','EXECUTE')
        """)[0]
        self.assertEqual(rpc_grants, (True, False, True, False, True, False, True, True, True, True, True, True, False, True, False, True, False, True, False))

    def test_signup_profile_username_rules_and_casefold_uniqueness(self):
        player = self.account()
        self.assertEqual(self.sql("SELECT id,username,role FROM public.profiles WHERE id=%s", (player["id"],))[0], (uuid.UUID(player["id"]), player["username"], "player"))
        self.assert_rpc_error(player, "change_username", {"new_username": "ab"}, "Username")
        self.assert_rpc_error(player, "change_username", {"new_username": "u" * 21}, "Username")
        self.assert_rpc_error(player, "change_username", {"new_username": "not allowed"}, "Username")
        changed = f"Changed_{player['id'][:8]}"
        self.assertEqual(self.rpc(player, "change_username", {"new_username": changed})[0], 204)
        other = self.account()
        self.assert_rpc_error(other, "change_username", {"new_username": changed.lower()}, "unique|duplicate")

    def test_profile_rls_and_no_direct_role_change_or_anonymous_write(self):
        player, other = self.account(), self.account()
        status, rows = api(f"/rest/v1/profiles?select=id,username,role", token=player["token"])
        self.assertEqual(status, 200)
        self.assertEqual([row["id"] for row in rows], [player["id"]])
        status, rows = api(f"/rest/v1/profiles?select=id&id=eq.{other['id']}", token=player["token"])
        self.assertEqual((status, rows), (200, []))
        status, _ = api(f"/rest/v1/profiles?id=eq.{player['id']}", {"role": "super_admin"}, player["token"], "PATCH")
        self.assertGreaterEqual(status, 400)
        status, _ = api("/rest/v1/profiles", {"id": player["id"], "username": "anonymous"})
        self.assertGreaterEqual(status, 400)

    def test_submit_validation_owner_status_event_and_anonymous_denial(self):
        player = self.account()
        submission_id = self.create_submission(player)
        self.assertEqual(submission_id, self.sql("SELECT id FROM public.game_submissions WHERE id=%s", (submission_id,))[0][0].__str__())
        self.assertEqual(self.sql("SELECT user_id,status FROM public.game_submissions WHERE id=%s", (submission_id,))[0], (uuid.UUID(player["id"]), "submitted"))
        self.assertEqual(self.events(submission_id)[0][0], "submitted")
        self.assertGreaterEqual(self.submit(None)[0], 400)
        for fields, value, expected in [
            ({"p_title"}, "ab", "title"),
            ({"p_title"}, "t" * 101, "title"),
            ({"p_description"}, "", "description"),
            ({"p_description"}, "d" * 2001, "description"),
            ({"p_controls"}, "", "controls"),
            ({"p_controls"}, "c" * 1001, "controls"),
            ({"p_source_code"}, "", "source"),
            ({"p_source_code"}, "x" * 5242881, "source"),
        ]:
            body = VALID.copy()
            body[next(iter(fields))] = value
            status, data = self.rpc(player, "submit_game", body)
            self.assertGreaterEqual(status, 400, data)

    def test_submission_source_limit_accepts_exactly_5_mib_for_submit_and_resubmit(self):
        player = self.account()
        exact_limit = "x" * 5242880
        submission_id = self.create_submission(player, p_source_code=exact_limit)
        self.assertEqual(self.sql("SELECT octet_length(source_code) FROM public.game_submissions WHERE id=%s", (submission_id,))[0][0], 5242880)
        update = {
            "p_submission_id": submission_id,
            "p_title": VALID["p_title"],
            "p_description": VALID["p_description"],
            "p_controls": VALID["p_controls"],
            "p_source_code": exact_limit,
        }
        self.assertEqual(self.rpc(player, "resubmit_game", update)[0], 200)
        self.assertGreaterEqual(self.rpc(player, "resubmit_game", update | {"p_source_code": "x" * 5242881})[0], 400)

    def test_private_cover_upload_submission_and_reviewer_access(self):
        player, other, reviewer = self.account(), self.account(), self.account("admin")
        image = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+j5ZsAAAAASUVORK5CYII=")
        object_id = str(uuid.uuid4())
        path = f"{player['id']}/{object_id}.png"
        status, result = self.storage_request(player, f"object/submission-covers/{quote(path)}", image, "image/png")
        self.assertIn(status, (200, 201), result)
        submission = self.create_submission_with_cover(player, path)
        self.assertEqual(self.sql("SELECT cover_image_path FROM public.game_submissions WHERE id=%s", (submission,))[0][0], path)

        unchanged = VALID | {"p_submission_id": submission, "p_title": "Cover Test Updated"}
        self.assertEqual(self.rpc(player, "resubmit_game", unchanged)[0], 200)
        self.assertEqual(self.sql("SELECT cover_image_path FROM public.game_submissions WHERE id=%s", (submission,))[0][0], path)

        sign_path = f"object/sign/submission-covers/{quote(path)}"
        self.assertLess(self.storage_request(player, sign_path, json.dumps({"expiresIn": 60}).encode(), "application/json")[0], 400)
        self.assertLess(self.storage_request(reviewer, sign_path, json.dumps({"expiresIn": 60}).encode(), "application/json")[0], 400)
        self.assertGreaterEqual(self.storage_request(other, sign_path, json.dumps({"expiresIn": 60}).encode(), "application/json")[0], 400)

        bad_path = f"{other['id']}/{uuid.uuid4()}.png"
        self.assertGreaterEqual(self.storage_request(other, f"object/submission-covers/{quote(bad_path)}", image, "image/svg+xml")[0], 400)
        oversized_path = f"{player['id']}/{uuid.uuid4()}.png"
        self.assertGreaterEqual(self.storage_request(player, f"object/submission-covers/{quote(oversized_path)}", b"x" * (3 * 1024 * 1024 + 1), "image/png")[0], 400)

        replacement = f"{player['id']}/{uuid.uuid4()}.png"
        self.assertIn(self.storage_request(player, f"object/submission-covers/{quote(replacement)}", image, "image/png")[0], (200, 201))
        edit_with_cover = {
            "p_submission_id": submission,
            "p_title": "Cover Test Updated",
            "p_description": VALID["p_description"],
            "p_controls": VALID["p_controls"],
            "p_source_code": VALID["p_source_code"],
            "p_cover_image_path": replacement,
            "p_remove_cover": False,
        }
        self.assertGreaterEqual(self.rpc(other, "resubmit_game", edit_with_cover)[0], 400)
        self.assertEqual(self.rpc(player, "resubmit_game", edit_with_cover)[0], 200)
        self.assertEqual(self.sql("SELECT cover_image_path FROM public.game_submissions WHERE id=%s", (submission,))[0][0], replacement)
        self.assertEqual(self.rpc(player, "resubmit_game", edit_with_cover | {"p_cover_image_path": None, "p_remove_cover": True})[0], 200)
        self.assertIsNone(self.sql("SELECT cover_image_path FROM public.game_submissions WHERE id=%s", (submission,))[0][0])
        self.assertIn(self.storage_request(player, f"object/submission-covers/{quote(replacement)}", None, method="DELETE")[0], (200, 204))

    def upload_cover(self, user):
        image = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+j5ZsAAAAASUVORK5CYII=")
        path = f"{user['id']}/{uuid.uuid4()}.png"
        status, result = self.storage_request(user, f"object/submission-covers/{quote(path)}", image, "image/png")
        self.assertIn(status, (200, 201), result)
        return path

    def cover_of(self, submission_id):
        return self.sql("SELECT cover_image_path FROM public.game_submissions WHERE id=%s", (submission_id,))[0][0]

    def test_resubmit_cover_preserved_replaced_removed_and_invalid_combination(self):
        player = self.account()
        project_id = str(uuid.uuid4())
        original = self.upload_cover(player)
        submission = self.create_submission(player, p_project_id=project_id, p_cover_image_path=original)
        # rpc() fills in the linked project ID and current version token for each call.
        base = VALID | {"p_submission_id": submission}

        # Omitting the cover argument entirely keeps the existing cover.
        self.assertEqual(self.rpc(player, "resubmit_game", base | {"p_source_code": "print('omitted cover')"})[0], 200)
        self.assertEqual(self.cover_of(submission), original)
        # An explicit null cover with p_remove_cover=false also keeps it.
        self.assertEqual(self.rpc(player, "resubmit_game", base | {"p_cover_image_path": None, "p_remove_cover": False})[0], 200)
        self.assertEqual(self.cover_of(submission), original)

        # A replacement cover together with removal is rejected and changes nothing.
        replacement = self.upload_cover(player)
        status, data = self.rpc(player, "resubmit_game", base | {"p_cover_image_path": replacement, "p_remove_cover": True})
        self.assertGreaterEqual(status, 400, data)
        self.assertRegex(str(data), "not both")
        self.assertEqual(self.cover_of(submission), original)

        # An explicit replacement swaps the cover.
        self.assertEqual(self.rpc(player, "resubmit_game", base | {"p_cover_image_path": replacement})[0], 200)
        self.assertEqual(self.cover_of(submission), replacement)

        # Only p_remove_cover=true clears it.
        self.assertEqual(self.rpc(player, "resubmit_game", base | {"p_remove_cover": True})[0], 200)
        self.assertIsNone(self.cover_of(submission))
        for path in (original, replacement):
            self.assertIn(self.storage_request(player, f"object/submission-covers/{quote(path)}", None, method="DELETE")[0], (200, 204))

    def test_decide_submission_records_approved_and_rejected_events(self):
        player, super_admin = self.account(), self.account("super_admin")
        for decision, status_value in (("approve", "approved"), ("reject", "rejected")):
            item = self.create_submission(player, p_title=f"Decision {decision}")
            feedback = f"Final {decision} note"
            status, data = self.rpc(super_admin, "decide_submission", {"p_submission_id": item, "p_decision": decision, "p_feedback": feedback})
            self.assertEqual(status, 204, data)
            self.assertEqual(self.sql("SELECT status FROM public.game_submissions WHERE id=%s", (item,))[0][0], status_value)
            event_type, details, _ = self.events(item)[-1]
            self.assertEqual(event_type, status_value)
            self.assertEqual(details["decision"], decision)
            self.assertEqual(details["feedback"], feedback)

    def create_submission_with_cover(self, user, path):
        values = VALID | {"p_cover_image_path": path, "p_project_id": str(uuid.uuid4())}
        status, data = self.rpc(user, "submit_game", values)
        self.assertEqual(status, 200, data)
        return data

    def test_three_open_submission_limit_and_closed_slot_reuse(self):
        player, super_admin = self.account(), self.account("super_admin")
        ids = [self.create_submission(player, p_title=f"Cloud Game {i}") for i in range(3)]
        self.assertGreaterEqual(self.submit(player, p_title="Cloud Fourth")[0], 400)
        status, data = self.rpc(super_admin, "decide_submission", {"p_submission_id": ids[0], "p_decision": "approve", "p_feedback": "Ready"})
        self.assertEqual(status, 204, data)
        self.create_submission(player, p_title="Cloud Fourth")

    def test_project_linked_resubmission_preserves_id_and_events_and_rejects_other_owner(self):
        player, other = self.account(), self.account()
        project_id = str(uuid.uuid4())
        submission_id = self.create_submission(player, p_project_id=project_id)
        original_events = self.events(submission_id)
        body = {
            "p_submission_id": submission_id, "p_project_id": project_id,
            "p_expected_updated_at": self.sql("SELECT updated_at FROM public.game_submissions WHERE id=%s", (submission_id,))[0][0].isoformat(),
            "p_title": "Cloud Hopper Revised", "p_description": VALID["p_description"],
            "p_controls": VALID["p_controls"], "p_source_code": "print('saved revision')",
            "p_cover_image_path": None,
        }
        self.assertGreaterEqual(self.rpc(other, "resubmit_game", body)[0], 400)
        self.assertEqual(self.rpc(player, "resubmit_game", body)[0], 200)
        self.assertEqual(self.sql("SELECT id,source_project_id,status,source_code FROM public.game_submissions WHERE source_project_id=%s", (project_id,))[0],
                         (uuid.UUID(submission_id), uuid.UUID(project_id), "submitted", "print('saved revision')"))
        self.assertGreater(len(self.events(submission_id)), len(original_events))
        self.assertIn("resubmitted", [event[0] for event in self.events(submission_id)])
        self.assertEqual(self.sql("SELECT count(*) FROM public.game_submissions WHERE user_id=%s AND source_project_id=%s", (player["id"], project_id))[0][0], 1)
        self.assertGreaterEqual(self.rpc(player, "resubmit_game", body)[0], 400, "stale concurrent resubmission must be rejected")
        self.assertGreaterEqual(self.submit(player, p_project_id=project_id)[0], 400, "a project cannot create a duplicate submission")

    def test_unchanged_resubmission_advances_version_and_records_event(self):
        player = self.account()
        project_id = str(uuid.uuid4())
        submission_id = self.create_submission(player, p_project_id=project_id)
        before = self.sql("SELECT updated_at FROM public.game_submissions WHERE id=%s", (submission_id,))[0][0]
        body = {"p_submission_id": submission_id, "p_project_id": project_id,
                "p_expected_updated_at": before.isoformat(), "p_title": VALID["p_title"],
                "p_description": VALID["p_description"], "p_controls": VALID["p_controls"],
                "p_source_code": VALID["p_source_code"], "p_cover_image_path": None}
        self.assertEqual(self.rpc(player, "resubmit_game", body)[0], 200)
        after = self.sql("SELECT updated_at FROM public.game_submissions WHERE id=%s", (submission_id,))[0][0]
        self.assertGreater(after, before)
        self.assertEqual(self.events(submission_id)[-1][0], "resubmitted")
        self.assertGreaterEqual(self.rpc(player, "resubmit_game", body)[0], 400, "the old version token must be stale")

    def test_rejected_submission_can_be_resubmitted_without_losing_rejection_event(self):
        player, super_admin = self.account(), self.account("super_admin")
        project_id = str(uuid.uuid4())
        submission = self.create_submission(player, p_project_id=project_id)
        self.assertEqual(self.rpc(super_admin, "decide_submission", {"p_submission_id": submission, "p_decision": "reject", "p_feedback": "Try again"})[0], 204)
        body = {"p_submission_id": submission, "p_project_id": project_id, "p_expected_updated_at": self.sql("SELECT updated_at FROM public.game_submissions WHERE id=%s", (submission,))[0][0].isoformat(), "p_title": VALID["p_title"], "p_description": VALID["p_description"], "p_controls": VALID["p_controls"], "p_source_code": "print('retry')", "p_cover_image_path": None}
        self.assertEqual(self.rpc(player, "resubmit_game", body)[0], 200)
        self.assertEqual(self.sql("SELECT status FROM public.game_submissions WHERE id=%s", (submission,))[0][0], "submitted")
        self.assertIn("rejected", [event[0] for event in self.events(submission)])

    def test_resubmit_owner_only_content_events_and_updated_at_rules(self):
        player, other = self.account(), self.account()
        submission_id = self.create_submission(player)
        edit_body = {"p_submission_id": submission_id, "p_title": "Someone Else", "p_description": VALID["p_description"], "p_controls": VALID["p_controls"], "p_source_code": VALID["p_source_code"]}
        self.assertGreaterEqual(self.rpc(other, "resubmit_game", edit_body)[0], 400)
        before = self.sql("SELECT updated_at FROM public.game_submissions WHERE id=%s", (submission_id,))[0][0]
        owner_body = edit_body | {"p_title": VALID["p_title"]}
        self.assertEqual(self.rpc(player, "resubmit_game", owner_body)[0], 200)
        same = self.sql("SELECT updated_at FROM public.game_submissions WHERE id=%s", (submission_id,))[0][0]
        self.assertGreater(same, before, "every resubmission advances the version token")
        changed_body = owner_body | {"p_title": "Cloud Hopper Plus", "p_source_code": "print('updated')"}
        self.assertEqual(self.rpc(player, "resubmit_game", changed_body)[0], 200)
        after = self.sql("SELECT updated_at FROM public.game_submissions WHERE id=%s", (submission_id,))[0][0]
        self.assertGreaterEqual(after, before)
        event_types = [row[0] for row in self.events(submission_id)]
        self.assertIn("source_updated", event_types)
        self.assertIn("metadata_updated", event_types)

    def test_changes_requested_rejected_and_approved_can_all_be_resubmitted(self):
        player, admin, super_admin = self.account(), self.account("admin"), self.account("super_admin")
        requested = self.create_submission(player)
        self.assert_rpc_error(admin, "review_submission", {"p_submission_id": requested, "p_recommendation": "request_changes", "p_feedback": "Add scoring"}, "Invalid recommendation")
        self.assert_rpc_error(admin, "decide_submission", {"p_submission_id": requested, "p_decision": "request_changes", "p_feedback": "Add scoring"}, "Super Admin permissions required")
        status, data = self.rpc(super_admin, "decide_submission", {"p_submission_id": requested, "p_decision": "request_changes", "p_feedback": "Add scoring"})
        self.assertEqual(status, 204, data)
        self.assertEqual(self.sql("SELECT status FROM public.game_submissions WHERE id=%s", (requested,))[0][0], "changes_requested")
        body = {"p_submission_id": requested, "p_title": "Scored Game", "p_description": "desc", "p_controls": "keys", "p_source_code": "print('ok')"}
        self.assertEqual(self.rpc(player, "resubmit_game", body)[0], 200)
        self.assertEqual(self.sql("SELECT status FROM public.game_submissions WHERE id=%s", (requested,))[0][0], "submitted")
        for decision in ("approve", "reject"):
            item = self.create_submission(player, p_title=f"{decision.title()} Game")
            self.assertEqual(self.rpc(super_admin, "decide_submission", {"p_submission_id": item, "p_decision": decision, "p_feedback": "Done"})[0], 204)
            expected_event = "approved" if decision == "approve" else "rejected"
            self.assertIn(expected_event, [event[0] for event in self.events(item)])
            result = self.rpc(player, "resubmit_game", body | {"p_submission_id": item})[0]
            self.assertEqual(result, 200)
            self.assertEqual(self.sql("SELECT status FROM public.game_submissions WHERE id=%s", (item,))[0][0], "submitted")
            self.assertIn(expected_event, [event[0] for event in self.events(item)])
            self.assertIn("resubmitted", [event[0] for event in self.events(item)])

    def test_role_checks_recommendations_required_feedback_and_closed_review(self):
        player, admin, super_admin = self.account(), self.account("admin"), self.account("super_admin")
        item = self.create_submission(player)
        review = {"p_submission_id": item, "p_recommendation": "approve", "p_feedback": "Looks good"}
        self.assertGreaterEqual(self.rpc(player, "review_submission", review)[0], 400)
        self.assertGreaterEqual(self.rpc(player, "decide_submission", {"p_submission_id": item, "p_decision": "approve", "p_feedback": "ok"})[0], 400)
        self.assertGreaterEqual(self.rpc(admin, "decide_submission", {"p_submission_id": item, "p_decision": "approve", "p_feedback": "ok"})[0], 400)
        self.assertGreaterEqual(self.rpc(admin, "review_submission", review | {"p_feedback": "  "})[0], 400)
        for recommendation, expected in (("approve", "approval_recommended"), ("reject", "rejection_recommended")):
            author = self.account()
            item = self.create_submission(author, p_title=f"Review {recommendation}")
            status, data = self.rpc(admin, "review_submission", {"p_submission_id": item, "p_recommendation": recommendation, "p_feedback": "Please review"})
            self.assertEqual(status, 204, data)
            self.assertEqual(self.sql("SELECT status FROM public.game_submissions WHERE id=%s", (item,))[0][0], "submitted", "recommendations never change status")
            event = self.events(item)[-1]
            self.assertEqual(event[0], expected)
            self.assertEqual(event[1]["feedback"], "Please review")
            self.assertIsNotNone(event[2])
        for role_user in (admin, super_admin):
            item = self.create_submission(self.account(), p_title="Request Changes Recommendation")
            self.assert_rpc_error(role_user, "review_submission", {"p_submission_id": item, "p_recommendation": "request_changes", "p_feedback": "x"}, "Invalid recommendation")
            self.assertEqual(self.sql("SELECT status FROM public.game_submissions WHERE id=%s", (item,))[0][0], "submitted")
        self.assert_rpc_error(player, "decide_submission", {"p_submission_id": item, "p_decision": "request_changes", "p_feedback": "x"}, "Super Admin permissions required")
        closed = self.create_submission(player, p_title="Closed Submission")
        self.assertEqual(self.rpc(super_admin, "decide_submission", {"p_submission_id": closed, "p_decision": "approve", "p_feedback": "Approved"})[0], 204)
        self.assertGreaterEqual(self.rpc(admin, "review_submission", review | {"p_submission_id": closed})[0], 400)
        self.assertGreaterEqual(self.rpc(super_admin, "decide_submission", {"p_submission_id": closed, "p_decision": "reject", "p_feedback": "Again"})[0], 400)
        super_review_item = self.create_submission(self.account(), p_title="Super Admin Review")
        self.assertEqual(self.rpc(super_admin, "review_submission", review | {"p_submission_id": super_review_item})[0], 204)

    def test_submission_and_audit_rls_feedback_privacy_and_anon_rpc(self):
        player, other, admin, super_admin = self.account(), self.account(), self.account("admin"), self.account("super_admin")
        own_id, other_id = self.create_submission(player), self.create_submission(other, p_title="Other Game")
        status, own_rows = api("/rest/v1/game_submissions?select=id", token=player["token"])
        self.assertEqual(status, 200)
        self.assertEqual([row["id"] for row in own_rows], [own_id])
        status, reviewer_rows = api("/rest/v1/game_submissions?select=id", token=admin["token"])
        self.assertEqual(status, 200)
        reviewer_ids = {row["id"] for row in reviewer_rows}
        self.assertTrue({own_id, other_id}.issubset(reviewer_ids))
        super_status, super_rows = api("/rest/v1/game_submissions?select=id", token=super_admin["token"])
        self.assertEqual(super_status, 200)
        self.assertTrue({own_id, other_id}.issubset({row["id"] for row in super_rows}))
        status, _ = api("/rest/v1/game_submissions", VALID | {"user_id": player["id"]}, player["token"])
        self.assertGreaterEqual(status, 400)
        status, rows = api(f"/rest/v1/game_submissions?id=eq.{own_id}", {"status": "approved"}, player["token"], "PATCH")
        self.assertGreaterEqual(status, 400)
        self.assertEqual(self.sql("SELECT status FROM public.game_submissions WHERE id=%s", (own_id,))[0][0], "submitted")
        for method, body in (("POST", {"submission_id": own_id, "event_type": "approved"}), ("PATCH", {"event_type": "approved"}), ("DELETE", None)):
            status, _ = api(f"/rest/v1/submission_events?submission_id=eq.{own_id}", body, player["token"], method)
            self.assertGreaterEqual(status, 400)
        status, rows = api("/rest/v1/submission_events?select=id", token=player["token"])
        self.assertEqual((status, rows), (200, []))
        status, rows = api("/rest/v1/submission_events?select=id", token=admin["token"])
        self.assertEqual((status, rows), (200, []))
        status, _ = self.rpc(admin, "review_submission", {"p_submission_id": own_id, "p_recommendation": "approve", "p_feedback": "Fix title"})
        self.assertEqual(status, 204)
        status, _ = self.rpc(admin, "review_submission", {"p_submission_id": own_id, "p_recommendation": "reject", "p_feedback": "Internal concern"})
        self.assertEqual(status, 204)
        self.assertEqual(self.rpc(player, "get_submission_feedback", {"p_submission_id": own_id}), (200, []), "internal recommendations are never exposed to submitters")
        self.assertEqual(self.rpc(super_admin, "decide_submission", {"p_submission_id": own_id, "p_decision": "request_changes", "p_feedback": "Fix title"})[0], 204)
        status, feedback = self.rpc(player, "get_submission_feedback", {"p_submission_id": own_id})
        self.assertEqual(status, 200)
        self.assertEqual([(row["event_type"], row["feedback"]) for row in feedback], [("changes_requested", "Fix title")])
        self.assertNotIn("Internal concern", json.dumps(feedback))
        self.assertEqual(self.rpc(player, "get_submission_feedback", {"p_submission_id": other_id}), (200, []))
        status, history = api("/rest/v1/submission_events?select=id", token=super_admin["token"])
        self.assertEqual(status, 200)
        self.assertTrue(any(row["id"] for row in history))
        for name, body in (
            ("change_username", {"new_username": "Anonymous"}),
            ("resubmit_game", {"p_submission_id": own_id, "p_title": "Title", "p_description": "Description", "p_controls": "Keys", "p_source_code": "pass"}),
            ("decide_submission", {"p_submission_id": own_id, "p_decision": "approve", "p_feedback": "anon"}),
            ("get_submission_feedback", {"p_submission_id": own_id}),
        ):
            self.assertGreaterEqual(self.rpc(None, name, body)[0], 400, name)
        self.assertGreaterEqual(self.rpc(None, "review_submission", {"p_submission_id": own_id, "p_recommendation": "approve", "p_feedback": "anon"})[0], 400)

    def test_recommendation_staleness_and_event_history(self):
        player, admin = self.account(), self.account("admin")
        item = self.create_submission(player)
        self.assertEqual(self.rpc(admin, "review_submission", {"p_submission_id": item, "p_recommendation": "approve", "p_feedback": "Looks good"})[0], 204)
        recommendation = next(row for row in self.events(item) if row[0] == "approval_recommended")
        body = {"p_submission_id": item, "p_title": VALID["p_title"], "p_description": VALID["p_description"], "p_controls": VALID["p_controls"], "p_source_code": "print('new source')"}
        self.assertEqual(self.rpc(player, "resubmit_game", body)[0], 200)
        current = self.sql("SELECT updated_at FROM public.game_submissions WHERE id=%s", (item,))[0][0]
        reviewed_at = datetime.fromisoformat(recommendation[1]["reviewed_submission_updated_at"].replace("Z", "+00:00"))
        self.assertLess(reviewed_at, current)
        self.assertIn("approval_recommended", [row[0] for row in self.events(item)])
        self.assertIn("source_updated", [row[0] for row in self.events(item)])

    def test_resubmit_open_submission_cap_enforcement_and_already_open_allowed(self):
        player, admin, super_admin = self.account(), self.account("admin"), self.account("super_admin")
        rejected_project = str(uuid.uuid4())
        rejected_id = self.create_submission(player, p_title="Rejected Slot", p_project_id=rejected_project)
        self.assertEqual(
            self.rpc(super_admin, "decide_submission", {"p_submission_id": rejected_id, "p_decision": "reject", "p_feedback": "Needs work"})[0],
            204,
        )

        # Fill all 3 open slots: two 'submitted' and one 'changes_requested'.
        open_submitted = self.create_submission(player, p_title="Open Slot 1")
        open_Second = self.create_submission(player, p_title="Open Slot 2")
        open_changes = self.create_submission(player, p_title="Open Slot 3")
        self.assertEqual(
            self.rpc(super_admin, "decide_submission", {"p_submission_id": open_changes, "p_decision": "request_changes", "p_feedback": "Adjust speed"})[0],
            204,
        )

        # (a) With 3 open submissions, resubmitting a 4th rejected submission is blocked.
        self.assert_rpc_error(
            player,
            "resubmit_game",
            VALID | {"p_submission_id": rejected_id, "p_source_code": "print('blocked retry')"},
            "You already have three open game submissions",
        )
        self.assertEqual(self.sql("SELECT status FROM public.game_submissions WHERE id=%s", (rejected_id,))[0][0], "rejected")

        # (c) Resubmitting already-open rows ('submitted' and 'changes_requested') at 3 open still succeeds.
        self.assertEqual(
            self.rpc(player, "resubmit_game", VALID | {"p_submission_id": open_submitted, "p_source_code": "print('still open 1')"})[0],
            200,
        )
        self.assertEqual(
            self.rpc(player, "resubmit_game", VALID | {"p_submission_id": open_changes, "p_source_code": "print('addressed changes')"})[0],
            200,
        )
        self.assertEqual(
            self.sql("SELECT count(*) FROM public.game_submissions WHERE user_id=%s AND status IN ('submitted','changes_requested')", (player["id"],))[0][0],
            3,
        )

        # (b) Closing one open slot allows resubmitting the rejected submission.
        self.assertEqual(
            self.rpc(super_admin, "decide_submission", {"p_submission_id": open_Second, "p_decision": "reject", "p_feedback": "Closing slot"})[0],
            204,
        )
        self.assertEqual(
            self.rpc(player, "resubmit_game", VALID | {"p_submission_id": rejected_id, "p_source_code": "print('retry now fits')"})[0],
            200,
        )
        self.assertEqual(self.sql("SELECT status FROM public.game_submissions WHERE id=%s", (rejected_id,))[0][0], "submitted")
        self.assertEqual(
            self.sql("SELECT count(*) FROM public.game_submissions WHERE user_id=%s AND status IN ('submitted','changes_requested')", (player["id"],))[0][0],
            3,
        )

    def test_concurrent_submit_and_rejected_resubmit_race_for_third_slot(self):
        player, super_admin = self.account(), self.account("super_admin")
        for round_index in range(4):
            # Close any existing open rows from the previous round so each round starts with 2 open + 1 rejected.
            for (open_id,) in self.sql(
                "SELECT id FROM public.game_submissions WHERE user_id=%s AND status IN ('submitted','changes_requested')",
                (player["id"],),
            ):
                self.assertEqual(
                    self.rpc(super_admin, "decide_submission", {"p_submission_id": str(open_id), "p_decision": "approve", "p_feedback": "Closed"})[0],
                    204,
                )

            rejected_project = str(uuid.uuid4())
            rejected_id = self.create_submission(player, p_title=f"Race Rejected {round_index}", p_project_id=rejected_project)
            self.assertEqual(
                self.rpc(super_admin, "decide_submission", {"p_submission_id": rejected_id, "p_decision": "reject", "p_feedback": "Try again"})[0],
                204,
            )
            expected_updated_at = self.sql("SELECT updated_at FROM public.game_submissions WHERE id=%s", (rejected_id,))[0][0].isoformat()
            self.create_submission(player, p_title=f"Race Open A {round_index}")
            self.create_submission(player, p_title=f"Race Open B {round_index}")

            resubmit_payload = VALID | {
                "p_submission_id": rejected_id,
                "p_project_id": rejected_project,
                "p_expected_updated_at": expected_updated_at,
                "p_source_code": f"print('race resubmit {round_index}')",
                "p_cover_image_path": None,
                "p_remove_cover": False,
            }
            submit_payload = VALID | {
                "p_title": f"Race Submit {round_index}",
                "p_project_id": str(uuid.uuid4()),
                "p_cover_image_path": None,
            }

            barrier = threading.Barrier(2)

            def run_submit():
                barrier.wait(timeout=10)
                return api(f"{self.api_base}/rpc/submit_game", submit_payload, player["token"])

            def run_resubmit():
                barrier.wait(timeout=10)
                return api(f"{self.api_base}/rpc/resubmit_game", resubmit_payload, player["token"])

            with ThreadPoolExecutor(max_workers=2) as pool:
                future_submit = pool.submit(run_submit)
                future_resubmit = pool.submit(run_resubmit)
                results = [future_submit.result(), future_resubmit.result()]

            statuses = [status for status, _ in results]
            self.assertEqual(statuses.count(200), 1, results)
            failures = [data for status, data in results if status >= 400]
            self.assertEqual(len(failures), 1, results)
            self.assertRegex(str(failures[0]), "You already have three open game submissions")
            open_count = self.sql(
                "SELECT count(*) FROM public.game_submissions WHERE user_id=%s AND status IN ('submitted','changes_requested')",
                (player["id"],),
            )[0][0]
            self.assertEqual(open_count, 3)

    def test_concurrent_submission_limit(self):
        player = self.account()
        self.create_submission(player, p_title="Race First")
        self.create_submission(player, p_title="Race Second")
        def request(index):
            return self.submit(player, p_title=f"Race Item {index}")[0]
        with ThreadPoolExecutor(max_workers=6) as pool:
            statuses = list(pool.map(request, range(6)))
        self.assertEqual(statuses.count(200), 1)
        self.assertEqual(sum(status >= 400 for status in statuses), 5)
        count = self.sql("SELECT count(*) FROM public.game_submissions WHERE user_id=%s AND status IN ('submitted','changes_requested')", (player["id"],))[0][0]
        self.assertEqual(count, 3)

    def test_concurrent_decisions_are_serialized(self):
        player, super_admin = self.account(), self.account("super_admin")
        item = self.create_submission(player)
        decisions = (("approve", "Approved"), ("reject", "Rejected"))
        def request(pair):
            decision, feedback = pair
            return self.rpc(super_admin, "decide_submission", {"p_submission_id": item, "p_decision": decision, "p_feedback": feedback})[0]
        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = list(pool.map(request, decisions))
        self.assertEqual(statuses.count(204), 1)
        self.assertEqual(sum(status >= 400 for status in statuses), 1)
        final_events = [row for row in self.events(item) if row[0] in ("approved", "rejected")]
        self.assertEqual(len(final_events), 1)


    def resubmit_body(self, submission_id, **overrides):
        row = self.sql("SELECT source_project_id,updated_at FROM public.game_submissions WHERE id=%s", (submission_id,))[0]
        return {"p_submission_id": submission_id, "p_project_id": str(row[0]), "p_expected_updated_at": row[1].isoformat(),
                "p_title": VALID["p_title"], "p_description": VALID["p_description"], "p_controls": VALID["p_controls"],
                "p_source_code": "print('revised')", "p_cover_image_path": None} | overrides

    def approved_submission(self, player, super_admin, **overrides):
        item = self.create_submission(player, **overrides)
        self.assertEqual(self.rpc(super_admin, "decide_submission", {"p_submission_id": item, "p_decision": "approve", "p_feedback": "Approved"})[0], 204)
        return item

    def test_mark_submission_implemented_permissions_and_transitions(self):
        player, admin, super_admin = self.account(), self.account("admin"), self.account("super_admin")
        item = self.approved_submission(player, super_admin)
        for user in (None, player, admin):
            self.assertGreaterEqual(self.rpc(user, "mark_submission_implemented", {"p_submission_id": item})[0], 400)
        self.assertEqual(self.sql("SELECT status FROM public.game_submissions WHERE id=%s", (item,))[0][0], "approved")
        status, data = self.rpc(super_admin, "mark_submission_implemented", {"p_submission_id": item})
        self.assertEqual(status, 204, data)
        self.assertEqual(self.sql("SELECT status FROM public.game_submissions WHERE id=%s", (item,))[0][0], "implemented")
        event_type, details, _ = self.events(item)[-1]
        self.assertEqual(event_type, "implemented")
        self.assertIn("reviewed_submission_updated_at", details)
        self.assert_rpc_error(super_admin, "mark_submission_implemented", {"p_submission_id": item}, "Only approved submissions")
        # Students see official feedback only; no implemented history entry.
        self.assertEqual([row["event_type"] for row in self.rpc(player, "get_submission_feedback", {"p_submission_id": item})[1]], ["approved"])
        submitted = self.create_submission(player, p_title="Still Open")
        changes = self.create_submission(player, p_title="Needs Changes")
        self.assertEqual(self.rpc(super_admin, "decide_submission", {"p_submission_id": changes, "p_decision": "request_changes", "p_feedback": "x"})[0], 204)
        rejected = self.create_submission(self.account(), p_title="Rejected One")
        self.assertEqual(self.rpc(super_admin, "decide_submission", {"p_submission_id": rejected, "p_decision": "reject", "p_feedback": "x"})[0], 204)
        for other in (submitted, changes, rejected, str(uuid.uuid4())):
            self.assert_rpc_error(super_admin, "mark_submission_implemented", {"p_submission_id": other}, "Only approved submissions")
        # Closed submissions cannot receive new official decisions or recommendations.
        self.assert_rpc_error(super_admin, "decide_submission", {"p_submission_id": item, "p_decision": "request_changes", "p_feedback": "x"}, "final decision")
        self.assert_rpc_error(admin, "review_submission", {"p_submission_id": item, "p_recommendation": "approve", "p_feedback": "x"}, "no longer open")

    def test_approved_and_implemented_resubmission_preserves_id_history_and_respects_cap(self):
        player, super_admin = self.account(), self.account("super_admin")
        approved = self.approved_submission(player, super_admin, p_title="Approved Game")
        implemented = self.approved_submission(player, super_admin, p_title="Implemented Game")
        self.assertEqual(self.rpc(super_admin, "mark_submission_implemented", {"p_submission_id": implemented})[0], 204)
        open_ids = [self.create_submission(player, p_title=f"Open {i}") for i in range(3)]
        # Closed rows do not count toward the cap, but re-entering review does.
        for item in (approved, implemented):
            self.assert_rpc_error(player, "resubmit_game", self.resubmit_body(item), "three open game submissions")
        self.assertEqual(self.sql("SELECT status FROM public.game_submissions WHERE id=%s", (implemented,))[0][0], "implemented")
        for open_id in open_ids[:2]:
            self.assertEqual(self.rpc(super_admin, "decide_submission", {"p_submission_id": open_id, "p_decision": "reject", "p_feedback": "x"})[0], 204)
        for item, previous in ((approved, "approved"), (implemented, "implemented")):
            before = [row[0] for row in self.events(item)]
            status, data = self.rpc(player, "resubmit_game", self.resubmit_body(item))
            self.assertEqual(status, 200, data)
            self.assertEqual(self.sql("SELECT id,status FROM public.game_submissions WHERE id=%s", (item,))[0], (uuid.UUID(item), "submitted"))
            events = self.events(item)
            self.assertEqual([row[0] for row in events][:len(before)], before, "history is preserved")
            self.assertIn(previous, [row[0] for row in events])
            resubmitted = [row for row in events if row[0] == "resubmitted"]
            self.assertEqual(len(resubmitted), 1)
            self.assertEqual(resubmitted[0][1]["previous_status"], previous)

    def test_creator_username_lookup_is_reviewer_only_and_limited_to_submitters(self):
        player, bystander, admin, super_admin = self.account(), self.account(), self.account("admin"), self.account("super_admin")
        self.create_submission(player)
        ids = [player["id"], bystander["id"]]
        for reviewer in (admin, super_admin):
            status, rows = self.rpc(reviewer, "get_submission_creator_usernames", {"p_user_ids": ids})
            self.assertEqual(status, 200, rows)
            self.assertEqual(rows, [{"user_id": player["id"], "username": player["username"]}])
        for user in (None, player, bystander):
            self.assertGreaterEqual(self.rpc(user, "get_submission_creator_usernames", {"p_user_ids": ids})[0], 400)
        # Direct profile access is not broadened for reviewers.
        status, rows = api(f"/rest/v1/profiles?select=id&id=eq.{player['id']}", token=admin["token"])
        self.assertEqual((status, rows), (200, []))

    def test_role_changes_are_super_admin_only_limited_and_recorded(self):
        player, admin, super_admin, other_super = self.account(), self.account("admin"), self.account("super_admin"), self.account("super_admin")
        role = lambda user: self.sql("SELECT role FROM public.profiles WHERE id=%s", (user["id"],))[0][0]
        body = {"p_user_id": player["id"], "p_role": "admin", "p_expected_role": "player"}
        for user in (None, player, admin):
            self.assert_rpc_error(user, "set_user_role", body)
            self.assert_rpc_error(user, "search_user_accounts", {"p_search": player["username"]})
        self.assertEqual(role(player), "player")
        status, rows = self.rpc(super_admin, "search_user_accounts", {"p_search": player["username"].upper()})
        self.assertEqual(status, 200, rows)
        self.assertEqual([(row["user_id"], row["role"]) for row in rows], [(player["id"], "player")])
        self.assertNotIn("email", rows[0])

        self.assertEqual(self.rpc(super_admin, "set_user_role", body)[0], 204)
        self.assertEqual(role(player), "admin")
        # The same request again is out of date.
        self.assert_rpc_error(super_admin, "set_user_role", body, "account changed")
        self.assertEqual(self.rpc(super_admin, "set_user_role", {"p_user_id": player["id"], "p_role": "player", "p_expected_role": "admin"})[0], 204)

        self.assert_rpc_error(super_admin, "set_user_role", body | {"p_role": "super_admin"}, "Only the player and admin")
        self.assert_rpc_error(super_admin, "set_user_role", {"p_user_id": super_admin["id"], "p_role": "player", "p_expected_role": "super_admin"}, "your own role")
        self.assert_rpc_error(super_admin, "set_user_role", {"p_user_id": other_super["id"], "p_role": "player", "p_expected_role": "super_admin"}, "cannot be changed here")
        self.assert_rpc_error(super_admin, "set_user_role", body | {"p_user_id": str(uuid.uuid4())}, "not found")
        self.assertEqual((role(super_admin), role(other_super)), ("super_admin", "super_admin"))

        path = f"/rest/v1/role_changes?select=old_role,new_role,changed_by_username&user_id=eq.{player['id']}&order=id"
        self.assertEqual(api(path, token=super_admin["token"]), (200, [
            {"old_role": "player", "new_role": "admin", "changed_by_username": super_admin["username"]},
            {"old_role": "admin", "new_role": "player", "changed_by_username": super_admin["username"]},
        ]))
        self.assertEqual(api(path, token=admin["token"]), (200, []))
        self.assertGreaterEqual(api(path)[0], 400)
        self.assertGreaterEqual(api("/rest/v1/role_changes", {"username": "x", "old_role": "a", "new_role": "b", "changed_by_username": "x"}, super_admin["token"])[0], 400)

    def game_body(self, game_id, **overrides):
        return {
            "p_id": game_id, "p_title": " Test Game ", "p_description": "A game", "p_category": "Arcade", "p_creator": "Tester",
            "p_controls": ["Arrows: move"], "p_aspect_width": 800, "p_aspect_height": 600, "p_version": "1.0.0",
            "p_thumbnail_alt": "A test game", "p_featured": False, "p_explore": True,
            "p_source_code": "print(1)", "p_cover_path": None, "p_submission_id": None,
        } | overrides

    def test_publishing_is_super_admin_only_and_keeps_history(self):
        player, admin, super_admin = self.account(), self.account("admin"), self.account("super_admin")
        game_id = f"test-{uuid.uuid4().hex[:12]}"
        self.addCleanup(self.sql, "DELETE FROM public.published_games WHERE id=%s", (game_id,))
        png = b"\x89PNG\r\n\x1a\n" + b"0" * 32
        cover = f"{game_id}/{uuid.uuid4()}.png"
        for user in (None, player, admin):
            self.assert_rpc_error(user, "publish_game", self.game_body(game_id))
            self.assert_rpc_error(user, "unpublish_game", {"p_id": game_id})
            self.assertGreaterEqual(self.storage_request(user, f"object/published-covers/{cover}", png, "image/png")[0], 400)
        self.assert_rpc_error(super_admin, "publish_game", self.game_body(game_id, p_cover_path=cover), "not uploaded")
        self.assertEqual(self.storage_request(super_admin, f"object/published-covers/{cover}", png, "image/png")[0], 200)
        self.assertEqual(self.rpc(super_admin, "publish_game", self.game_body(game_id, p_cover_path=cover))[0], 204)

        public = f"/rest/v1/published_games?select=title,version,source_code,cover_path&id=eq.{game_id}"
        first = {"title": "Test Game", "version": "1.0.0", "source_code": "print(1)", "cover_path": cover}
        self.assertEqual(api(public), (200, [first]))
        # Leaving the source and cover empty keeps them.
        self.assertEqual(self.rpc(super_admin, "publish_game", self.game_body(game_id, p_version="1.1.0", p_source_code=None))[0], 204)
        self.assertEqual(api(public), (200, [first | {"version": "1.1.0"}]))

        for changes in ({"p_id": "Bad Id"}, {"p_id": "con"}, {"p_title": " "}, {"p_controls": []}, {"p_controls": [""]}, {"p_aspect_width": 0}, {"p_source_code": ""}, {"p_featured": None}):
            self.assert_rpc_error(super_admin, "publish_game", self.game_body(game_id, **changes))
        for method, body in (("PATCH", {"title": "x"}), ("DELETE", None)):
            self.assertGreaterEqual(api(f"/rest/v1/published_games?id=eq.{game_id}", body, super_admin["token"], method)[0], 400)

        self.assertEqual(self.rpc(super_admin, "unpublish_game", {"p_id": game_id})[0], 204)
        self.assert_rpc_error(super_admin, "unpublish_game", {"p_id": game_id}, "not published")
        self.assertEqual(api(public), (200, []))
        self.assertEqual(api(public, token=admin["token"]), (200, []))
        self.assertEqual(len(api(public, token=super_admin["token"])[1]), 1)

        history = f"/rest/v1/published_game_events?select=event_type,version,source_changed,actor_username&game_id=eq.{game_id}&order=id"
        name = super_admin["username"]
        self.assertEqual(api(history, token=super_admin["token"])[1], [
            {"event_type": "published", "version": "1.0.0", "source_changed": True, "actor_username": name},
            {"event_type": "updated", "version": "1.1.0", "source_changed": False, "actor_username": name},
            {"event_type": "unpublished", "version": "1.1.0", "source_changed": False, "actor_username": name},
        ])
        self.assertEqual(api(history, token=admin["token"]), (200, []))

    def test_publishing_a_submission_requires_approval_and_marks_it_implemented(self):
        player, super_admin = self.account(), self.account("super_admin")
        game_id = f"test-{uuid.uuid4().hex[:12]}"
        self.addCleanup(self.sql, "DELETE FROM public.published_games WHERE id=%s", (game_id,))
        waiting = self.create_submission(player)
        self.assert_rpc_error(super_admin, "publish_game", self.game_body(game_id, p_submission_id=waiting), "Only approved")
        self.assertEqual(self.sql("SELECT count(*) FROM public.published_games WHERE id=%s", (game_id,))[0][0], 0)
        approved = self.approved_submission(player, super_admin)
        self.assertEqual(self.sql("SELECT count(*) FROM public.published_games WHERE id=%s", (game_id,))[0][0], 0, "approval never publishes")
        for _ in range(2):
            self.assertEqual(self.rpc(super_admin, "publish_game", self.game_body(game_id, p_submission_id=approved))[0], 204)
        self.assertEqual(self.sql("SELECT status FROM public.game_submissions WHERE id=%s", (approved,))[0][0], "implemented")
        self.assertEqual([row[0] for row in self.events(approved)].count("implemented"), 1)

    def test_game_saves_are_private_and_limited(self):
        ann, bob, admin = self.account(), self.account(), self.account("super_admin")
        path = "/rest/v1/game_saves"
        row = {"user_id": ann["id"], "game_id": "dominion", "slot": "campaign", "data": {"turn": 1}}
        mine = f"{path}?user_id=eq.{ann['id']}&game_id=eq.dominion&slot=eq.campaign"
        self.assertEqual(api(path, row, ann["token"])[0], 201)
        self.assertEqual(api(path, row, ann["token"])[0], 409)
        status, rows = api(mine, token=ann["token"])
        self.assertEqual((status, rows[0]["data"]), (200, {"turn": 1}))

        # Nobody else can see, change, delete or create it: not other players, admins or visitors.
        for other in (bob, admin):
            self.assertEqual(api(mine, token=other["token"]), (200, []))
            api(mine, {"data": {"turn": 99}}, other["token"], "PATCH")
            api(mine, token=other["token"], method="DELETE")
            self.assertGreaterEqual(api(path, row | {"slot": "planted"}, other["token"])[0], 400)
        self.assertGreaterEqual(api(mine)[0], 400)
        self.assertGreaterEqual(api(path, row | {"slot": "planted"})[0], 400)
        self.assertEqual(self.sql("SELECT slot, data FROM public.game_saves WHERE user_id=%s", (ann["id"],)), [("campaign", {"turn": 1})])

        # A save made from an old version changes nothing.
        first = rows[0]["updated_at"]
        when = "&updated_at=eq." + quote(first)
        api(mine + when, {"data": {"turn": 2}}, ann["token"], "PATCH")
        api(mine + when, {"data": {"turn": 3}}, ann["token"], "PATCH")
        self.assertEqual(api(mine, token=ann["token"])[1][0]["data"], {"turn": 2})

        for changes in ({"slot": "Bad Slot"}, {"slot": ""}, {"game_id": "../x"}, {"slot": "big", "data": {"x": "y" * 530000}}, {"slot": "none", "data": None}):
            self.assertGreaterEqual(api(path, row | changes, ann["token"])[0], 400, str(changes)[:60])
        for changes in ({"user_id": bob["id"]}, {"slot": "other"}, {"updated_at": "2020-01-01T00:00:00Z"}):
            self.assertGreaterEqual(api(mine, changes, ann["token"], "PATCH")[0], 400)

        self.sql("INSERT INTO public.game_saves (user_id, game_id, slot, data) SELECT %s, 'x', 's' || n, '1' FROM generate_series(1, 299) n", (ann["id"],))
        self.assertGreaterEqual(api(path, row | {"slot": "one-too-many"}, ann["token"])[0], 400)
        api(mine, token=ann["token"], method="DELETE")
        self.assertEqual(api(mine, token=ann["token"]), (200, []))

if __name__ == "__main__":
    unittest.main()
