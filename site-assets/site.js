/* Shared, dependency-free interactions for the assembled static site. */
document.documentElement.classList.add("js");

const menuButton = document.querySelector(".menu-toggle");
const navigation = document.querySelector("#site-nav");
if (menuButton && navigation) {
  function setMenu(open) {
    menuButton.setAttribute("aria-expanded", String(open));
    navigation.classList.toggle("is-open", open);
  }
  menuButton.addEventListener("click", () => setMenu(menuButton.getAttribute("aria-expanded") !== "true"));
  navigation.addEventListener("click", (event) => {
    if (event.target.closest("a")) setMenu(false);
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && menuButton.getAttribute("aria-expanded") === "true") {
      setMenu(false);
      menuButton.focus();
    }
  });
}

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function thumbBgUrl(src) {
  return src ? `url("${String(src).replace(/["\\]/g, "\\$&")}")` : "";
}

function createGameCard(game) {
  const card = element("article", "game-card");
  const coverLink = element("a", "cover-link game-thumb");
  coverLink.href = game.page_url;
  coverLink.setAttribute("aria-label", `View ${game.title}`);
  const initialThumb = game.thumbnail || "./site-assets/game-placeholder.svg";
  const cover = element("img", "game-cover");
  const coverBg = element("span", "game-thumb-bg");
  coverBg.setAttribute("aria-hidden", "true");
  cover.src = initialThumb;
  coverBg.style.backgroundImage = thumbBgUrl(initialThumb);
  cover.alt = game.thumbnail_alt || "";
  cover.loading = "lazy";
  cover.addEventListener("error", () => {
    cover.src = "./site-assets/game-placeholder.svg";
    cover.alt = "";
    coverBg.style.backgroundImage = thumbBgUrl(cover.src);
  }, { once: true });
  coverLink.append(cover, coverBg);

  const info = element("div", "game-info");
  const meta = element("div", "game-meta");
  meta.append(element("span", "", game.category));
  if (game.featured) meta.append(element("span", "", "Featured ✦"));
  const title = element("h3", "game-title");
  if (document.body.dataset.page === "games") {
    const titleLink = element("a", "game-title-link", game.title);
    titleLink.href = game.page_url;
    title.append(titleLink);
  } else {
    title.textContent = game.title;
  }
  const description = element("p", "game-description", game.description);
  const creator = typeof game.creator === "string" ? game.creator.trim() : "";
  const link = element("a", "text-link", "Play game ");
  link.href = game.page_url;
  const arrow = element("span", "", "↗");
  arrow.setAttribute("aria-hidden", "true");
  link.append(arrow);
  info.append(meta, title, description);
  const footer = element("div", "game-card-footer");
  footer.append(link);
  if (creator) footer.append(element("p", "game-creator", `Created by ${creator}`));
  info.append(footer);
  card.append(coverLink, info);
  return card;
}

async function loadGames() {
  const response = await fetch("./games.json", { cache: "no-cache" });
  if (!response.ok) throw new Error(`Game list request failed (${response.status})`);
  const games = await response.json();
  if (!Array.isArray(games)) throw new Error("Game list has an invalid format");
  return games;
}

function renderCards(grid, games, status, emptyMessage) {
  grid.replaceChildren(...games.map(createGameCard));
  status.hidden = games.length > 0;
  status.textContent = games.length ? "" : emptyMessage;
}

function initHome(games) {
  const featured = games.filter((game) => game.featured);
  renderCards(document.querySelector("#featured-grid"), featured, document.querySelector("#featured-status"), "Featured games are coming soon. Explore the library in the meantime.");
  const hasExplicitExplore = games.some((game) => typeof game.explore === "boolean");
  const exploreGames = hasExplicitExplore
    ? games.filter((game) => game.explore)
    : games.filter((game) => !game.featured).slice(0, 8);
  renderCards(document.querySelector("#discover-grid"), exploreGames.length ? exploreGames : games.slice(0, 8), document.querySelector("#discover-status"), "Games are coming soon. Check back for new adventures.");
}

