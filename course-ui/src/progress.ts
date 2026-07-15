const STORAGE_KEY = "drone-course-progress-fallback";

let cache: Record<string, boolean> = {};
let saveTimer: ReturnType<typeof setTimeout> | null = null;
let mutePersist = false;

export async function loadProgress(): Promise<Record<string, boolean>> {
  try {
    const res = await fetch("/api/progress");
    if (res.ok) {
      mutePersist = true;
      cache = await res.json();
      mutePersist = false;
      localStorage.setItem(STORAGE_KEY, JSON.stringify(cache));
      return { ...cache };
    }
  } catch {
    /* dev server not running — fallback */
  }

  const raw = localStorage.getItem(STORAGE_KEY);
  mutePersist = true;
  cache = raw ? JSON.parse(raw) : {};
  mutePersist = false;
  return { ...cache };
}

export function applyProgress(data: Record<string, boolean>): void {
  mutePersist = true;
  cache = { ...data };
  mutePersist = false;
}

export function isDone(id: string): boolean {
  return cache[id] === true;
}

export function setDone(id: string, done: boolean): void {
  if (done) cache[id] = true;
  else delete cache[id];
  scheduleSave();
}

export function toggle(id: string): boolean {
  const next = !isDone(id);
  setDone(id, next);
  return next;
}

function scheduleSave(): void {
  if (mutePersist) return;
  if (saveTimer) clearTimeout(saveTimer);
  saveTimer = setTimeout(persist, 300);
}

async function persist(): Promise<void> {
  const payload = JSON.stringify(cache, null, 2);
  localStorage.setItem(STORAGE_KEY, payload);

  try {
    await fetch("/api/progress", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: payload,
    });
  } catch {
    /* offline / static preview */
  }
}

export function countDone(ids: string[]): number {
  return ids.filter((id) => isDone(id)).length;
}
