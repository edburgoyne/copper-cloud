export const LESSONS = [
  {
    id: "game", label: "Game window", title: "Your first game window",
    desc: "The skeleton every Pygame game starts from. Step through it to see what runs, and in what order.",
    outputLabel: "What the player sees", file: "main.py",
    code: [
      "import asyncio",
      "import pygame",
      "",
      "pygame.init()",
      "screen = pygame.display.set_mode((640, 360))",
      "",
      "async def main():",
      "    while True:",
      "        screen.fill((23, 25, 27))",
      "        pygame.display.flip()",
      "        await asyncio.sleep(0)",
      "",
      "asyncio.run(main())"
    ],
    steps: [
      { line: 1, note: "Bring in asyncio, which lets your game share time with the browser." },
      { line: 2, note: "Bring in Pygame, the toolbox for drawing, sound, and keys." },
      { line: 4, note: "Start Pygame up." },
      { line: 5, note: "Open a window 640 pixels wide and 360 tall.", vars: { screen: "640 x 360" }, out: "Window opens" },
      { line: 7, note: "Define main. Python only remembers it here. Nothing inside runs yet." },
      { line: 13, note: "Now start main for real." },
      { line: 8, note: "Loop forever. Each trip around the loop is one frame of your game." },
      { line: 9, note: "Paint the whole window dark.", out: "Window painted dark" },
      { line: 10, note: "Show the finished frame to the player.", out: "Frame shown" },
      { line: 11, note: "Pause for a moment so the browser can breathe. Pygbag needs this line." },
      { line: 8, note: "Back to the top of the loop for the next frame. Lines 9 to 11 repeat about 60 times a second for as long as the game runs." }
    ]
  },
  {
    id: "while", label: "While loops", title: "While loops",
    desc: "A while loop repeats its indented lines for as long as the condition is True.",
    outputLabel: "Printed output", file: "example.py",
    code: [
      "count = 0",
      "while count < 3:",
      '    print("Frame", count)',
      "    count = count + 1",
      'print("Done")'
    ],
    steps: [
      { line: 1, note: "Make a variable called count and store 0 in it.", vars: { count: 0 } },
      { line: 2, note: "Is count < 3? 0 < 3 is True, so run the indented lines." },
      { line: 3, note: "Print the word Frame and the value of count.", out: "Frame 0" },
      { line: 4, note: "Add 1 to count. It is now 1.", vars: { count: 1 } },
      { line: 2, note: "Back to the check. 1 < 3 is True, so go again." },
      { line: 3, note: "Print again.", out: "Frame 1" },
      { line: 4, note: "count is now 2.", vars: { count: 2 } },
      { line: 2, note: "2 < 3 is True. One more trip." },
      { line: 3, note: "Print again.", out: "Frame 2" },
      { line: 4, note: "count is now 3.", vars: { count: 3 } },
      { line: 2, note: "3 < 3 is False, so the loop ends and the indented lines are skipped." },
      { line: 5, note: "The code after the loop runs once.", out: "Done" }
    ]
  },
  {
    id: "if", label: "If statements", title: "If statements",
    desc: "An if statement picks one path. Python checks each condition in order and runs the first one that is True.",
    outputLabel: "Printed output", file: "example.py",
    code: [
      "health = 40",
      "if health > 50:",
      '    print("Looking good")',
      "elif health > 0:",
      '    print("Careful!")',
      "else:",
      '    print("Game over")'
    ],
    steps: [
      { line: 1, note: "Store 40 in a variable called health.", vars: { health: 40 } },
      { line: 2, note: "Is health > 50? 40 > 50 is False, so skip line 3." },
      { line: 4, note: "Try the next condition. 40 > 0 is True." },
      { line: 5, note: "Run this branch. Python skips the else because one path already ran.", out: "Careful!" }
    ]
  },
  {
    id: "fn", label: "Functions", title: "Functions",
    desc: "A function is a named block of code you can reuse. Give it values, and it can hand a value back.",
    outputLabel: "Printed output", file: "example.py",
    code: [
      "def add_points(score, bonus):",
      "    return score + bonus",
      "",
      "total = add_points(10, 5)",
      "print(total)"
    ],
    steps: [
      { line: 1, note: "Define a function. Python remembers it but does not run it yet.", vars: { add_points: "function" } },
      { line: 4, note: "Call add_points with 10 and 5. Python jumps into the function." },
      { line: 2, note: "Inside the function, score is 10 and bonus is 5. Hand back 10 + 5.", vars: { add_points: "function", score: 10, bonus: 5 } },
      { line: 4, note: "The function returned 15, so total is 15. score and bonus are gone because they only exist inside the function.", vars: { add_points: "function", total: 15 } },
      { line: 5, note: "Print the value of total.", out: "15" }
    ]
  }
];

