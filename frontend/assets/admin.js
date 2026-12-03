import { icon } from "./icons.js";
import { bookingCard, bookingForm } from "./booking.js";
import { action, api, bookingDay, clockTime, confirmAction, dateTime, el, emptyState, form, input, money, plusDays, sectionView, select, statuses, weekdays } from "./ui.js";

let currentSection = "visao";

const group = (name, ...content) => el("details", {}, el("summary", {}, name), content);
const str = (data, name) => String(data.get(name) || "");
const optional = value => ({ value, required: false });
const fieldGroup = (caption, ...fields) => el("fieldset", { class: "form-group" }, el("legend", {}, caption), fields);
const disclosure = (title, meta) => el("span", { class: "disclosure-label" },
  el("strong", {}, title), el("span", { class: "disclosure-meta" }, meta));
const availabilityBadge = (value, yes, no) =>
  el("span", { class: "status " + (value ? "status-confirmado" : "status-inativo") }, value ? yes : no);

function serviceForm(item, saved) {
  return form(item ? "Salvar serviço" : "Cadastrar serviço", [
    input("Nome", "nome", "text", { value: item?.nome, maxlength: 100, minlength: 2 }),
    el("div", { class: "field-pair" },
      input("Preço em reais", "preco", "number", { value: item?.preco, min: ".01", step: ".01" }),
      input("Duração em minutos", "duracao", "number", { value: item?.duracao, min: 1, max: 720 })),
    input("Ativo", "ativo", "checkbox", { checked: item?.ativo ?? true, role: "switch" })
  ], async data => {
    await api("/api/admin/services" + (item ? "/" + item.id : ""), item ? "PUT" : "POST", {
      nome: data.get("nome"), preco: data.get("preco"), duracao: Number(data.get("duracao")),
      ativo: data.has("ativo")
    });
    await saved("Catálogo atualizado.");
  });
}

function hoursForm(hour, saved) {
  return form("Salvar horário", [
    el("div", { class: "field-pair" },
      input("Abertura", "opens", "time", { value: hour.opens.slice(0, 5) }),
      input("Fechamento", "closes", "time", { value: hour.closes.slice(0, 5) })),
    input("Aberto", "active", "checkbox", { checked: hour.active, role: "switch" })
  ], async data => {
    await api("/api/admin/hours/" + hour.day, "PUT", {
      opens: data.get("opens"), closes: data.get("closes"), active: data.has("active")
    });
    await saved("Horário atualizado.");
  });
}

function blockControls(today, blocks, saved) {
  const create = form("Criar bloqueio", [
    input("Bloquear o dia inteiro", "whole", "checkbox", { role: "switch" }),
    fieldGroup("Início", el("div", { class: "field-pair" },
      input("Data inicial", "day", "date", { value: today }),
      input("Hora inicial", "start", "time", { value: "09:00" }))),
    fieldGroup("Fim", el("div", { class: "field-pair" },
      input("Data final", "until", "date", { value: today }),
      input("Hora final", "end", "time", { value: "21:00" }))),
    input("Motivo", "reason", "text", { required: false, maxlength: 250 })
  ], async data => {
    const whole = data.has("whole");
    const end = new Date(data.get("day") + "T12:00:00Z");
    end.setUTCDate(end.getUTCDate() + 1);
    await api("/api/admin/blocks", "POST", {
      start: { day: data.get("day"), start: whole ? "00:00" : data.get("start") },
      end: { day: whole ? end.toISOString().slice(0, 10) : data.get("until"),
        start: whole ? "00:00" : data.get("end") },
      reason: data.get("reason")
    });
    await saved("Bloqueio criado.");
  });
  create.elements.whole.addEventListener("change", () => {
    create.elements.until.closest("fieldset").hidden = create.elements.whole.checked;
    for (const name of ["start", "until", "end"]) {
      create.elements[name].disabled = create.elements.whole.checked;
      create.elements[name].closest("label").hidden = create.elements.whole.checked;
    }
  });
  return el("div", { class: "stack" }, el("div", { class: "card" }, create), el("div", { class: "stack" },
    blocks.length ? blocks.map(item => {
      const message = el("p", { role: "status" });
      const remove = action("Remover bloqueio", async () => {
        if (!await confirmAction("Remover este bloqueio?", "Remover bloqueio", true)) return;
        remove.disabled = true;
        try {
          await api("/api/admin/blocks/" + item.id, "DELETE");
          await saved("Bloqueio removido.");
        } catch (error) {
          message.textContent = error.message;
        } finally {
          remove.disabled = false;
        }
      }, "danger");
      const starts = clockTime(item.starts);
      const ends = clockTime(item.ends);
      const whole = starts === "00:00" && ends === "00:00";
      const category = whole ? new Date(item.ends) - new Date(item.starts) <= 86400000 ?
        "Dia inteiro" : "Período de folga" : "Bloqueio de horário";
      return el("article", { class: "card stack" }, el("strong", {}, category),
        el("p", {}, dateTime(item.starts) + " até " + dateTime(item.ends)), item.reason, remove, message);
    }) : emptyState("Nenhum bloqueio futuro", "Os bloqueios cadastrados aparecem aqui.")));
}

