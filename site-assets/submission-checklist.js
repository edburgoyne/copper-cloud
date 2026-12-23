import { CHECKLIST_TEXT, copyText } from "./guide-lessons.js";

const ITEMS = [
  "I ran this exact version in Game Studio and played it without errors.",
  "The game loop calls await asyncio.sleep(0), and the game starts with asyncio.run(main()).",
  "It does not use input() or time.sleep(), and it only imports Pygame and modules that come with Python.",
  "The title, description, controls and cover image are correct.",
  "I made this game or have permission to share it, and it is suitable for everyone.",
];
const PUBLISH_ITEM = "The game ID, screen size and version are correct, and I know this puts the game on the public site.";

// Text inside comments and strings should not trigger or satisfy a check.
function codeOnly(source) {
  return source.replace(/"""[\s\S]*?"""|'''[\s\S]*?'''|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|#[^\n]*/g, (text) => (text[0] === "#" ? "" : '""'));
}

export function findSourceProblems(source) {
  const text = String(source || "");
  const code = codeOnly(text);
  const problems = [];
  if (!/\bimport\s+pygame\b|\bfrom\s+pygame\b/.test(code)) problems.push("Pygame is not imported.");
  if (!/\bawait\s+(?:asyncio\.)?sleep\s*\(/.test(code)) problems.push("There is no await asyncio.sleep(0), so the browser tab would probably freeze.");
  if (!/\basyncio\.run\s*\(/.test(code)) problems.push("The game is never started with asyncio.run(main()).");
  if (/(?:^|[^\w.])input\s*\(/m.test(code)) problems.push("input() is used. It freezes games in the browser.");
  if (/\btime\.sleep\s*\(|\bfrom\s+time\s+import[^\n]*\bsleep\b/.test(code)) problems.push("time.sleep() is used. It freezes games in the browser.");
  const unsupported = /^\s*(?:import|from)\s+(tkinter|turtle|requests|socket|multiprocessing|subprocess)\b/m.exec(code);
  if (unsupported) problems.push(`${unsupported[1]} is imported. It does not work in the browser.`);
  if (/^\s*(?:import|from)\s+threading\b/m.test(code)) problems.push("threading is imported. Threads cannot start in the browser, so make sure the game works without them.");
  if (/(?:image\.load|mixer\.Sound|music\.load)\s*\(\s*[rbf]?["']/.test(text)) problems.push("It loads image or sound files. Only the Python code is sent, so those files would be missing.");
  return problems;
}

// Find the window size, including sizes kept in constants such as WIDTH and HEIGHT.
export function findScreenSize(source) {
  const call = /set_mode\(\s*(?:size\s*=\s*)?[([]?\s*(\w+)\s*(?:,\s*(\w+))?/.exec(source);
  if (!call) return null;
  const number = (name) => {
    if (/^\d+$/.test(name)) return Number(name);
    const alone = new RegExp(`^\\s*${name}\\s*=\\s*(\\d+)\\s*(?:#.*)?$`, "m").exec(source);
    if (alone) return Number(alone[1]);
    for (const [, names, values] of source.matchAll(/^\s*(\w+(?:\s*,\s*\w+)+)\s*=\s*\(?\s*(\d+(?:\s*,\s*\d+)+)/gm)) {
      const at = names.split(",").map((item) => item.trim()).indexOf(name);
      if (at >= 0) return Number(values.split(",")[at]) || null;
    }
    return null;
  };
  let [, width, height] = call;
  if (!/^\d/.test(width)) {
    const pair = new RegExp(`^\\s*${width}\\s*=\\s*[([]?\\s*(\\w+)\\s*,\\s*(\\w+)`, "m").exec(source);
    if (pair) [, width, height] = pair;
  }
  const size = [number(width), height ? number(height) : null];
  return size.every((value) => value >= 1 && value <= 8192) ? size : null;
}

// Resolves to true only when every item is ticked and the action is confirmed.
export function confirmChecklist({ heading, note = "", source, confirmLabel, publishing = false }) {
  return new Promise((resolve) => {
    const make = (tag, className, text) => {
      const node = document.createElement(tag);
      if (className) node.className = className;
      if (text) node.textContent = text;
      return node;
    };
    const dialog = make("dialog", "checklist-dialog");
    dialog.setAttribute("aria-labelledby", "checklist-dialog-title");
    const form = make("form", "checklist-dialog-inner");
    const title = make("h2", "", heading);
    title.id = "checklist-dialog-title";
    form.append(title);
    if (note) form.append(make("p", "checklist-dialog-note", note));

    const problems = source ? findSourceProblems(source) : [];
    if (problems.length) {
      const warning = make("section", "checklist-dialog-problems");
      warning.append(make("h3", "", "Look at these first"));
      const list = make("ul");
      for (const problem of problems) list.append(make("li", "", problem));
      warning.append(list);
      form.append(warning);
    }

    form.append(make("p", "", "Tick each item once you have checked it."));
    const boxes = (publishing ? [...ITEMS, PUBLISH_ITEM] : ITEMS).map((text) => {
      const label = make("label", "checklist-dialog-item");
      const box = make("input");
      box.type = "checkbox";
      label.append(box, make("span", "", text));
      form.append(label);
      return box;
    });

    const full = make("details", "checklist-dialog-full");
    const fullText = make("pre", "", CHECKLIST_TEXT);
    fullText.tabIndex = 0;
    const copy = make("button", "button button-secondary button-small", "Copy");
    copy.type = "button";
    copy.addEventListener("click", () => { void copyText(CHECKLIST_TEXT, copy, "Copy"); });
    full.append(make("summary", "", "Full checklist for putting a game on the web"), copy, fullText);
    form.append(full);

    const actions = make("div", "checklist-dialog-actions");
    const cancel = make("button", "button button-secondary button-small", "Go back");
    cancel.type = "button";
    const confirm = make("button", "button button-primary button-small", confirmLabel);
    confirm.type = "submit";
    confirm.disabled = true;
    actions.append(cancel, confirm);
    form.append(actions);

    const ready = () => boxes.every((box) => box.checked);
    form.addEventListener("change", () => { confirm.disabled = !ready(); });
    let confirmed = false;
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      if (!ready()) return;
      confirmed = true;
      dialog.close();
    });
    cancel.addEventListener("click", () => dialog.close());
    dialog.addEventListener("close", () => { dialog.remove(); resolve(confirmed); });
    dialog.append(form);
    document.body.append(dialog);
    dialog.showModal();
  });
}