export const AI_PROMPT_GROUPS = [
  {
    id: "starting",
    label: "Starting out",
    prompts: [
      {
        title: "Explain my code",
        body: "I'm new to coding. Explain this file to me line by line in plain English, and don't change anything yet. [paste your code]",
      },
      {
        title: "What does this mean?",
        body: "Explain what [a word or line from your code] does, using a simple comparison and one tiny example.",
      },
    ],
  },
  {
    id: "feature",
    label: "Adding a feature",
    prompts: [
      {
        title: "Move something",
        body: "Add a square to my game that I can move left and right with the arrow keys. Change as little as possible, and tell me which lines you changed and why.",
      },
      {
        title: "Get ideas",
        body: "I'm making a Pygame game for beginners. Suggest five small features I could add one at a time, from easiest to hardest. Don't write any code yet.",
      },
    ],
  },
  {
    id: "fixing",
    label: "Fixing problems",
    prompts: [
      {
        title: "Fix an error",
        body: "My game shows this error: [paste the full error]. Here's my code: [paste your code]. Explain what's going wrong in plain English first, then show me the smallest fix.",
      },
      {
        title: "It's not doing what I expect",
        body: "My [character, score, or enemy] isn't doing what I expect. Here's what I want, here's what happens instead, and here's my code: [paste your code]. Help me find the cause before suggesting changes.",
      },
    ],
  },
  {
    id: "checking",
    label: "Checking your work",
    prompts: [
      {
        title: "Check it for the web",
        body: "I'm going to run my Pygame game in a browser with Pygbag. Check my code: does it use an async main loop that calls await asyncio.sleep(0) every frame, and does it use relative paths for any files? List anything that could break. [paste your code]",
      },
      {
        title: "Quiz me",
        body: "Quiz me, one question at a time, on how the game loop in my code works. Wait for my answer before moving on, and be encouraging. [paste your code]",
      },
    ],
  },
];

export const CHECKLIST_TEXT = `COPPER CLOUD: GETTING A PYGAME GAME READY FOR THE WEB

Copper Cloud runs Pygame games in the browser using Pygbag. A game needs to follow a few rules to work there.

1. Put your game in a file called main.py.
2. Make main() an async function. At the end of each trip around the game loop, call await asyncio.sleep(0). The browser needs that pause to stay responsive.
3. Start the game with asyncio.run(main()).
4. Keep images and sounds in a folder called assets/ next to main.py, and load them with relative paths such as "assets/player.png".
5. Do not use input() or time.sleep(). They freeze the game in a browser.
6. Stick to Pygame and Python's built-in modules unless you know a package works in the browser.
7. Try your game in the browser before you share it. In Game Studio, press Run.

A starting point:

${LESSONS[0].code.join("\n")}

If you use an AI assistant, paste this whole message into it first so it knows the rules.`;

export function computeLessonState(lesson, stepIndex) {
  let vars = {};
  let prevVars = {};
  const out = [];
  const limit = Math.max(0, Math.min(stepIndex, lesson.steps.length - 1));
  for (let i = 0; i <= limit; i += 1) {
    const step = lesson.steps[i];
    if (i === limit) prevVars = { ...vars };
    if (step.vars) vars = { ...step.vars };
    if (typeof step.out === "string") out.push(step.out);
  }
  const changed = new Set();
  for (const [key, value] of Object.entries(vars)) {
    if (!Object.hasOwn(prevVars, key) || prevVars[key] !== value) changed.add(key);
  }
  return { step: lesson.steps[limit], vars, out, changed };
}

export async function copyText(text, button, label = "Copy") {
  let copied = false;
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(text);
      copied = true;
    }
  } catch { /* Fall back to hidden textarea. */ }
  if (!copied && typeof document !== "undefined") {
    const area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.left = "-9999px";
    document.body.append(area);
    area.select();
    try { copied = document.execCommand("copy"); } catch { copied = false; }
    area.remove();
  }
  if (copied && button) {
    clearTimeout(button._copyTimer);
    button.textContent = "Copied";
    button._copyTimer = setTimeout(() => {
      if (button.isConnected) button.textContent = label;
    }, 1500);
  }
}

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function bindTablist(container, items, onSelect) {
  const buttons = [];
  container.replaceChildren(...items.map((item, idx) => {
    const btn = el("button", "workshop-tab", item.label);
    btn.type = "button";
    btn.id = item.tabId;
    btn.setAttribute("role", "tab");
    btn.setAttribute("aria-controls", item.panelId);
    btn.setAttribute("aria-selected", String(idx === 0));
    btn.tabIndex = idx === 0 ? 0 : -1;
    btn.classList.toggle("is-active", idx === 0);
    btn.addEventListener("click", () => select(idx, false));
    btn.addEventListener("keydown", (event) => {
      let next = -1;
      if (event.key === "ArrowRight") next = (idx + 1) % buttons.length;
      else if (event.key === "ArrowLeft") next = (idx - 1 + buttons.length) % buttons.length;
      else if (event.key === "Home") next = 0;
      else if (event.key === "End") next = buttons.length - 1;
      if (next !== -1) {
        event.preventDefault();
        event.stopPropagation();
        select(next, true);
      }
    });
    buttons.push(btn);
    return btn;
  }));

  function select(index, focus) {
    buttons.forEach((btn, i) => {
      const active = i === index;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-selected", String(active));
      btn.tabIndex = active ? 0 : -1;
    });
    if (focus) buttons[index]?.focus();
    onSelect(items[index]);
  }
}