function shopForm(shop, saved) {
  return form("Salvar configurações", [
    fieldGroup("Identidade da barbearia",
      input("Nome da barbearia", "name", "text", { value: shop.name, minlength: 2, maxlength: 100 }),
      input("URL HTTPS da logo", "logo", "url", optional(shop.logo))),
    fieldGroup("Contato e redes sociais",
      input("Informações de contato", "contact", "text", optional(shop.contact)),
      input("Usuário do Instagram (sem @)", "instagram", "text", optional(shop.instagram)),
      input("WhatsApp com código de país", "whatsapp", "tel", optional(shop.whatsapp))),
    fieldGroup("Regras de agendamento",
      el("div", { class: "field-pair" },
        input("Intervalo adicional em minutos", "gap", "number", { value: shop.gap, min: 0, max: 120,
          "aria-describedby": "gap-help" }),
        input("Passo dos horários em minutos", "step", "number", { value: shop.step, min: 1, max: 60,
          "aria-describedby": "step-help" })),
      el("small", { id: "gap-help" }, "Intervalo adicional é o tempo reservado entre atendimentos."),
      el("small", { id: "step-help" }, "Passo dos horários é o intervalo entre opções de início oferecidas."))
  ], async data => {
    const body = Object.fromEntries(["name", "contact", "instagram", "whatsapp", "logo"]
      .map(name => [name, str(data, name).trim()]));
    await api("/api/admin/shop", "PUT", { ...body, gap: Number(data.get("gap")),
      step: Number(data.get("step")) });
    await saved("Configurações atualizadas.");
  });
}

