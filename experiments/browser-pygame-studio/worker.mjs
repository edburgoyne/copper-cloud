// This worker runs inside the opaque-origin iframe and is destroyed on Stop.
const started = performance.now();
const send = (type, text) => postMessage({ type, text: String(text), elapsed: Math.round(performance.now() - started) });
function policyWarning(event) {
  const directive = String(event.effectiveDirective || event.violatedDirective || "security policy");
  let destination = "";
  try {
    const url = new URL(event.blockedURI);
    if (url.protocol === "http:" || url.protocol === "https:") destination = ` to ${url.origin}`;
  } catch { /* A blocked value can be "eval", "inline", or another non-URL. */ }
  if (directive.startsWith("connect-src")) {
    return `Network request${destination} was blocked. Games in the studio cannot use the network. Remove other requests or include the data in your code.`;
  }
  if (directive.startsWith("script-src")) {
    return `A script or dynamic-code operation${destination} was blocked by the browser's security policy. Check which scripts and operations the sandbox allows.`;
  }
  if (directive.startsWith("worker-src")) {
    return "Starting another worker was blocked by the browser's security policy.";
  }
  return `A resource or operation${destination} was blocked by the browser's security policy (${directive}).`;
}
addEventListener("securitypolicyviolation", (event) => send("warning", policyWarning(event)));
const pendingInput = [];
const MAX_PENDING_INPUT = 128;
let lastFrame = 0;
globalThis.studio_capture_mouse = (on) => postMessage({ type: "mouse-capture", on: Boolean(on) });
setInterval(() => postMessage({ type: "heartbeat" }), 1000);
globalThis.studio_take_input = () => {
  const input = pendingInput.splice(0);
  return JSON.stringify(input);
};
globalThis.studio_should_render = () => performance.now() - lastFrame >= 1000 / 30;
globalThis.studio_present = (width, height, pythonBytes) => {
  const now = performance.now();
  if (now - lastFrame < 1000 / 30) return;
  lastFrame = now;
  let view;
  try {
    view = pythonBytes.getBuffer("u8");
    const pixels = new Uint8ClampedArray(view.data);
    postMessage({ type: "frame", width, height, pixels: pixels.buffer }, [pixels.buffer]);
  } finally {
    if (view) view.release();
  }
};

// 3D games draw into an offscreen WebGL canvas. Finished pictures leave through
// the same RGBA frame message as 2D games, so the page trusts nothing new.
let glCanvas = null;
let gl = null;
globalThis.studio_gl_create = (width, height) => {
  if (typeof OffscreenCanvas === "undefined") return undefined;
  glCanvas = new OffscreenCanvas(width, height);
  gl = glCanvas.getContext("webgl2", { alpha: false, antialias: true, depth: true, stencil: true, preserveDrawingBuffer: true });
  return gl || undefined;
};
globalThis.studio_gl_present = () => {
  const now = performance.now();
  if (!gl || now - lastFrame < 1000 / 30) return;
  lastFrame = now;
  const { width, height } = glCanvas;
  const row = width * 4;
  const raw = new Uint8Array(row * height);
  const target = gl.getParameter(gl.READ_FRAMEBUFFER_BINDING);
  gl.bindFramebuffer(gl.READ_FRAMEBUFFER, null);
  gl.readPixels(0, 0, width, height, gl.RGBA, gl.UNSIGNED_BYTE, raw);
  gl.bindFramebuffer(gl.READ_FRAMEBUFFER, target);
  // OpenGL counts rows from the bottom and images count from the top.
  const pixels = new Uint8ClampedArray(raw.length);
  for (let y = 0; y < height; y += 1) pixels.set(raw.subarray(y * row, (y + 1) * row), (height - 1 - y) * row);
  postMessage({ type: "frame", width, height, pixels: pixels.buffer }, [pixels.buffer]);
};

