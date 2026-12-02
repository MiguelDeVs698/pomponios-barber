const moneyFormat = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
const dateFormat = new Intl.DateTimeFormat("pt-BR", {
  dateStyle: "short", timeStyle: "short", timeZone: "America/Fortaleza"
});
const clockFormat = new Intl.DateTimeFormat("pt-BR", {
  timeStyle: "short", timeZone: "America/Fortaleza"
});

export const money = value => moneyFormat.format(Number(value));
export const dateTime = value => dateFormat.format(new Date(value));
export const clockTime = value => clockFormat.format(new Date(value));
export const statuses = {
  pendente: "Pendente", confirmado: "Confirmado", recusado: "Recusado",
  cancelado: "Cancelado", concluido: "Concluído", ausente: "Não compareceu"
};
export const weekdays = ["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira",
  "Sexta-feira", "Sábado", "Domingo"];

export function el(tag, attributes = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attributes)) {
    if (value === false || value == null) continue;
    node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...children.flat(Infinity).filter(child => child != null && child !== false));
  return node;
}

export function link(label, href, attrs = {}) {
  return el("a", { href, ...attrs }, label);
}

export function button(label, attrs = {}) {
  return el("button", { type: "button", ...attrs }, label);
}

export function action(label, callback) {
  const control = button(label, { class: "secondary" });
  control.addEventListener("click", callback);
  return control;
}

export function input(label, name, type = "text", attrs = {}) {
  return el("label", { class: type === "checkbox" ? "check" : "" },
    type === "checkbox" ? [el("input", { name, type, ...attrs }), label]
      : [label, el("input", { name, type, required: true, ...attrs })]);
}

export function select(label, name, options) {
  return el("label", {}, label, el("select", { name, required: true },
    options.map(([value, caption]) => el("option", { value }, caption))));
}

export function form(label, fields, handler) {
  const message = el("p", { class: "form-message", role: "status" });
  const submit = button(label, { type: "submit" });
  const container = el("form", {}, fields, submit, message);
  container.addEventListener("submit", async event => {
    event.preventDefault();
    submit.disabled = true;
    message.classList.remove("error");
    message.textContent = "Processando…";
    try {
      message.textContent = await handler(new FormData(container), container) || "";
    } catch (error) {
      message.textContent = error.message;
      message.classList.add("error");
    } finally {
      submit.disabled = false;
    }
  });
  return container;
}

export async function api(path, method = "GET", body) {
  let response;
  try {
    response = await fetch(path, { method, credentials: "same-origin",
      headers: method === "GET" ? {} : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body) });
  } catch {
    throw new Error("Falha de conexão. Confira sua internet e tente novamente.");
  }
  if (response.status === 204) return;
  const payload = await response.json().catch(() => null);
  if (!response.ok) {
    const error = new Error(payload?.fields?.length === 1 && payload.fields[0] === "phone"
      ? "Informe o DDD e o número do WhatsApp, com ou sem +55."
      : payload?.detail || "A operação não pôde ser concluída.");
    error.status = response.status;
    throw error;
  }
  return payload;
}

export function sectionView(label, views, initial, onSelect, { compact = false } = {}) {
  const content = el("section", { class: "section-content", tabindex: -1, "aria-label": label });
  const navigation = el("nav", { class: "section-nav", "aria-label": label });
  const picker = compact ? select("Seção do painel", "section", views.map(([key, title]) => [key, title])) : null;
  picker?.classList.add("section-picker");
  const selection = picker?.querySelector("select");
  selection?.addEventListener("change", () => show(selection.value));
  const mounted = new Map();
  const buttons = new Map();
  let active;
  function show(id, focus = false) {
    const view = views.find(([key]) => key === id);
    if (!view) return;
    if (active !== id) {
      active = id;
      if (selection) selection.value = id;
      for (const [key, control] of buttons) control.setAttribute("aria-pressed", key === id);
      if (!mounted.has(id)) mounted.set(id, view[2]());
      content.replaceChildren(mounted.get(id));
      onSelect(id);
    }
    if (focus) content.focus({ preventScroll: true });
  }
  for (const [id, caption] of views) {
    const control = button(caption, { class: "secondary" });
    control.addEventListener("click", () => show(id));
    buttons.set(id, control);
    navigation.append(control);
  }
  show(initial);
  return { node: el("div", { class: "section-layout" }, navigation, picker, content), show };
}

export function plusDays(day, count) {
  const date = new Date(day + "T12:00:00Z");
  date.setUTCDate(date.getUTCDate() + count);
  return date.toISOString().slice(0, 10);
}