export async function panel(shop, saved, notifications, detail) {
  const [overview, services, blocks] = await Promise.all([
    api("/api/admin/dashboard"), api("/api/admin/services"), api("/api/admin/blocks")
  ]);
  const card = row => bookingCard(row, { admin: true, shop, saved });
  const list = (rows, title = "Nenhum agendamento", description = "Os atendimentos aparecem aqui conforme entram na agenda.") =>
    rows.length ? rows.map(card) : emptyState(title, description);
  const agendaRows = el("div", { class: "stack", role: "region", "aria-label": "Resultados da agenda" });
  const filters = form("Consultar agenda", [
    input("A partir de", "day", "date", { value: shop.today }),
    select("Período", "days", [["1", "Dia"], ["7", "Semana"], ["14", "14 dias"]]),
    select("Status", "status", [["", "Todos"], ...Object.entries(statuses)])
  ], async data => {
    agendaRows.replaceChildren(el("p", {}, "Consultando…"));
    const query = new URLSearchParams({ day: data.get("day"), days: data.get("days") });
    if (data.get("status")) query.set("status", data.get("status"));
    try {
      const bookings = await api("/api/admin/bookings?" + query);
      const byDay = new Map();
      for (const row of bookings) {
        const day = bookingDay(row.starts);
        if (!byDay.has(day)) byDay.set(day, []);
        byDay.get(day).push(row);
      }
      const periodStart = new Date(data.get("day") + "T00:00:00-03:00");
      const periodEnd = new Date(plusDays(data.get("day"), Number(data.get("days"))) + "T00:00:00-03:00");
      const interruptions = blocks.filter(block => new Date(block.starts) < periodEnd && new Date(block.ends) > periodStart);
      const groups = bookings.length ? Array.from(byDay, ([day, entries]) =>
        el("section", { class: "stack agenda-day" }, heading(day), entries.map(card))) :
        [list([], "Nenhum agendamento", "Escolha outro período ou ajuste o filtro de status.")];
      agendaRows.replaceChildren(...groups,
        ...interruptions.map(block => el("article", { class: "card agenda-block" },
          el("strong", {}, icon("lock"), " Bloqueio de disponibilidade"),
          el("p", {}, dateTime(block.starts) + " até " + dateTime(block.ends)))));
    } catch (error) {
      agendaRows.replaceChildren();
      throw error;
    }
  });
  filters.elements.status.required = false;
  const rows = (bookings, title, description) => el("div", { class: "booking-grid" }, list(bookings, title, description));
  const heading = title => el("h2", {}, title);
  const manual = () => el("div", { class: "card" }, heading("Agendamento manual"),
    bookingForm({ shop, services: services.filter(item => item.ativo), manual: true, saved }));
  const workspace = sectionView("Painel administrativo", [
    ["visao", "Visão geral", () => el("div", { class: "stack overview" }, heading("Visão geral"),
      el("div", { class: "metrics" }, [
        ["Atendimentos do dia", overview.today.length, "calendar"],
        ["Solicitações pendentes", overview.pending.length, "bell"],
        ["Confirmados hoje", overview.confirmed, "check"],
        ["Concluídos hoje", overview.completed, "check"],
        ["Cancelados hoje", overview.canceled, "close"]
      ].map(([label, value, symbol]) => el("div", { class: "card metric" },
        icon(symbol), el("span", {}, label), el("strong", {}, value)))),
      el("div", { class: "actions quick-actions" },
        [["Novo agendamento", "manual"], ["Ver solicitações pendentes", "pendentes"], ["Bloquear horário", "bloqueios"],
          ["Gerenciar serviços", "servicos"], ["Alterar expediente", "horarios"]]
           .map(([label, key]) => action([icon(key === "manual" ? "plus" : "arrow"), label], () => workspace.show(key, true)))),
      heading("Próximos atendimentos"), rows(overview.upcoming)), "grid"],
    ["agenda", "Agenda", () => el("div", { class: "stack" }, heading("Agenda"),
      el("div", { class: "card agenda-filters" }, filters), agendaRows), "calendar"],
    ["pendentes", "Solicitações pendentes", () => el("div", { class: "stack" }, heading("Solicitações pendentes"), rows(overview.pending, "Nenhum pedido aguardando análise", "Novas solicitações aparecem aqui para sua decisão.")), "bell", overview.pending.length],
    ["atendimentos", "Atendimentos", () => el("div", { class: "stack" }, heading("Atendimentos do dia"), rows(overview.today),
      heading("Próximos atendimentos"), rows(overview.upcoming)), "people"],
    ["manual", "Agendamento manual", manual, "plus"],
    ["servicos", "Serviços", () => el("div", { class: "stack" }, heading("Serviços"),
      group("Novo serviço", serviceForm(null, saved)),
      services.map(item => group(disclosure(item.nome, [money(item.preco), " · " + item.duracao + " min",
        availabilityBadge(item.ativo, "Ativo", "Inativo")]), serviceForm(item, saved)))), "cut"],
    ["horarios", "Horários de funcionamento", () => el("div", { class: "stack" }, heading("Horários de funcionamento"),
      shop.hours.map(hour => group(disclosure(weekdays[hour.day], [
        hour.opens.slice(0, 5) + "–" + hour.closes.slice(0, 5), availabilityBadge(hour.active, "Aberto", "Fechado")
      ]), hoursForm(hour, saved)))), "clock"],
    ["bloqueios", "Bloqueios e folgas", () => el("div", { class: "stack" }, heading("Bloqueios e folgas"),
      blockControls(shop.today, blocks, saved)), "lock"],
    ["configuracoes", "Configurações", () => el("div", { class: "card" }, heading("Configurações da barbearia"),
      shopForm(shop, saved)), "sliders"]
  ], currentSection, id => { currentSection = id; }, { compact: true });
  workspace.node.classList.add("admin-layout");
  return el("div", { class: "wrap workspace stack" },
    el("div", { class: "workspace-top" }, el("h1", {}, "Painel do barbeiro"), notifications),
    detail, workspace.node);
}