function initChecklist() {
  const toggle = document.querySelector("#checklist-toggle");
  const panel = document.querySelector("#checklist-panel");
  const pre = document.querySelector("#checklist-pre");
  const copyBtn = document.querySelector("#checklist-copy");
  if (!toggle || !panel || !pre || !copyBtn) return;

  pre.textContent = CHECKLIST_TEXT;
  toggle.addEventListener("click", () => {
    const expanded = toggle.getAttribute("aria-expanded") === "true";
    toggle.setAttribute("aria-expanded", String(!expanded));
    panel.hidden = expanded;
  });
  copyBtn.addEventListener("click", () => { void copyText(CHECKLIST_TEXT, copyBtn, "Copy"); });
}

function initLessons() {
  const tabsHost = document.querySelector("#lesson-tabs");
  const panel = document.querySelector("#lesson-panel");
  if (!tabsHost || !panel) return;

  let activeLesson = LESSONS[0];
  let stepIndex = 0;

  const head = el("div", "lesson-head");
  const title = el("h2", "lesson-title");
  const desc = el("p", "lesson-desc");
  head.append(title, desc);

  const grid = el("div", "lesson-grid");
  const codePanel = el("div", "lesson-panel");
  const codeHead = el("div", "lesson-panel-head");
  const codeFile = el("span");
  const codeCopy = el("button", "copy-btn", "Copy");
  codeCopy.type = "button";
  codeHead.append(codeFile, codeCopy);
  const codeBody = el("div", "lesson-code");
  codePanel.append(codeHead, codeBody);

  const side = el("div", "lesson-side");
  const varsPanel = el("div", "lesson-panel");
  const varsHead = el("div", "lesson-panel-head", "Variables");
  const varsBody = el("div", "lesson-vars");
  varsPanel.append(varsHead, varsBody);

  const outPanel = el("div", "lesson-panel");
  const outHead = el("div", "lesson-panel-head");
  const outBody = el("div", "lesson-out");
  outPanel.append(outHead, outBody);
  side.append(varsPanel, outPanel);
  grid.append(codePanel, side);

  const stepGroup = el("div", "lesson-step-group");
  stepGroup.setAttribute("role", "group");
  stepGroup.setAttribute("aria-label", "Step through the code");
  stepGroup.tabIndex = 0;

  const noteBox = el("div", "lesson-note");
  noteBox.setAttribute("aria-live", "polite");
  const noteLine = el("span", "lesson-note-line");
  const noteText = el("span");
  noteBox.append(noteLine, noteText);

  const controls = el("div", "lesson-controls");
  const prevBtn = el("button", "lesson-step-btn", "←");
  prevBtn.type = "button";
  prevBtn.setAttribute("aria-label", "Previous step");
  const nextBtn = el("button", "lesson-step-btn", "→");
  nextBtn.type = "button";
  nextBtn.setAttribute("aria-label", "Next step");
  const stepCount = el("span", "lesson-step-count");
  const progress = el("div", "lesson-progress");
  const progressFill = el("div", "lesson-progress-fill");
  progress.append(progressFill);
  const restartBtn = el("button", "lesson-restart", "Restart");
  restartBtn.type = "button";
  controls.append(prevBtn, nextBtn, stepCount, progress, restartBtn);

  stepGroup.append(noteBox, controls);
  panel.replaceChildren(head, grid, stepGroup);

  function renderStep() {
    const total = activeLesson.steps.length;
    const { step, vars, out, changed } = computeLessonState(activeLesson, stepIndex);
    panel.setAttribute("aria-labelledby", `lesson-tab-${activeLesson.id}`);
    title.textContent = activeLesson.title;
    desc.textContent = activeLesson.desc;
    codeFile.textContent = activeLesson.file;
    outHead.textContent = activeLesson.outputLabel;

    codeBody.replaceChildren(...activeLesson.code.map((lineText, idx) => {
      const lineNum = idx + 1;
      const row = el("div", "lesson-line");
      const active = lineNum === step.line;
      row.classList.toggle("is-active", active);
      if (active) row.setAttribute("aria-current", "true");
      row.append(el("span", "lesson-ln", String(lineNum)), el("span", "lesson-code-text", lineText || " "));
      return row;
    }));

    const varEntries = Object.entries(vars);
    if (!varEntries.length) {
      varsBody.replaceChildren(el("div", "lesson-empty", "None yet"));
    } else {
      varsBody.replaceChildren(...varEntries.map(([name, val]) => {
        const row = el("div", "lesson-var-row");
        const valNode = el("span", "lesson-var-val", String(val));
        if (changed.has(name)) valNode.classList.add("is-changed");
        row.append(el("span", "lesson-var-name", name), valNode);
        return row;
      }));
    }

    if (!out.length) {
      outBody.replaceChildren(el("div", "lesson-empty", "Nothing yet"));
    } else {
      outBody.replaceChildren(...out.map((line) => el("div", "lesson-out-line", line)));
    }

    noteLine.textContent = `Line ${step.line}`;
    noteText.textContent = step.note;
    stepCount.textContent = `Step ${stepIndex + 1} of ${total}`;
    progressFill.style.width = `${((stepIndex + 1) / total) * 100}%`;

    prevBtn.setAttribute("aria-disabled", String(stepIndex === 0));
    nextBtn.setAttribute("aria-disabled", String(stepIndex === total - 1));
    restartBtn.hidden = stepIndex !== total - 1;
  }

  function go(delta) {
    const next = stepIndex + delta;
    if (next < 0 || next >= activeLesson.steps.length) return;
    stepIndex = next;
    renderStep();
  }

  prevBtn.addEventListener("click", () => { if (prevBtn.getAttribute("aria-disabled") !== "true") go(-1); });
  nextBtn.addEventListener("click", () => { if (nextBtn.getAttribute("aria-disabled") !== "true") go(1); });
  restartBtn.addEventListener("click", () => { stepIndex = 0; renderStep(); });
  codeCopy.addEventListener("click", () => { void copyText(activeLesson.code.join("\n"), codeCopy, "Copy"); });

  stepGroup.addEventListener("keydown", (event) => {
    if (event.key === "ArrowLeft") {
      event.preventDefault();
      go(-1);
    } else if (event.key === "ArrowRight") {
      event.preventDefault();
      go(1);
    }
  });

  bindTablist(
    tabsHost,
    LESSONS.map((lesson) => ({ ...lesson, tabId: `lesson-tab-${lesson.id}`, panelId: "lesson-panel" })),
    (lesson) => {
      activeLesson = lesson;
      stepIndex = 0;
      renderStep();
    },
  );
  renderStep();
}

