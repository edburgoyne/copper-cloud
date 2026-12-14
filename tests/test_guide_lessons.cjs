const assert = require("node:assert/strict");
const path = require("node:path");
const test = require("node:test");
const { pathToFileURL } = require("node:url");

test("every lesson step line is in bounds and vars/out types are valid", async () => {
  const mod = await import(pathToFileURL(path.resolve(__dirname, "../site-assets/guide-lessons.js")).href);
  const { LESSONS, computeLessonState } = mod;
  assert.equal(LESSONS.length, 4);

  for (const lesson of LESSONS) {
    assert.ok(Array.isArray(lesson.code) && lesson.code.length > 0);
    assert.ok(Array.isArray(lesson.steps) && lesson.steps.length > 0);

    for (let i = 0; i < lesson.steps.length; i += 1) {
      const step = lesson.steps[i];
      assert.equal(Number.isInteger(step.line), true, `${lesson.id} step ${i + 1} line must be integer`);
      assert.ok(step.line >= 1 && step.line <= lesson.code.length, `${lesson.id} step ${i + 1} line ${step.line} out of bounds (1..${lesson.code.length})`);
      assert.equal(typeof step.note, "string");
      if (step.vars !== undefined) {
        assert.equal(typeof step.vars, "object");
        assert.notEqual(step.vars, null);
        assert.equal(Array.isArray(step.vars), false);
      }
      if (step.out !== undefined) {
        assert.equal(typeof step.out, "string");
      }

      const state = computeLessonState(lesson, i);
      assert.equal(typeof state.vars, "object");
      assert.equal(Array.isArray(state.out), true);
      assert.ok(state.out.every((line) => typeof line === "string"));
    }

    // Verify stepping forward to end and back to step 0 produces exact replay
    const last = computeLessonState(lesson, lesson.steps.length - 1);
    const first = computeLessonState(lesson, 0);
    assert.ok(last.out.length >= first.out.length);
    assert.deepEqual(first, computeLessonState(lesson, 0));
  }
});