// The Python engine arrives as data from the page. Pyodide still asks for its
// files by address, so answer those requests from memory. Nothing is sent out.
const ENGINE_ADDRESS = "https://engine.invalid/";
const moduleUrl = (bytes) => `data:text/javascript;charset=utf-8,${encodeURIComponent(new TextDecoder().decode(bytes))}`;
function serveEngineFiles(engine) {
  const networkFetch = globalThis.fetch;
  globalThis.fetch = async (request, options) => {
    const address = String(request?.url ?? request);
    if (!address.startsWith(ENGINE_ADDRESS)) return networkFetch(request, options);
    const bytes = engine[address.slice(ENGINE_ADDRESS.length)];
    if (!bytes) return new Response("", { status: 404 });
    const type = address.endsWith(".wasm") ? "application/wasm" : "application/octet-stream";
    return new Response(bytes, { headers: { "Content-Type": type } });
  };
}

let startedProgram = false;
addEventListener("message", async (event) => {
  const message = event.data;
  if (!message || typeof message !== "object") return;
  if (message.type === "input") {
    const input = message.input;
    if (!input || typeof input !== "object" || typeof input.type !== "string") return;
    if (input.type === "blur") {
      pendingInput.length = 0;
      pendingInput.push({ type: "blur" });
    } else if (pendingInput.length < MAX_PENDING_INPUT) {
      pendingInput.push(input);
    } else if (input.type === "keyup" || input.type === "mouseup") {
      // Clear held input first so overflow cannot leave a key or button stuck.
      pendingInput.length = 0;
      pendingInput.push({ type: "blur" }, input);
    }
    return;
  }
  if (message.type !== "start" || startedProgram) return;
  startedProgram = true;
  const engine = message.engine;
  serveEngineFiles(engine);
  try {
    send("status", "Loading the Python runtime…");
    const { loadPyodide } = await import(moduleUrl(engine["pyodide.mjs"]));
    const { default: createPyodideModule } = await import(moduleUrl(engine["pyodide.asm.mjs"]));
    const pyodide = await loadPyodide({
      createPyodideModule,
      indexURL: ENGINE_ADDRESS,
      packageBaseUrl: ENGINE_ADDRESS,
      stdout: (text) => send("output", text + "\n"),
      stderr: (text) => send("output", text + "\n"),
    });
    send("status", "Loading pygame-ce…");
    await pyodide.loadPackage("pygame-ce");
    if (/^\s*(?:import|from)\s+numpy\b/m.test(message.code)) {
      send("status", "Loading NumPy…");
      await pyodide.loadPackage("numpy");
    }
    pyodide.runPython(message.bootstrap);
    if (/\bOPENGL\b|\bOpenGL\b/.test(message.code)) {
      send("status", "Loading 3D support…");
      pyodide.globals.set("__studio_gl_source", message.openglSource);
      pyodide.runPython("studio_install_opengl(__studio_gl_source)");
    }
    pyodide.globals.set("__studio_source", message.code);
    send("status", "Running program. Click the preview to use the keyboard.");
    await pyodide.runPythonAsync("await studio_execute(__studio_source)");
    send("done", "Program finished.");
  } catch (error) {
    // Keep Python's traceback distinct from JavaScript/WebAssembly diagnostics.
    const detail = String(error?.message ?? error);
    if (/\b(?:SecurityError|NotAllowedError|PermissionError)\b|content security policy|permission denied/i.test(detail)) {
      send("warning", "Access was denied by a browser or runtime restriction. Check the error below and use only supported files, permissions, and network destinations.");
    }
    if (/PythonError|Traceback \(most recent call last\)|File ["']main\.py["']/.test(detail)) {
      try {
        const formatted = globalThis.studio_format_python_error(error, message.code);
        postMessage({ type: "python-error", ...formatted });
      } catch (formatError) {
        send("error", `Python error could not be formatted: ${String(formatError?.message ?? formatError)}`);
      }
    } else {
      postMessage({ type: "error", text: detail.slice(0, 8192), technical: String(error?.stack ?? error).slice(0, 24000) });
    }
  }
});