function appendPromptWithPlaceholders(container, text) {
  const parts = text.split(/(\[[^\]]+\])/g);
  for (const part of parts) {
    if (!part) continue;
    if (part.startsWith("[") && part.endsWith("]")) {
      container.append(el("span", "ai-placeholder", part));
    } else {
      container.append(document.createTextNode(part));
    }
  }
}

function initAiPrompts() {
  const tabsHost = document.querySelector("#ai-tabs");
  const panel = document.querySelector("#ai-prompts-panel");
  if (!tabsHost || !panel) return;

  function renderGroup(group) {
    panel.setAttribute("aria-labelledby", `ai-tab-${group.id}`);
    panel.replaceChildren(...group.prompts.map((prompt) => {
      const card = el("article", "ai-prompt-card");
      const head = el("div", "ai-prompt-head");
      head.append(el("span", "ai-prompt-title", prompt.title));
      const copyBtn = el("button", "copy-btn", "Copy");
      copyBtn.type = "button";
      copyBtn.addEventListener("click", () => { void copyText(prompt.body, copyBtn, "Copy"); });
      head.append(copyBtn);
      const body = el("p", "ai-prompt-body");
      appendPromptWithPlaceholders(body, prompt.body);
      card.append(head, body);
      return card;
    }));
  }

  bindTablist(
    tabsHost,
    AI_PROMPT_GROUPS.map((group) => ({ ...group, tabId: `ai-tab-${group.id}`, panelId: "ai-prompts-panel" })),
    renderGroup,
  );
  renderGroup(AI_PROMPT_GROUPS[0]);
}

if (typeof document !== "undefined") {
  initChecklist();
  initLessons();
  initAiPrompts();
}