function initLibrary(games) {
  const search = document.querySelector("#game-search");
  const category = document.querySelector("#game-category");
  const categoryTabs = document.querySelector("#category-tabs");
  const grid = document.querySelector("#library-grid");
  const message = document.querySelector("#library-message");
  const count = document.querySelector("#library-count");
  const categories = [...new Set(games.map((game) => game.category))].sort((a, b) => a.localeCompare(b));
  categories.forEach((name) => {
    const option = element("option", "", name);
    option.value = name;
    category.append(option);
  });

  const tabButtons = [];
  if (categoryTabs) {
    const entries = [{ value: "", label: "All" }, ...categories.map((name) => ({ value: name, label: name }))];
    categoryTabs.replaceChildren(...entries.map(({ value, label }) => {
      const tab = element("button", "category-tab", label);
      tab.type = "button";
      tab.setAttribute("role", "tab");
      tab.setAttribute("aria-selected", String(category.value === value));
      tab.classList.toggle("is-active", category.value === value);
      tab.addEventListener("click", () => {
        category.value = value;
        update();
      });
      tabButtons.push({ tab, value });
      return tab;
    }));
  }

  function syncCategoryTabs() {
    for (const { tab, value } of tabButtons) {
      const active = category.value === value;
      tab.classList.toggle("is-active", active);
      tab.setAttribute("aria-selected", String(active));
    }
  }

  function update() {
    syncCategoryTabs();
    const query = search.value.trim().toLocaleLowerCase();
    const matches = games.filter((game) => {
      const searchable = [game.title, game.description, game.category, game.creator].join(" ").toLocaleLowerCase();
      return (!category.value || game.category === category.value) && searchable.includes(query);
    });
    grid.replaceChildren(...matches.map(createGameCard));
    count.textContent = `${matches.length} ${matches.length === 1 ? "game" : "games"}`;
    message.hidden = matches.length > 0;
    message.textContent = games.length ? "No games match those filters. Try another search or category." : "There are no games in the arcade yet. Check back soon!";
  }
  search.addEventListener("input", update);
  category.addEventListener("change", update);
  update();
}

function initPlay(games) {
  const gameId = new URLSearchParams(window.location.search).get("game");
  const game = games.find((entry) => entry.id === gameId);
  const status = document.querySelector("#play-status");
  if (!game) {
    status.textContent = "We couldn't find that game in the arcade. Return to Games to explore what's available.";
    return;
  }

  document.title = `${game.title} — Copper Cloud`;
  document.querySelector("#play-title").textContent = game.title;
  document.querySelector("#play-category").textContent = `${game.category} / THE ARCADE`;
  const creator = typeof game.creator === "string" ? game.creator.trim() : "";
  document.querySelector("#play-creator").textContent = creator;
  document.querySelector("#play-creator-line").hidden = !creator;
  document.querySelector("#play-description").textContent = game.description;
  document.querySelector("#play-controls").replaceChildren(...game.controls.map((control) => element("li", "", control)));
  document.querySelector("#direct-game-link").href = game.url;

  const frame = document.querySelector("#game-frame");
  frame.title = `${game.title} game`;
  frame.style.aspectRatio = `${game.aspect_ratio[0]} / ${game.aspect_ratio[1]}`;
  frame.src = game.url;
  document.querySelector("#restart-game").addEventListener("click", () => {
    frame.src = game.url;
    const actionStatus = document.querySelector("#game-action-status");
    actionStatus.hidden = false;
    actionStatus.textContent = "Game restarted. Click inside the game to play.";
  });
  const fullscreen = document.querySelector("#fullscreen-game");
  if (!document.fullscreenEnabled || !frame.requestFullscreen) {
    fullscreen.hidden = true;
  } else {
    fullscreen.addEventListener("click", async () => {
      try {
        await frame.requestFullscreen();
        frame.focus();
      } catch (error) {
        const actionStatus = document.querySelector("#game-action-status");
        actionStatus.hidden = false;
        actionStatus.textContent = "Fullscreen could not be opened. You can still play in the game window.";
        console.error("Could not open fullscreen:", error);
      }
    });
  }
  const recommendations = games.filter((entry) => entry.id !== game.id).slice(0, 4);
  renderCards(document.querySelector("#recommendations"), recommendations, document.querySelector("#recommendations-status"), "More games are on their way. Explore the library for the latest additions.");
  status.hidden = true;
  document.querySelector("#play-content").hidden = false;
}

