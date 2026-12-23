"use strict";

// Plays one published 3D game. Pygbag has no OpenGL support, so these games use
// the Game Studio runtime: the same sandbox, worker and Python engine.
(() => {
  const RUNTIME = "../../../site-assets/game-studio-runtime/";
  const ENGINE = "../../../engine/pyodide/314.0.7/";
  const canvas = document.querySelector("#game");
  const message = document.querySelector("#message");
  const picture = canvas.getContext("2d");
  let frame = null;
  let running = false;
  let wantsMouse = false;

  function show(text) {
    message.textContent = text;
    message.hidden = !text;
  }
  async function read(address, kind, cache = "default", tries = 3) {
    try {
      const response = await fetch(address, { cache });
      if (!response.ok) throw new Error(`${address}: HTTP ${response.status}`);
      return await response[kind]();
    } catch (error) {
      if (tries <= 1) throw error;
      await new Promise((resolve) => setTimeout(resolve, 700));
      return read(address, kind, cache, tries - 1);
    }
  }

  async function load() {
    const text = (name) => read(RUNTIME + name, "text", "no-cache");
    const engine = {};
    const addEngine = async (name) => { engine[name] = await read(ENGINE + name, "arrayBuffer"); };
    const [code, workerSource, errorFormatter, bootstrap, openglSource] = await Promise.all([
      read("./main.py", "text", "no-cache"), text("worker.mjs"), text("error-format.mjs"), text("pygame_bridge.py"), text("studio_gl.py"),
      ...["pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"].map(addEngine),
    ]);
    const { packages } = JSON.parse(new TextDecoder().decode(engine["pyodide-lock.json"]));
    const names = /^\s*(?:import|from)\s+numpy\b/m.test(code) ? ["pygame-ce", "numpy"] : ["pygame-ce"];
    await Promise.all(names.map((name) => addEngine(packages[name].file_name)));
    return { type: "start", code, workerSource, errorFormatter, bootstrap, openglSource, engine };
  }

  const program = load();
  program.catch((error) => {
    console.error(error);
    show("The game could not be loaded. Check your connection and press Restart.");
  });

  addEventListener("message", async (event) => {
    if (!frame || event.source !== frame.contentWindow || event.origin !== "null" || !event.data || typeof event.data !== "object") return;
    const data = event.data;
    if (data.type === "sandbox-ready") {
      const start = await program.catch(() => null);
      if (start) frame.contentWindow.postMessage(start, "*", Object.values(start.engine));
    } else if (data.type === "frame" && Number.isInteger(data.width) && Number.isInteger(data.height) &&
               data.width > 0 && data.height > 0 && data.width <= 1280 && data.height <= 960 &&
               data.pixels instanceof ArrayBuffer && data.pixels.byteLength === data.width * data.height * 4) {
      if (!running || canvas.width !== data.width || canvas.height !== data.height) {
        canvas.width = data.width;
        canvas.height = data.height;
        document.body.style.setProperty("--ratio", data.width / data.height);
        running = true;
        show("");
      }
      picture.putImageData(new ImageData(new Uint8ClampedArray(data.pixels), data.width, data.height), 0, 0);
    } else if (data.type === "mouse-capture" && typeof data.on === "boolean") {
      wantsMouse = data.on;
      if (wantsMouse) captureMouse();
      else if (document.pointerLockElement === canvas) document.exitPointerLock();
    } else if (data.type === "output" && typeof data.text === "string") {
      console.log(data.text);
    } else if (data.type === "python-error") {
      console.error(data.traceback);
      show(`The game stopped because of an error.\n${String(data.errorType)}: ${String(data.explanation)}`);
    } else if (data.type === "error") {
      console.error(data.text, data.technical);
      show("The game could not run in this browser. Try a current version of Chrome, Edge or Firefox.");
    } else if (data.type === "done") {
      show("The game has ended. Press Restart to play again.");
    }
  });

  // Browsers only hand over the mouse around a click, and Escape gives it back.
  function captureMouse() {
    if (wantsMouse && document.pointerLockElement !== canvas) canvas.requestPointerLock?.()?.catch?.(() => {});
  }
  const send = (input) => frame.contentWindow?.postMessage({ type: "input", input }, "*");
  for (const type of ["keydown", "keyup"]) {
    canvas.addEventListener(type, (event) => {
      if (event.ctrlKey || event.metaKey || event.altKey) return;
      if (/^(Arrow|Space|Tab|Page|Home|End)/.test(event.code)) event.preventDefault();
      send({ type, code: event.code, key: event.key, repeat: event.repeat });
    });
  }
  canvas.addEventListener("blur", () => send({ type: "blur" }));
  for (const type of ["mousemove", "mousedown", "mouseup"]) {
    canvas.addEventListener(type, (event) => {
      if (type === "mousedown") { canvas.focus(); captureMouse(); }
      const box = canvas.getBoundingClientRect();
      const place = (at, start, size, limit) => Math.max(0, Math.min(limit - 1, Math.floor((at - start) * limit / size)));
      const input = { type, x: place(event.clientX, box.left, box.width, canvas.width), y: place(event.clientY, box.top, box.height, canvas.height), button: event.button + 1 };
      if (type === "mousemove" && document.pointerLockElement === canvas) {
        input.dx = Math.round(event.movementX * canvas.width / box.width);
        input.dy = Math.round(event.movementY * canvas.height / box.height);
      }
      send(input);
    });
  }
  canvas.addEventListener("contextmenu", (event) => event.preventDefault());
  addEventListener("focus", () => canvas.focus());

  frame = document.createElement("iframe");
  frame.title = "Isolated game runner";
  frame.hidden = true;
  frame.setAttribute("sandbox", "allow-scripts");
  frame.src = `${RUNTIME}sandbox.html`;
  document.body.append(frame);
  canvas.focus();
})();
