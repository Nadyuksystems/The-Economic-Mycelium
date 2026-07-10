import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { existsSync } from "node:fs";
import { extname, join, normalize, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { stripTypeScriptTypes } from "node:module";

const root = fileURLToPath(new URL(".", import.meta.url));
const port = Number(process.env.PORT ?? 5173);

const mimeTypes = new Map([
  [".html", "text/html; charset=utf-8"],
  [".css", "text/css; charset=utf-8"],
  [".js", "text/javascript; charset=utf-8"],
  [".mjs", "text/javascript; charset=utf-8"],
  [".ts", "text/javascript; charset=utf-8"],
  [".json", "application/json; charset=utf-8"],
  [".svg", "image/svg+xml; charset=utf-8"]
]);

function resolveRequestPath(url) {
  const parsed = new URL(url, `http://localhost:${port}`);
  const pathname = parsed.pathname === "/" ? "/index.html" : parsed.pathname;
  const decoded = decodeURIComponent(pathname);
  const fullPath = resolve(join(root, normalize(decoded)));

  if (!fullPath.startsWith(root)) {
    return null;
  }

  return fullPath;
}

const server = createServer(async (request, response) => {
  const fullPath = resolveRequestPath(request.url ?? "/");

  if (!fullPath || !existsSync(fullPath)) {
    response.writeHead(fullPath ? 404 : 403, {
      "content-type": "text/plain; charset=utf-8"
    });
    response.end(fullPath ? "Not found" : "Forbidden");
    return;
  }

  try {
    const extension = extname(fullPath);
    const contentType = mimeTypes.get(extension) ?? "application/octet-stream";
    const source = await readFile(fullPath, "utf8");

    response.writeHead(200, {
      "content-type": contentType,
      "cache-control": "no-store"
    });

    if (extension === ".ts") {
      response.end(stripTypeScriptTypes(source, { mode: "strip" }));
      return;
    }

    response.end(source);
  } catch (error) {
    response.writeHead(500, {
      "content-type": "text/plain; charset=utf-8"
    });
    response.end(error instanceof Error ? error.message : "Server error");
  }
});

server.listen(port, () => {
  console.log(`Economic Mycelium V0 running at http://localhost:${port}`);
});