function initCreate() {
  const guideTab = document.querySelector("#tab-guide");
  const studioTab = document.querySelector("#tab-studio");
  const guidePanel = document.querySelector("#panel-guide");
  const studioPanel = document.querySelector("#panel-studio");
  if (!guideTab || !studioTab || !guidePanel || !studioPanel) return;

  const tabs = [
    { key: "guide", tab: guideTab, panel: guidePanel },
    { key: "studio", tab: studioTab, panel: studioPanel },
  ];

  function selectTab(key, { updateHistory = true, focusTab = false } = {}) {
    const activeKey = key === "studio" ? "studio" : "guide";
    for (const item of tabs) {
      const selected = item.key === activeKey;
      item.tab.classList.toggle("is-active", selected);
      item.tab.setAttribute("aria-selected", String(selected));
      item.tab.tabIndex = selected ? 0 : -1;
      item.panel.hidden = !selected;
    }
    if (updateHistory && typeof history?.replaceState === "function") {
      const nextUrl = new URL(window.location.href);
      nextUrl.hash = activeKey === "studio" ? "#studio" : "";
      history.replaceState(null, "", `${nextUrl.pathname}${nextUrl.search}${nextUrl.hash}`);
    }
    if (focusTab) {
      const target = tabs.find((item) => item.key === activeKey)?.tab;
      target?.focus();
    }
  }

  function initialKey() {
    const params = new URLSearchParams(window.location.search);
    if (window.location.hash === "#studio" || params.has("project") || params.has("edit") || params.has("new")) {
      return "studio";
    }
    return "guide";
  }

  for (let i = 0; i < tabs.length; i += 1) {
    const item = tabs[i];
    item.tab.addEventListener("click", () => selectTab(item.key));
    item.tab.addEventListener("keydown", (event) => {
      let nextIndex = -1;
      if (event.key === "ArrowRight") nextIndex = (i + 1) % tabs.length;
      else if (event.key === "ArrowLeft") nextIndex = (i - 1 + tabs.length) % tabs.length;
      else if (event.key === "Home") nextIndex = 0;
      else if (event.key === "End") nextIndex = tabs.length - 1;
      if (nextIndex !== -1) {
        event.preventDefault();
        selectTab(tabs[nextIndex].key, { focusTab: true });
      }
    });
  }

  const openFromGuide = document.querySelector("#open-studio-from-guide");
  if (openFromGuide) {
    openFromGuide.addEventListener("click", () => {
      selectTab("studio", { focusTab: true });
      const reduced = window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches;
      const target = document.querySelector(".create-eyebrow-row");
      if (target && typeof target.scrollIntoView === "function") {
        target.scrollIntoView({ behavior: reduced ? "instant" : "smooth", block: "start" });
      } else {
        window.scrollTo?.({ top: 0, behavior: reduced ? "instant" : "smooth" });
      }
    });
  }

  window.addEventListener?.("hashchange", () => {
    selectTab(window.location.hash === "#studio" ? "studio" : "guide", { updateHistory: false });
  });

  selectTab(initialKey(), { updateHistory: false });
}

const page = document.body.dataset.page;
if (page === "create") initCreate();
if (["home", "games", "play"].includes(page)) {
  loadGames().then((games) => {
    if (page === "home") initHome(games);
    if (page === "games") initLibrary(games);
    if (page === "play") initPlay(games);
  }).catch((error) => {
    console.error("Could not load Copper Cloud games:", error);
    if (page === "home") {
      for (const selector of ["#featured-status", "#discover-status"]) {
        document.querySelector(selector).textContent = "The game list could not be loaded. Please try again later.";
      }
    } else if (page === "games") {
      document.querySelector("#library-count").textContent = "Games unavailable";
      const message = document.querySelector("#library-message");
      message.hidden = false;
      message.textContent = "The game list could not be loaded. Please try again later.";
    } else {
      document.querySelector("#play-status").textContent = "The game list could not be loaded. Please try again later.";
    }
  });
}

// Temporary shared under-construction notice (UI-001).
// Remove this block and .site-construction-notice in site-assets/styles.css to retire it globally.
if (page !== "submission-review") {
  const footer = document.querySelector(".site-footer");
  const noticeHost = footer?.parentNode || document.body;
  if (noticeHost && typeof noticeHost.append === "function") {
    const notice = element("p", "site-construction-notice", "Page under construction — pardon our bugs while we keep building Copper Cloud.");
    notice.setAttribute("role", "note");
    if (footer?.parentNode) noticeHost.insertBefore(notice, footer);
    else noticeHost.append(notice);
  }
}
