# Copper Cloud Arcade — Project Vision

## 1. Project Overview

Copper Cloud is a community browser arcade where users can play games, learn Python, create their own Pygame games, and submit their creations for review and potential publication.

The goal is to make game development accessible to beginners, especially students and younger programmers, while providing a place to share and play games created by the community.

Copper Cloud should be:

- **Accessible:** Beginners can create and play games without installing development software.
- **Educational:** Users learn programming by creating, experimenting, and improving their games.
- **Community-driven:** Users can share their creations and receive feedback.
- **Simple:** The interface should be approachable without sacrificing useful functionality.
- **Safe:** User data, submitted code, and administrative permissions must be handled carefully.

**Live website:** https://copper-cloud.pages.dev/ and https://edburgoyne.github.io/copper-cloud/

## 2. Core Product Areas

### Public Arcade

The public arcade allows visitors to browse and play published games without creating an account.

The arcade should support:

- A browsable library of published games.
- Featured games and game categories.
- Individual game pages with descriptions, controls, and developer credits.
- Browser-based gameplay without requiring downloads.
- Consistent navigation between games and other site features.

Games are built using Pygbag and published through the repository's build pipeline.

The `games/manifest.json` file is the source of truth for games kept in the repository. Super Admins can also publish and update games from the Admin area; those are stored in Supabase and merged in by the site build.

**Game approval does not automatically publish a game.** Publishing is a separate step taken by a Super Admin or the project owner.

### Create — Game Development Workspace

The Create page is intended to become the central workspace for making games.

Rather than requiring users to navigate between separate creation tools, `/create.html` is intended to contain:

1. Beginner-friendly game creation instructions.
2. An embedded Python/Pygame editor.
3. A playable browser preview with Run and Restart controls.
4. Saved project management.
5. Game submission and submission-status functionality.

Users should be able to complete the entire creation process from this page.

The initial priority is functionality. Visual layout and broader frontend redesign decisions will be made later.

The existing Game Studio uses an experimental browser-based Python/Pygame runtime. Full compatibility with published Pygbag games is a long-term improvement goal, not an assumption about current functionality.

### Project Storage

Copper Cloud supports both guest users and authenticated users.

**Guest users:**
- Can create, edit, run, save, and delete games without an account.
- Store projects locally in their browser using IndexedDB.
- Do not automatically synchronize projects between devices.

**Authenticated users:**
- Store their projects in Supabase, which is the authoritative source for their account.
- Can access their saved games across devices.
- Can create, edit, save, and delete their own projects.
- Must not be able to access another user's private projects.

When a guest signs in or creates an account, existing guest projects should automatically migrate into the authenticated user's cloud storage.

Migration must preserve existing work, avoid duplicate uploads, and never delete a local project before its cloud copy is confirmed saved.

Failed saves and synchronization conflicts must not silently destroy or overwrite user data.

Deleting a project requires confirmation.

### Game Submissions

Authenticated users can submit saved games for review.

A submission contains the game's source code and relevant metadata, including its title, description, controls, and optional cover image.

Submissions are separate from saved projects. Editing a saved project does not automatically modify an existing submission.

The submission lifecycle uses these statuses:

| Status | Meaning |
|---|---|
| `submitted` | Awaiting review |
| `changes_requested` | The Super Admin has requested revisions |
| `approved` | Approved by Super Admin; awaiting publishing |
| `implemented` | Added to the arcade by Super Admin; retained for code reference. Internal to Super Admins; submitters see it as `approved` |
| `rejected` | Not approved; the creator may still resubmit a revised saved version |

Users may resubmit a saved project into its existing submission regardless of whether its current status is `submitted`, `changes_requested`, `rejected`, `approved`, or `implemented`.

If the saved project is in `submitted`, `approved`, or `implemented`, upon resubmission, the card is taken out of the super admin's approved list, and goes back to under review. If rejected/deleted, the status goes back to it's original status and the project card returns to the super admin's approved list.

Resubmission retains the original submission ID, overwrites the current snapshot in place, and preserves review history, including earlier approval, implementation, or rejection feedback. Resubmitting returns the status to `submitted`, moving an `approved` or `implemented` game back into the review queue.

Deleting a submission does not delete the original saved game. It does remove it from admin and super admin queues

### Review and Administration

Copper Cloud has three primary permission levels:

**User**
- Creates and manages personal projects.
- Submits games for review.
- Views personal submission statuses and official feedback.
- Revises submissions when changes have been requested.

