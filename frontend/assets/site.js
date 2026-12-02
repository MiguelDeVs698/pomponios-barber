import { footer, home, mark, publicNav } from "./public.js";
import { panel } from "./admin.js";
import { bookingCard, bookingForm } from "./booking.js";
import { action, api, dateTime, el, form, input, link, sectionView, statuses } from "./ui.js";

const app = document.querySelector("#app");
const feedback = document.querySelector("#feedback");
const nav = document.querySelector("#nav");
const brand = document.querySelector("#brand");
const page = location.pathname;
const menu = document.querySelector("#menu");
menu.hidden = false;
menu.addEventListener("click", () => menu.setAttribute("aria-expanded", menu.getAttribute("aria-expanded") !== "true"));
nav.addEventListener("click", event => {
  if (event.target.closest("a")) menu.setAttribute("aria-expanded", "false");
});
let accountSection = "reservas";
const query = new URLSearchParams(location.search);
let refreshTimer;

function notice(text) {
  feedback.hidden = !text;
  feedback.textContent = text || "";
}

function nameAndContact(profile) {
  return [
    input("Nome completo", "name", "text", { value: profile?.name, autocomplete: "name", maxlength: 120 }),
    input("E-mail", "email", "email", { value: profile?.email, autocomplete: "email", maxlength: 254 }),
    input("WhatsApp com DDD", "phone", "tel", { value: profile?.phone, autocomplete: "tel", maxlength: 33, placeholder: "(DDD) número" })
  ];
}

function passwordInput(label = "Senha", name = "password", isNew = false) {
  return input(label, name, "password", {
    autocomplete: isNew ? "new-password" : "current-password", minlength: isNew ? 12 : 1,
    maxlength: 128
  });
}

function formBody(data) {
  return Object.fromEntries(data);
}

function access() {
  const email = input("E-mail", "email", "email", { autocomplete: "email", maxlength: 254 });
  const enter = form("Entrar", [email, passwordInput()], async data => {
    const user = await api("/api/auth/login", "POST", formBody(data));
    if (user.admin && page !== "/painel") {
      location.assign("/painel");
      return;
    }
    await render("Sessão iniciada.");
  });
  const register = form("Criar conta", [...nameAndContact(),
    passwordInput("Senha (mínimo de 12 caracteres)", "password", true)], async data => {
    await api("/api/auth/register", "POST", formBody(data));
    enter.elements.email.value = data.get("email");
    enter.elements.password.focus();
    return "Conta criada. Entre com sua senha para continuar.";
  });
  return el("div", { class: "wrap auth-shell" }, el("h1", {}, page === "/painel" ? "Acesso ao painel" : "Minha conta"),
    el("div", { class: "split" }, el("section", { class: "card" }, el("h2", {}, "Entrar"), enter),
      page !== "/painel" && el("section", { class: "card" }, el("h2", {}, "Criar conta"), register)));
}

function notifications(user) {
  const list = el("div", { class: "stack", "aria-live": "polite" });
  const counter = el("span", { class: "notification-count", hidden: true });
  const label = el("span", {}, "Notificações");
  const title = el("summary", {}, el("span", { class: "bell", "aria-hidden": "true" }), label, counter);
  const box = el("details", { class: "notifications" }, title, list);
  const base = user.admin ? "/painel" : "/conta";

  async function refresh() {
    try {
      const rows = await api("/api/notifications");
      const unread = rows.filter(item => !item.read).length;
      label.classList.toggle("visually-hidden", unread > 0);
      label.textContent = unread ? "Notificações (" + unread + " não lidas)" : "Notificações";
      counter.textContent = unread;
      counter.setAttribute("aria-hidden", "true");
      counter.hidden = !unread;
      const fingerprint = JSON.stringify(rows);
      if (list.dataset.rows === fingerprint) return;
      list.dataset.rows = fingerprint;
      list.replaceChildren(...(rows.length ? rows.map(item => {
        const message = el("p", { role: "status" });
        const mark = action("Marcar como lida", async () => {
          mark.disabled = true;
          try {
            await api("/api/notifications/" + item.id, "PATCH");
            await refresh();
          } catch (error) {
            message.textContent = error.message;
          } finally {
            mark.disabled = false;
          }
        });
        return el("article", { class: "card" },
          el("strong", {}, item.message), el("p", {}, dateTime(item.created_at)),
          el("div", { class: "actions" },
            link("Ver agendamento #" + item.booking_id, base + "?reserva=" + item.booking_id),
            item.read ? el("small", {}, "Lida") : mark), message);
      }) : [el("p", {}, "Nenhuma notificação.")]));
    } catch (error) {
      delete list.dataset.rows;
      list.replaceChildren(el("p", { class: "error" }, error.message));
    }
  }
  list.textContent = "Carregando notificações…";
  refresh();
  refreshTimer = setInterval(refresh, 30000);
  return box;
}

async function detail(user, shop) {
  const id = query.get("reserva");
  if (!id || !/^\d+$/.test(id)) return;
  try {
    const row = await api("/api/bookings/" + id);
    return el("section", { tabindex: -1, id: "detail" }, el("h2", {}, "Detalhes do agendamento"),
      bookingCard(row, { admin: user.admin, shop, saved: render }),
      el("details", {}, el("summary", {}, "Histórico de status"),
        el("ul", {}, row.history.map(change => el("li", {},
          dateTime(change.created_at) + " · " + (change.before ? statuses[change.before] + " → " : "") +
          statuses[change.after] + (change.actor_id ? " · Usuário #" + change.actor_id : ""))))));
  } catch (error) {
    return el("p", { class: "error", role: "alert" }, error.message);
  }
}

