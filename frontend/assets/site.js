import { panel } from "./admin.js";
import { bookingCard, bookingForm } from "./booking.js";
import { action, api, dateTime, el, form, input, link, money, statuses, weekdays } from "./ui.js";

const app = document.querySelector("#app");
const feedback = document.querySelector("#feedback");
const nav = document.querySelector("#nav");
const brand = document.querySelector("#brand");
const page = location.pathname;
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
    input("WhatsApp com código de país", "phone", "tel", { value: profile?.phone, autocomplete: "tel",
      pattern: "[+][1-9][0-9]{7,14}" })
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
  return el("div", {}, el("h1", {}, page === "/painel" ? "Acesso ao painel" : "Minha conta"),
    el("div", { class: "split" }, el("section", { class: "card" }, el("h2", {}, "Entrar"), enter),
      page !== "/painel" && el("section", { class: "card" }, el("h2", {}, "Criar conta"), register)));
}

function home(shop, services) {
  return el("div", {},
    el("section", { class: "hero" }, el("p", { class: "location" }, "João Pessoa · Paraíba"),
      el("h1", {}, shop.name), el("p", {}, "Corte, barba e acabamento com atendimento por horário."),
      link("Agendar horário", "/conta?agendar=1", { class: "button" })),
    el("section", { id: "servicos" }, el("h2", {}, "Serviços"),
      services.length ? el("div", { class: "grid" }, services.map(item => el("article", { class: "card" },
        el("h3", {}, item.nome), el("p", { class: "price" }, money(item.preco)),
        el("small", {}, item.duracao + " min")))) : el("p", {}, "Nenhum serviço disponível.")),
    el("div", { class: "split" }, el("section", {}, el("h2", {}, "Horários"),
      shop.hours.map(hour => el("div", { class: "row" }, el("span", {}, weekdays[hour.day]),
        el("span", {}, hour.active ? hour.opens.slice(0, 5) + "–" + hour.closes.slice(0, 5) : "Fechado")))),
      (shop.contact || shop.instagram || shop.whatsapp_link) && el("section", {},
        el("h2", {}, "Contato"), el("p", {}, shop.contact),
        el("div", { class: "actions" },
          shop.instagram && link("Instagram", "https://www.instagram.com/" + shop.instagram + "/",
            { target: "_blank", rel: "noopener noreferrer" }),
          shop.whatsapp_link && link("WhatsApp", shop.whatsapp_link,
            { target: "_blank", rel: "noopener noreferrer" })))));
}

function notifications(user) {
  const list = el("div", { class: "stack", "aria-live": "polite" });
  const title = el("summary", {}, "Notificações");
  const box = el("details", {}, title, list);
  const base = user.admin ? "/painel" : "/conta";

  async function refresh() {
    try {
      const rows = await api("/api/notifications");
      const unread = rows.filter(item => !item.read).length;
      title.textContent = unread ? "Notificações (" + unread + " não lidas)" : "Notificações";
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
  return el("div", { class: "stack" }, el("h1", {}, "Minha conta"), alerts, selected,
    el("details", { open: query.has("agendar") }, el("summary", {}, "Agendar horário"),
      services.length ? bookingForm({ services, shop, saved: async message => {
        history.replaceState(null, "", "/conta");
        query.delete("agendar");
        await render(message);
      } }) : el("p", {}, "Nenhum serviço disponível.")),
    el("h2", {}, "Próximos agendamentos"), cards([...upcoming].reverse()),
    el("details", {}, el("summary", {}, "Histórico"), cards(rows.filter(row => !upcoming.includes(row)))),
    el("details", {}, el("summary", {}, "Dados pessoais"), profile),
    el("details", {}, el("summary", {}, "Alterar senha"), change));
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
    nav.replaceChildren(link("Serviços", "/#servicos"),
      link(user?.admin ? "Painel" : "Minha conta", user?.admin ? "/painel" : "/conta"));
    if (user) nav.append(action("Sair", async () => {
      try {
        await api("/api/auth/logout", "POST");
        await render("Sessão encerrada.");
      } catch (error) {
        notice(error.message);
      }
    }));
    if (page !== "/" && !user) {
      app.replaceChildren(access());
      return;
    }
    if (page === "/painel" && !user.admin) {
      app.replaceChildren(el("h1", {}, "Acesso exclusivo"), link("Ir para minha conta", "/conta"));
      return;
    }
    if (page === "/conta" && user.admin) {
      app.replaceChildren(el("h1", {}, "Administração"), link("Abrir painel do barbeiro", "/painel"));
      return;
    }
    const shop = await api("/api/shop");
    brand.replaceChildren(shop.logo ? el("img", { src: shop.logo, alt: "" }) : "",
      shop.name === "Pomponios Barber" ? "Pomponios" : shop.name,
      shop.name === "Pomponios Barber" ? el("span", {}, "Barber") : "");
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
      if (location.hash === "#servicos") document.querySelector("#servicos")?.scrollIntoView();
    }
  } catch (error) {
    if (version === renderVersion) app.replaceChildren(el("p", { class: "error", role: "alert" },
      error.message), action("Tentar novamente", () => render()));
  } finally {
    if (version === renderVersion) app.removeAttribute("aria-busy");
  }
}

render();