**Admin**
- Views submissions and their details.
- Reviews source code and game information.
- Recommends approval or rejection.
- Includes a required internal message explaining the recommendation.

Admin recommendations and submission history are internal to Super Admins. They are not official decisions and must not be visible to students or other Admins.

**Super Admin**
- Views submissions and internal recommendations.
- Makes final approval or rejection decisions.
- Requests changes from students.
- Provides official feedback visible to the submitting student.
- Can make decisions without requiring a prior Admin recommendation.
- Publishes, updates and removes games from the Admin area.
- Makes a player an Admin or removes that role. New Super Admins are added only by the project owner, directly in Supabase.

Permissions must be enforced by the backend, not merely through frontend visibility.

The review interface should eventually display submissions as game cards that open into detailed review views.

Final approval does not automatically publish the game.

## 3. Technical Architecture

Copper Cloud uses a static frontend with external services for account and submission functionality.

The main technologies are:

- **HTML, CSS, and JavaScript:** Website interface and client-side functionality.
- **Python and Pygame:** Game development.
- **Pygbag:** Building published games for browser execution.
- **Pyodide and browser workers:** In-browser Game Studio execution, with OpenGL games drawn through WebGL.
- **IndexedDB:** Local guest project storage.
- **Supabase:** Authentication, database storage, submission workflows, and authorization.
- **GitHub Actions:** Automated game builds and site assembly.
- **Cloudflare Pages:** Production website hosting.

The public arcade should remain playable without authentication.

User-generated Python code must run in an appropriately isolated browser environment. Client-side sandboxing alone must not be assumed to provide complete security.

Production database changes are managed manually by the project owner. AI coding agents may inspect migrations and prepare proposed changes but must not execute production database modifications.

## 4. Development Priorities

Copper Cloud development follows these general priorities:

1. **Core functionality:** Restore and complete existing features, particularly submissions and administrative review.
2. **Project management:** Implement reliable cloud storage, local-to-cloud migration, and project deletion.
3. **Creation experience:** Consolidate the editor, instructions, saved games, and submissions into Create.
4. **Usability:** Improve navigation, developer credits, user feedback, and consistent under-construction notices.
5. **Visual design:** Improve the appearance and responsiveness of the frontend after functionality is stable.
6. **Compatibility:** Investigate and improve differences between the experimental Game Studio runtime and published Pygbag games.

A consistent under-construction notice should appear at the bottom of every user-facing page until the project owner decides to remove it.

Published games should not display unnecessary leave-page confirmation dialogs. The editor may warn users when leaving would discard unsaved changes.

The About page and general frontend appearance will be revisited later.

## 5. Development Philosophy

Copper Cloud is developed incrementally, with AI coding assistance and manual review by the project owner.

The project prioritizes:

- Working functionality before visual perfection.
- Reusing existing code where practical.
- Preserving existing user accounts, projects, and submissions.
- Avoiding unnecessary architectural complexity.
- Keeping individual changes focused and reviewable.
- Maintaining clear distinctions between implemented and planned functionality.

The repository uses a lightweight story-based development system:

- `docs/backlog.json` contains proposed and upcoming stories.
- `docs/board.json` contains active, testing, and completed stories.
- `docs/stories/` contains detailed feature specifications.
- `AGENTS.md` defines how AI coding agents should work in the repository.

The JSON files are authoritative for story metadata and status. Individual story specifications define expected behavior and acceptance criteria.

AI coding agents implement features and perform lightweight verification. The project owner performs manual QA, explicitly approves completion, and handles all Git commits and production changes.

## 6. Current State vs. Long-Term Vision

This document describes Copper Cloud's intended direction, **not a claim that every feature is currently implemented**.

Some features already exist, some are partially implemented, and others are planned.

In particular:

- The public arcade and Pygbag publishing pipeline already exist.
- The experimental Game Studio and browser-local project storage already have implementations.
- Accounts, cloud project storage, submissions, reviews, and the combined Create page with its Guide and Game Studio are implemented.
- The Python engines are served from Copper Cloud itself.
- Role management and publishing from the Admin area are implemented.
- Published 3D games run in the Game Studio runtime rather than Pygbag.
- Incoming messages and multiplayer are planned.
- Several of these are still in owner testing; the board shows which.

For implementation status, consult the repository code, `docs/board.json`, `docs/backlog.json`, and the relevant story specifications.

**The long-term objective is a complete, beginner-friendly game development and publishing community where users can learn, create, save, submit, receive feedback, and play games directly in their browsers.**