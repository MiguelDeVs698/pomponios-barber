import { icon } from "./icons.js";
import { footer, home, mark, publicNav } from "./public.js";
import { panel } from "./admin.js";
import { bookingCard, bookingForm } from "./booking.js";
import { action, api, dateTime, el, button, emptyState, form, input, link, sectionView, select, statuses } from "./ui.js";

const app = document.querySelector("#app");
const feedback = document.querySelector("#feedback");
const nav = document.querySelector("#nav");
const brand = document.querySelector("#brand");
const page = location.pathname;
const menu = document.querySelector("#menu");
menu.hidden = false;
menu.replaceChildren(icon("menu"), "Menu");
document.querySelector(".top").addEventListener("keydown", event => {
  if (event.key === "Escape" && menu.getAttribute("aria-expanded") === "true") {
    menu.setAttribute("aria-expanded", "false");
    menu.focus();
  }
});
menu.addEventListener("click", () => menu.setAttribute("aria-expanded", menu.getAttribute("aria-expanded") !== "true"));
nav.addEventListener("click", event => {
  if (event.target.closest("a")) menu.setAttribute("aria-expanded", "false");
});
function highlightNavigation() {
  const current = page + (page === "/" ? location.hash : "");
  for (const item of nav.querySelectorAll("a")) {
    if (item.getAttribute("href") === current) item.setAttribute("aria-current", location.hash ? "location" : "page");
    else item.removeAttribute("aria-current");
  }
}
window.addEventListener("hashchange", highlightNavigation);
let accountSection = "reservas";
const query = new URLSearchParams(location.search);
let refreshTimer;
// Link de redefinição: o token chega após o "#" e sai da barra de endereço e do histórico logo na leitura.
let resetToken;
function readResetToken() {
  const token = page === "/conta" && (location.hash.match(/^#redefinir=([A-Za-z0-9_-]{43})$/) || [])[1];
  if (!token) return false;
  resetToken = token;
  history.replaceState(null, "", location.pathname + location.search);
  return true;
}
readResetToken();
// Com /conta já aberta, colar o link só muda o "#" e a página não recarrega.
window.addEventListener("hashchange", () => { if (readResetToken()) render(); });

function notice(text) {
  feedback.hidden = !text;
  feedback.textContent = text || "";
}

function formatBrazilianPhone(value) {
  if (!/^\+?[\d ().-]+$/.test(value.trim())) return value;
  const digits = value.replace(/\D/g, "");
  const withCountry = digits.startsWith("55") &&
    (value.trim().startsWith("+") || [12, 13].includes(digits.length));
  if (value.trim().startsWith("+") && !withCountry) return value;
  const local = withCountry ? digits.slice(2) : digits;
  if (![10, 11].includes(local.length)) return value;
  return (withCountry ? "+55 " : "") + "(" + local.slice(0, 2) + ") " +
    local.slice(2, -4) + "-" + local.slice(-4);
}

function nameAndContact(profile) {
  const phone = input("WhatsApp com DDD", "phone", "tel", {
    value: formatBrazilianPhone(profile?.phone || ""), autocomplete: "tel", inputmode: "tel",
    maxlength: 33, placeholder: "(DDD) número"
  });
  const control = phone.querySelector("input");
  control.addEventListener("blur", () => { control.value = formatBrazilianPhone(control.value); });
  return [
    input("Nome completo", "name", "text", { value: profile?.name, autocomplete: "name", maxlength: 120 }),
    input("E-mail", "email", "email", { value: profile?.email, autocomplete: "email", maxlength: 254 }),
    phone
  ];
}

function passwordInput(label = "Senha", name = "password", isNew = false) {
  const field = input(label, name, "password", {
    autocomplete: isNew ? "new-password" : "current-password", minlength: isNew ? 8 : 1, maxlength: 128
  });
  const control = field.querySelector("input");
  const toggle = action("Mostrar", () => {
    const reveal = control.type === "password";
    control.type = reveal ? "text" : "password";
    toggle.textContent = reveal ? "Ocultar" : "Mostrar";
    toggle.setAttribute("aria-label", (reveal ? "Ocultar " : "Mostrar ") + label.toLowerCase());
  });
  toggle.setAttribute("aria-label", "Mostrar " + label.toLowerCase());
  const hint = isNew && el("small", { id: "password-hint-" + name }, "Use pelo menos 8 caracteres.");
  if (hint) control.setAttribute("aria-describedby", hint.id);
  return el("div", { class: "password-field", "data-field": true }, field, toggle, hint);
}

function formBody(data) {
  return Object.fromEntries(data);
}

function forgotView(back) {
  const request = form("Enviar link", [input("E-mail", "email", "email", { autocomplete: "email", maxlength: 254 })],
    async data => (await api("/api/auth/forgot", "POST", formBody(data))).message);
  return el("div", { class: "stack" }, el("h2", {}, "Recuperar senha"),
    el("p", {}, "Informe o e-mail da sua conta. Enviaremos um link para criar uma nova senha, válido por 30 minutos."),
    request, action("Voltar para o login", back, "text-button"));
}

function resetView(done) {
  const save = form("Salvar nova senha", [passwordInput("Nova senha", "password", true)], async data => {
    await api("/api/auth/reset", "POST", { token: resetToken, password: data.get("password") });
    resetToken = undefined;
    done();
  });
  return el("div", { class: "stack" }, el("h2", {}, "Criar nova senha"),
    el("p", {}, "Depois de salvar, as sessões abertas nesta conta serão encerradas."), save);
}

// Alterna o login com a recuperação de senha dentro do mesmo cartão.
function withForgot(login) {
  const holder = el("div", {}, login);
  const forgot = action("Esqueci minha senha", () => {
    const view = forgotView(() => {
      holder.replaceChildren(login);
      forgot.focus();
    });
    holder.replaceChildren(view);
    view.querySelector("input").focus();
  }, "text-button");
  // Logo depois do formulário, para "Esqueci minha senha" ficar junto do botão Entrar.
  login.querySelector("form").after(forgot);
  return holder;
}

function access() {
  const admin = page === "/painel";
  const email = input("E-mail", "email", "email", { autocomplete: "email", maxlength: 254 });
  const enter = form(admin ? "Acessar painel" : "Entrar", [email, passwordInput()], async data => {
    const user = await api("/api/auth/login", "POST", formBody(data));
    if (user.admin && !admin) {
      location.assign("/painel");
      return;
    }
    await render("Sessão iniciada.");
  });
  const shell = el("div", { class: "wrap auth-shell" },
    el("section", { class: "card auth-card" }, el("div", { class: "auth-brand" }, mark(),
      admin && el("span", { class: "eyebrow" }, icon("lock"), "Acesso restrito")),
      el("h1", {}, admin ? "Painel administrativo" : "Sua conta"),
      el("p", {}, admin ? "Entre para gerenciar a agenda da Pomponios Barber." :
        "Agende e acompanhe seus atendimentos em um só lugar.")));
  const card = shell.firstElementChild;
  if (admin) {
    card.append(withForgot(el("div", { class: "stack" }, enter)), link("Voltar ao site", "/", { class: "auth-back" }));
    return shell;
  }
  const register = form("Criar conta", [...nameAndContact(), passwordInput("Senha", "password", true),
    el("small", {}, link("Política de privacidade", "/privacidade"))], async data => {
    await api("/api/auth/register", "POST", formBody(data));
    enter.elements.email.value = data.get("email");
    workspace.show("entrar");
    notice("Conta criada. Entre com sua senha para continuar.");
    enter.elements.password.focus();
  });
  const workspace = sectionView("Acesso à conta", [
    ["entrar", "Entrar", () => withForgot(el("div", { class: "stack" }, el("h2", {}, "Bem-vindo"), enter,
      action("Quero criar uma conta", () => workspace.show("cadastro", true), "text-button")))],
    ["cadastro", "Criar conta", () => el("div", { class: "stack" }, el("h2", {}, "Crie sua conta"), register,
      action("Já tenho conta", () => workspace.show("entrar", true), "text-button"))]
  ], "entrar", () => {});
  if (resetToken) {
    const reset = resetView(() => {
      reset.replaceWith(workspace.node);
      notice("Senha redefinida. Entre com a nova senha.");
      enter.elements.email.focus();
    });
    card.append(reset);
  } else {
    card.append(workspace.node);
  }
  return shell;
}

function notifications(user) {
  const list = el("div", { class: "notification-list", "aria-live": "polite" });
  const counter = el("span", { class: "notification-count", hidden: true });
  const label = el("span", {}, "Notificações");
  const title = el("summary", {}, icon("bell"), label, counter);
  const close = action([icon("close"), el("span", { class: "visually-hidden" }, "Fechar notificações")], hide, "icon-button");
  const box = el("details", { class: "notifications" }, title,
    el("div", { class: "notification-panel" },
      el("div", { class: "notification-heading" }, el("strong", {}, "Notificações"), close), list));
  function hide() {
    box.open = false;
    title.focus();
  }
  box.addEventListener("keydown", event => {
    if (event.key === "Escape" && box.open) hide();
  });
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
            title.focus();
          } catch (error) {
            message.textContent = error.message;
          } finally {
            mark.disabled = false;
          }
        });
        const event = item.message.toLowerCase();
        const symbol = /reagend/.test(event) ? "repeat" : /cancel|recus/.test(event) ? "close"
          : /confirm|aprov/.test(event) ? "check" : "calendar";
        return el("article", { class: "notification-item" + (item.read ? "" : " unread") }, icon(symbol),
          el("div", {}, el("strong", {}, item.message), el("small", {}, dateTime(item.created_at)),
            el("div", { class: "actions" },
              link("Ver agendamento #" + item.booking_id, base + "?reserva=" + item.booking_id),
              item.read ? el("small", {}, "Lida") : mark), message));
      }) : [emptyState("Nenhuma notificação", "As atualizações dos seus agendamentos aparecem aqui.")]));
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
    : emptyState("Nenhum agendamento", "As reservas que já passaram ou foram encerradas aparecem aqui."));
  const profile = form("Salvar dados", nameAndContact(user), async data => {
    await api("/api/auth/me", "PUT", formBody(data));
    return "Dados atualizados.";
  });
  const change = form("Trocar senha", [passwordInput("Senha atual", "current"),
    passwordInput("Nova senha (mínimo de 8 caracteres)", "password", true)], async data => {
    await api("/api/auth/password", "PUT", formBody(data));
    await render("Senha atualizada. Entre novamente.");
  });
  const ordered = [...upcoming].reverse();
  const historyRows = rows.filter(row => !upcoming.includes(row));
  function historyView() {
    const filter = select("Filtrar por status", "history_status", [["", "Todos os status"], ...Object.entries(statuses)]);
    const results = el("div", { "aria-live": "polite" }, cards(historyRows));
    filter.addEventListener("change", event => {
      const status = event.target.value;
      const matching = status ? historyRows.filter(row => row.status === status) : historyRows;
      results.replaceChildren(matching.length || !status ? cards(matching) :
        emptyState("Nenhum atendimento com esse status", "Escolha outro status para consultar os registros."));
    });
    return el("div", { class: "stack" }, el("h2", {}, "Histórico"), historyRows.length > 0 && filter, results);
  }
  const workspace = sectionView("Área do cliente", [
    ["reservas", "Meus horários", () => el("div", { class: "stack" },
      el("h2", {}, "Próximo atendimento"),
      ordered.length ? el("div", { class: "next-booking" }, cards(ordered.slice(0, 1))) :
        emptyState("Você ainda não tem um horário marcado", "Escolha seus serviços e consulte os horários disponíveis.",
          action("Novo agendamento", () => workspace.show("agendar", true), "primary")),
      ordered.length > 1 && el("h2", {}, "Outros agendamentos"),
      ordered.length > 1 && cards(ordered.slice(1)))],
    ["agendar", "Agendar horário", () => el("div", { class: "stack" }, el("h2", {}, "Novo agendamento"),
      services.length ? bookingForm({ services, shop, saved: async message => {
        history.replaceState(null, "", "/conta");
        query.delete("agendar");
        accountSection = "reservas";
        await render(message);
      } }) : el("p", {}, "Nenhum serviço disponível."))],
    ["historico", "Histórico", historyView],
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
  const book = ordered.length > 0 && action([icon("plus"), "Novo agendamento"], () => workspace.show("agendar", true), "primary");
  return el("div", { class: "wrap workspace stack" },
    el("div", { class: "workspace-top" }, el("div", {}, el("h1", {}, "Minha conta"),
      el("p", { class: "section-intro" }, "Olá, " + user.name.split(" ")[0] + ". Acompanhe seus atendimentos.")),
      el("div", { class: "actions" }, alerts, book)),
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
      !user?.admin && page === "/" && link("Agendar horário", "/conta?agendar=1", { class: "button nav-cta" }) || "");
    highlightNavigation();
    if (user) nav.append(action("Sair", async () => {
      menu.setAttribute("aria-expanded", "false");
      try {
        await api("/api/auth/logout", "POST");
        await render("Sessão encerrada.");
      } catch (error) {
        notice(error.message);
      }
    }));
    if (page !== "/" && (!user || resetToken)) {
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