async function account(user, shop, alerts, selected) {
  const [rows, services] = await Promise.all([api("/api/bookings"), api("/servicos")]);
  const stamp = new Date();
  const upcoming = rows.filter(row => ["pendente", "confirmado"].includes(row.status) && new Date(row.starts) > stamp);
  const pendingOriginals = new Set(rows.filter(row => row.status === "pendente").map(row => row.previous_id));
  const cards = items => el("div", { class: "stack" }, items.length
    ? items.map(row => bookingCard(row, { shop, saved: render, pendingOriginals }))
    : el("p", {}, "Nenhum agendamento."));
  const profile = form("Salvar dados", nameAndContact(user), async data => {
    await api("/api/auth/me", "PUT", formBody(data));
    return "Dados atualizados.";
  });
  const change = form("Trocar senha", [passwordInput("Senha atual", "current"),
    passwordInput("Nova senha (mínimo de 12 caracteres)", "password", true)], async data => {
    await api("/api/auth/password", "PUT", formBody(data));
    await render("Senha atualizada. Entre novamente.");
  });
  const ordered = [...upcoming].reverse();
  const workspace = sectionView("Área do cliente", [
    ["reservas", "Meus horários", () => el("div", { class: "stack" },
      el("h2", {}, "Próximo atendimento"),
      ordered.length ? cards(ordered.slice(0, 1)) : el("p", { class: "empty" }, "Você ainda não tem um horário marcado."),
      ordered.length > 1 && el("h2", {}, "Outros agendamentos"),
      ordered.length > 1 && cards(ordered.slice(1)))],
    ["agendar", "Agendar horário", () => el("div", { class: "stack" }, el("h2", {}, "Novo agendamento"),
      services.length ? bookingForm({ services, shop, saved: async message => {
        history.replaceState(null, "", "/conta");
        query.delete("agendar");
        accountSection = "reservas";
        await render(message);
      } }) : el("p", {}, "Nenhum serviço disponível."))],
    ["historico", "Histórico", () => el("div", { class: "stack" }, el("h2", {}, "Histórico"),
      cards(rows.filter(row => !upcoming.includes(row))))],
    ["perfil", "Perfil", () => el("div", { class: "split" },
      el("section", { class: "card" }, el("h2", {}, "Dados pessoais"), profile),
      el("section", { class: "card" }, el("h2", {}, "Alterar senha"), change))]
  ], query.has("agendar") ? "agendar" : accountSection, id => {
    accountSection = id;
    if (id !== "agendar" && query.has("agendar")) {
      query.delete("agendar");
      history.replaceState(null, "", "/conta" + (query.size ? "?" + query : ""));
    }
  });
  const book = action("Novo agendamento", () => workspace.show("agendar", true));
  book.classList.remove("secondary");
  return el("div", { class: "wrap workspace stack" },
    el("div", { class: "workspace-top" }, el("h1", {}, "Minha conta"), el("div", { class: "actions" }, alerts, book)),
    selected, workspace.node);
}

let renderVersion = 0;
async function render(message) {
  const version = ++renderVersion;
  clearInterval(refreshTimer);
  notice(message);
  app.setAttribute("aria-busy", "true");
  app.replaceChildren(el("p", {}, "Carregando…"));
  try {
    const user = await api("/api/auth/me").catch(error => {
      if (error.status === 401) return null;
      throw error;
    });
    if (version !== renderVersion) return;
    nav.replaceChildren(...publicNav.map(([label, href]) => link(label, href)),
      link(user?.admin ? "Painel" : user ? "Minha conta" : "Entrar", user?.admin ? "/painel" : "/conta"),
      !user?.admin && link("Agendar horário", "/conta?agendar=1", { class: "button nav-cta" }) || "");
    if (user) nav.append(action("Sair", async () => {
      try {
        await api("/api/auth/logout", "POST");
        await render("Sessão encerrada.");
      } catch (error) {
        notice(error.message);
      }
    }));
    if (page !== "/" && !user) {
      document.querySelector("#footer").replaceChildren(...footer());
      app.replaceChildren(access());
      return;
    }
    if (page === "/painel" && !user.admin) {
      app.replaceChildren(el("div", { class: "wrap auth-shell" }, el("h1", {}, "Acesso exclusivo"), link("Ir para minha conta", "/conta")));
      return;
    }
    if (page === "/conta" && user.admin) {
      app.replaceChildren(el("div", { class: "wrap auth-shell" }, el("h1", {}, "Administração"), link("Abrir painel do barbeiro", "/painel")));
      return;
    }
    const shop = await api("/api/shop");
    if (version !== renderVersion) return;
    brand.replaceChildren(mark(shop), el("span", { "aria-hidden": "true" }, shop.name));
    document.querySelector("#footer").replaceChildren(...footer(shop));
    let view;
    if (page === "/") {
      view = home(shop, await api("/servicos"));
    } else {
      const selected = await detail(user, shop);
      const alerts = notifications(user);
      view = page === "/painel" ? await panel(shop, render, alerts, selected)
        : await account(user, shop, alerts, selected);
    }
    if (version === renderVersion) {
      app.replaceChildren(view);
      if (query.has("reserva")) document.querySelector("#detail")?.focus();
      if (page === "/" && location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
    }
  } catch (error) {
    if (version === renderVersion) app.replaceChildren(el("p", { class: "error", role: "alert" },
      error.message), action("Tentar novamente", () => render()));
  } finally {
    if (version === renderVersion) app.removeAttribute("aria-busy");
  }
}

render();
