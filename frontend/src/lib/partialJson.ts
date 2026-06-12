/**
 * Best-effort parse of a truncated JSON stream so feedback fields can render
 * while the model is still generating. Returns null until the prefix is repairable.
 */
export function tryPartialJson<T = unknown>(raw: string): T | null {
  const trimmed = raw.trim();
  if (!trimmed) return null;
  try {
    return JSON.parse(trimmed) as T;
  } catch {
    /* fall through to repair */
  }

  let inString = false;
  let escape = false;
  const stack: string[] = [];
  for (const ch of trimmed) {
    if (escape) {
      escape = false;
      continue;
    }
    if (ch === "\\") {
      if (inString) escape = true;
      continue;
    }
    if (ch === '"') {
      inString = !inString;
      continue;
    }
    if (inString) continue;
    if (ch === "{" || ch === "[") stack.push(ch);
    else if (ch === "}" || ch === "]") stack.pop();
  }

  let repaired = trimmed;
  if (escape) repaired = repaired.slice(0, -1); // drop dangling backslash
  if (inString) repaired += '"';
  // drop a dangling "key": or trailing comma before closing
  repaired = repaired.replace(/,\s*$/, "");
  repaired = repaired.replace(/"(?:[^"\\]|\\.)*"\s*:\s*$/, "");
  repaired = repaired.replace(/,\s*$/, "");
  for (let i = stack.length - 1; i >= 0; i--) {
    repaired += stack[i] === "{" ? "}" : "]";
  }
  try {
    return JSON.parse(repaired) as T;
  } catch {
    return null;
  }
}
