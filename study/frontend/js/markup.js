// A small text format for exam questions and answers (no library):
//   blank line → new paragraph, single newline → line break
//   "- item" lines → bullet list, "1. item" lines → numbered list
//   ```fenced``` → code block, `code` → inline code, **bold**
//   x^{...} → superscript, x_{...} → subscript (math is written in Unicode: Θ, ≤, log₂ n, n²)

const FENCE = /^```/;
const BULLET = /^\s*[-*] (.*)$/;
const NUMBERED = /^\s*\d+[.)] (.*)$/;

function escapeHtml(text) {
  return text.replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]);
}

/** Inline markup on one line. Code spans are set aside first, so their content is left as typed, also inside bold. */
function renderInline(text) {
  const codes = [];
  const marked = text.replace(/\u0000/g, "").replace(/`([^`]+)`/g, (_, code) => `\u0000${codes.push(code) - 1}\u0000`);
  return escapeHtml(marked)
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    // Subscripts first, so one inside an exponent works: n^{log_{3/2} 1}.
    .replace(/_\{([^{}]+)\}/g, "<sub>$1</sub>")
    .replace(/\^\{([^{}]+)\}/g, "<sup>$1</sup>")
    .replace(/\u0000(\d+)\u0000/g, (_, index) => `<code>${escapeHtml(codes[Number(index)])}</code>`);
}

/** Render the text format to HTML. The input is escaped, so it is safe to assign to innerHTML. */
export function renderMarkup(source) {
  const lines = String(source ?? "").replace(/\r\n?/g, "\n").split("\n");
  const html = [];
  let paragraph = [];
  let list = null; // {tag, items}

  const flushParagraph = () => {
    if (paragraph.length) html.push(`<p>${paragraph.map(renderInline).join("<br>")}</p>`);
    paragraph = [];
  };
  const flushList = () => {
    if (list) html.push(`<${list.tag}>${list.items.map((item) => `<li>${renderInline(item)}</li>`).join("")}</${list.tag}>`);
    list = null;
  };

  for (let index = 0; index < lines.length; index++) {
    const line = lines[index];
    if (FENCE.test(line.trim())) {
      flushParagraph();
      flushList();
      const code = [];
      for (index++; index < lines.length && !FENCE.test(lines[index].trim()); index++) code.push(lines[index]);
      html.push(`<pre><code>${escapeHtml(code.join("\n"))}</code></pre>`);
      continue;
    }
    if (!line.trim()) {
      flushParagraph();
      flushList();
      continue;
    }
    const bullet = line.match(BULLET);
    const numbered = bullet ? null : line.match(NUMBERED);
    if (bullet || numbered) {
      flushParagraph();
      const tag = bullet ? "ul" : "ol";
      if (list?.tag !== tag) {
        flushList();
        list = { tag, items: [] };
      }
      list.items.push((bullet ?? numbered)[1]);
      continue;
    }
    flushList();
    paragraph.push(line);
  }
  flushParagraph();
  flushList();
  return html.join("");
}
