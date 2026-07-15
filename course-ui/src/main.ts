import { marked } from "marked";
import courseMarkdown from "../../drone-delivery-course.md?raw";
import { highlightExtension } from "./highlight";
import {
  allEpisodeIds,
  extractContent,
  flattenEpisodes,
  parseCourse,
  type Episode,
} from "./parser";
import * as progress from "./progress";
import "./style.css";

const app = document.getElementById("app")!;

marked.use(highlightExtension);
marked.setOptions({
  gfm: true,
  breaks: false,
});

let markdown = "";
let episodes: Episode[] = [];
let activeId = "";

async function loadCourse(): Promise<void> {
  markdown = courseMarkdown;
  episodes = parseCourse(markdown);
  const saved = await progress.loadProgress();
  const fromToc = readTocProgress(markdown);
  progress.applyProgress({ ...saved, ...fromToc });

  const hash = location.hash.slice(1);
  activeId = hash || episodes[0]?.id || "";
  render();
}

function readTocProgress(md: string): Record<string, boolean> {
  const lines = md.split("\n");
  let inToc = false;
  const result: Record<string, boolean> = {};

  for (const line of lines) {
    if (line.startsWith("## Оглавление")) {
      inToc = true;
      continue;
    }
    if (inToc && line.startsWith("## ")) break;
    const m = line.match(/^- \[([ x])\] \[([^\]]+)\]\(#([^)]+)\)/);
    if (m) result[m[3]] = m[1] === "x";
  }
  return result;
}

function findEpisode(id: string): Episode | undefined {
  return flattenEpisodes(episodes).find((e) => e.id === id);
}

function renderProgressRing(done: number, total: number): string {
  const pct = total ? Math.round((done / total) * 100) : 0;
  const r = 18;
  const c = 2 * Math.PI * r;
  const offset = c - (pct / 100) * c;
  return `
    <svg class="progress-ring" viewBox="0 0 44 44" aria-hidden="true">
      <circle class="progress-ring__bg" cx="22" cy="22" r="${r}" />
      <circle class="progress-ring__fg" cx="22" cy="22" r="${r}"
        stroke-dasharray="${c}" stroke-dashoffset="${offset}" />
    </svg>
    <span class="progress-ring__label">${pct}%</span>
  `;
}

function renderSidebarItem(ep: Episode, depth = 0): string {
  const done = progress.isDone(ep.id);
  const active = activeId === ep.id;
  const icon =
    ep.level === "module"
      ? "◆"
      : ep.level === "subsection"
        ? "·"
        : "○";

  let html = `
    <button
      class="nav-item ${active ? "nav-item--active" : ""} ${done ? "nav-item--done" : ""}"
      data-id="${ep.id}"
      data-depth="${depth}"
      type="button"
    >
      <span class="nav-item__check" data-toggle="${ep.id}" role="checkbox" aria-checked="${done}" tabindex="0">
        ${done ? "✓" : ""}
      </span>
      <span class="nav-item__icon">${icon}</span>
      <span class="nav-item__title">${ep.title}</span>
    </button>
  `;

  for (const child of ep.children) {
    html += renderSidebarItem(child, depth + 1);
  }
  return html;
}

function renderSidebar(): string {
  const ids = allEpisodeIds(episodes);
  const done = progress.countDone(ids);
  const groups = new Map<string, Episode[]>();

  for (const ep of episodes) {
    if (!groups.has(ep.group)) groups.set(ep.group, []);
    groups.get(ep.group)!.push(ep);
  }

  let nav = "";
  for (const [group, eps] of groups) {
    const groupIds = eps.flatMap((e) => [e.id, ...e.children.map((c) => c.id)]);
    const gDone = progress.countDone(groupIds);
    nav += `
      <div class="nav-group">
        <div class="nav-group__head">
          <span>${group}</span>
          <span class="nav-group__count">${gDone}/${groupIds.length}</span>
        </div>
        ${eps.map((e) => renderSidebarItem(e)).join("")}
      </div>
    `;
  }

  return `
    <aside class="sidebar">
      <header class="sidebar__header">
        <h1>DroneDelivery</h1>
        <p class="sidebar__sub">Курс · ${done}/${ids.length} эпизодов</p>
        <div class="sidebar__progress">${renderProgressRing(done, ids.length)}</div>
      </header>
      <nav class="sidebar__nav">${nav}</nav>
      <footer class="sidebar__footer">
        <button type="button" class="btn btn--ghost" id="btn-reset">Сбросить прогресс</button>
      </footer>
    </aside>
  `;
}

function renderContent(): string {
  const ep = findEpisode(activeId);
  if (!ep) {
    return `<article class="content"><p>Выбери эпизод слева.</p></article>`;
  }

  const content = extractContent(markdown, ep);
  const html = marked.parse(content) as string;
  const done = progress.isDone(ep.id);

  return `
    <article class="content">
      <header class="content__header">
        <div class="content__meta">${ep.group}</div>
        <h2>${ep.title}</h2>
        <label class="content__done">
          <input type="checkbox" id="content-check" ${done ? "checked" : ""} data-id="${ep.id}" />
          Отметить эпизод завершённым
        </label>
      </header>
      <div class="content__body markdown-body">${html}</div>
      <footer class="content__footer">
        <button type="button" class="btn" id="btn-prev">← Назад</button>
        <button type="button" class="btn btn--primary" id="btn-next">Далее →</button>
      </footer>
    </article>
  `;
}

function render(): void {
  app.innerHTML = `
    <div class="layout">
      ${renderSidebar()}
      <main class="main">${renderContent()}</main>
    </div>
  `;
  bindEvents();
}

function bindEvents(): void {
  app.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      const target = e.target as HTMLElement;
      if (target.closest("[data-toggle]")) return;
      const id = (btn as HTMLElement).dataset.id!;
      navigate(id);
    });
  });

  app.querySelectorAll("[data-toggle]").forEach((el) => {
    const toggle = (e: Event) => {
      e.stopPropagation();
      const id = (el as HTMLElement).dataset.toggle!;
      progress.toggle(id);
      render();
    };
    el.addEventListener("click", toggle);
    el.addEventListener("keydown", (e) => {
      if ((e as KeyboardEvent).key === " " || (e as KeyboardEvent).key === "Enter") {
        e.preventDefault();
        toggle(e);
      }
    });
  });

  document.getElementById("content-check")?.addEventListener("change", (e) => {
    const id = (e.target as HTMLInputElement).dataset.id!;
    progress.setDone(id, (e.target as HTMLInputElement).checked);
    render();
  });

  document.getElementById("btn-prev")?.addEventListener("click", () => step(-1));
  document.getElementById("btn-next")?.addEventListener("click", () => step(1));

  document.getElementById("btn-reset")?.addEventListener("click", () => {
    if (!confirm("Сбросить весь прогресс?")) return;
    for (const id of allEpisodeIds(episodes)) progress.setDone(id, false);
    render();
  });
}

function navigate(id: string): void {
  activeId = id;
  location.hash = id;
  render();
  document.querySelector(".content")?.scrollTo(0, 0);
}

function step(dir: 1 | -1): void {
  const flat = flattenEpisodes(episodes);
  const idx = flat.findIndex((e) => e.id === activeId);
  const next = flat[idx + dir];
  if (next) navigate(next.id);
}

window.addEventListener("hashchange", () => {
  const id = location.hash.slice(1);
  if (id && findEpisode(id)) {
    activeId = id;
    render();
  }
});

loadCourse().catch((err) => {
  app.innerHTML = `<pre class="error">Не удалось загрузить курс: ${err}</pre>`;
});
