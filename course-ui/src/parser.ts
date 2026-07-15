export interface Episode {
  id: string;
  title: string;
  group: string;
  level: "module" | "section" | "subsection";
  line: number;
  contentStart: number;
  contentEnd: number;
  children: Episode[];
}

const GROUP_RULES: { pattern: RegExp; group: string }[] = [
  { pattern: /^перед началом/i, group: "Часть I — Фундамент" },
  { pattern: /^модуль [01]\./i, group: "Часть I — Фундамент" },
  { pattern: /^модуль [2-7]\./i, group: "Часть II — Операционный контур" },
  { pattern: /^модуль (1[0-4]|[89])\./i, group: "Часть III — Продакшен и data" },
  { pattern: /^приложение/i, group: "Справочники" },
  { pattern: /^сквозной/i, group: "Финал" },
  { pattern: /^как двигаться/i, group: "Финал" },
];

function slugify(text: string): string {
  return text
    .toLowerCase()
    .replace(/[^\p{L}\p{N}\s-]/gu, "")
    .trim()
    .replace(/\s+/g, "-");
}

function detectGroup(title: string): string {
  for (const rule of GROUP_RULES) {
    if (rule.pattern.test(title)) return rule.group;
  }
  return "Прочее";
}

function isTrackableH2(title: string): boolean {
  if (title === "Оглавление") return false;
  return true;
}

function isTrackableH3(title: string): boolean {
  const t = title.toLowerCase();
  return (
    t.startsWith("теория") ||
    t.startsWith("пример") ||
    t.startsWith("задание") ||
    t.startsWith("чекпоинт") ||
    t.startsWith("частые ошибки")
  );
}

export function parseCourse(markdown: string): Episode[] {
  const lines = markdown.split("\n");
  const h2: Episode[] = [];
  let currentModule: Episode | null = null;

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const h2Match = line.match(/^## (.+)$/);
    const h3Match = line.match(/^### (.+)$/);

    if (h2Match) {
      const title = h2Match[1].trim();
      if (!isTrackableH2(title)) continue;

      if (currentModule) {
        currentModule.contentEnd = i;
        const lastChild = currentModule.children.at(-1);
        if (lastChild) lastChild.contentEnd = i;
      }

      const id = slugify(title);
      currentModule = {
        id,
        title,
        group: detectGroup(title),
        level: title.match(/^модуль \d+/i) ? "module" : "section",
        line: i,
        contentStart: i,
        contentEnd: lines.length,
        children: [],
      };
      h2.push(currentModule);
      continue;
    }

    if (h3Match && currentModule) {
      const title = h3Match[1].trim();
      if (!isTrackableH3(title)) continue;

      const child: Episode = {
        id: `${currentModule.id}--${slugify(title)}`,
        title,
        group: currentModule.group,
        level: "subsection",
        line: i,
        contentStart: i,
        contentEnd: lines.length,
        children: [],
      };

      if (currentModule.children.length > 0) {
        const prev = currentModule.children[currentModule.children.length - 1];
        prev.contentEnd = i;
      }

      currentModule.children.push(child);
    }
  }

  if (currentModule) {
    currentModule.contentEnd = lines.length;
    const lastChild = currentModule.children.at(-1);
    if (lastChild) lastChild.contentEnd = currentModule.contentEnd;
  }

  return h2;
}

export function extractContent(markdown: string, episode: Episode): string {
  const lines = markdown.split("\n");
  return lines.slice(episode.contentStart, episode.contentEnd).join("\n");
}

export function allEpisodeIds(episodes: Episode[]): string[] {
  const ids: string[] = [];
  for (const ep of episodes) {
    ids.push(ep.id);
    for (const child of ep.children) ids.push(child.id);
  }
  return ids;
}

export function flattenEpisodes(episodes: Episode[]): Episode[] {
  const flat: Episode[] = [];
  for (const ep of episodes) {
    flat.push(ep);
    flat.push(...ep.children);
  }
  return flat;
}
