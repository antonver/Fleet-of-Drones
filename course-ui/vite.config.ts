import fs from "node:fs";
import path from "node:path";
import { defineConfig } from "vite";

const progressFile = path.resolve(__dirname, "..", ".course-progress.json");
const courseFile = path.resolve(__dirname, "..", "drone-delivery-course.md");

function progressPlugin() {
  return {
    name: "course-progress",
    configureServer(server: import("vite").ViteDevServer) {
      server.middlewares.use("/api/progress", (req, res) => {
        if (req.method === "GET") {
          const data = fs.existsSync(progressFile)
            ? fs.readFileSync(progressFile, "utf-8")
            : "{}";
          res.setHeader("Content-Type", "application/json");
          res.end(data);
          return;
        }
        if (req.method === "POST") {
          let body = "";
          req.on("data", (chunk) => (body += chunk));
          req.on("end", () => {
            fs.writeFileSync(progressFile, body, "utf-8");
            syncTocCheckboxes(JSON.parse(body));
            res.setHeader("Content-Type", "application/json");
            res.end('{"ok":true}');
          });
          return;
        }
        res.statusCode = 405;
        res.end();
      });
    },
  };
}

/** Синхронизирует `- [ ]` / `- [x]` в оглавлении .md (только строки TOC). */
function syncTocCheckboxes(progress: Record<string, boolean>) {
  if (!fs.existsSync(courseFile)) return;

  const original = fs.readFileSync(courseFile, "utf-8");
  const lines = original.split("\n");
  let inToc = false;

  const updated = lines.map((line) => {
    if (line.startsWith("## Оглавление")) {
      inToc = true;
      return line;
    }
    if (inToc && line.startsWith("## ")) {
      inToc = false;
      return line;
    }
    if (!inToc) return line;

    const m = line.match(/^- \[[ x]\] \[([^\]]+)\]\(#([^)]+)\)/);
    if (!m) return line;

    const [, text, id] = m;
    const done = progress[id] === true;
    return `- [${done ? "x" : " "}] [${text}](#${id})`;
  });

  const next = updated.join("\n");
  if (next === original) return;
  fs.writeFileSync(courseFile, next, "utf-8");
}

export default defineConfig({
  plugins: [progressPlugin()],
  server: {
    fs: { allow: [".."] },
  },
});
