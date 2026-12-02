import { bookingCard, bookingForm } from "./booking.js";
import { action, api, dateTime, el, form, input, sectionView, select, statuses, weekdays } from "./ui.js";

let currentSection = "visao";

const group = (name, ...content) => el("details", {}, el("summary", {}, name), content);
const str = (data, name) => String(data.get(name) || "");
const optional = value => ({ value, required: false });

function serviceForm(item, saved) {
  return form(item ? "Salvar serviço" : "Cadastrar serviço", [
    input("Nome", "nome", "text", { value: item?.nome, maxlength: 100, minlength: 2 }),
    input("Preço em reais", "preco", "number", { value: item?.preco, min: ".01", step: ".01" }),
    input("Duração em minutos", "duracao", "number", { value: item?.duracao, min: 1, max: 720 }),
    input("Ativo", "ativo", "checkbox", { checked: item?.ativo ?? true })
  ], async data => {
    await api("/api/admin/services" + (item ? "/" + item.id : ""), item ? "PUT" : "POST", {
      nome: data.get("nome"), preco: data.get("preco"), duracao: Number(data.get("duracao")),
      ativo: data.has("ativo")
    });
    await saved("Catálogo atualizado.");
  });
}

function hoursForm(hour) {
  return form("Salvar horário", [
    input("Abertura", "opens", "time", { value: hour.opens.slice(0, 5) }),
    input("Fechamento", "closes", "time", { value: hour.closes.slice(0, 5) }),
    input("Aberto", "active", "checkbox", { checked: hour.active })
  ], async data => {
    await api("/api/admin/hours/" + hour.day, "PUT", {
      opens: data.get("opens"), closes: data.get("closes"), active: data.has("active")
    });
    return "Horário atualizado.";
  });
}

function blockControls(today, blocks, saved) {
  const create = form("Criar bloqueio", [
    input("Data inicial", "day", "date", { value: today }),
    input("Bloquear o dia inteiro", "whole", "checkbox"),
    input("Hora inicial", "start", "time", { value: "09:00" }),
    input("Data final", "until", "date", { value: today }),
    input("Hora final", "end", "time", { value: "21:00" }),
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
    for (const name of ["start", "until", "end"]) {
      create.elements[name].disabled = create.elements.whole.checked;
      create.elements[name].closest("label").hidden = create.elements.whole.checked;
    }
  });
  return el("div", { class: "stack" }, el("div", { class: "card" }, create), el("div", { class: "stack" },
    blocks.length ? blocks.map(item => {
      const message = el("p", { role: "status" });
      const remove = action("Remover bloqueio", async () => {
        if (!window.confirm("Remover este bloqueio?")) return;
        remove.disabled = true;
        try {
          await api("/api/admin/blocks/" + item.id, "DELETE");
          await saved("Bloqueio removido.");
        } catch (error) {
          message.textContent = error.message;
        } finally {
          remove.disabled = false;
        }
      });
      return el("article", { class: "card" }, el("p", {}, dateTime(item.starts) + " até " +
        dateTime(item.ends)), item.reason, remove, message);
    }) : el("p", {}, "Nenhum bloqueio futuro.")));
}

function shopForm(shop, saved) {
  return form("Salvar configurações", [
    input("Nome da barbearia", "name", "text", { value: shop.name, minlength: 2, maxlength: 100 }),
    input("Informações de contato", "contact", "text", optional(shop.contact)),
    input("Usuário do Instagram (sem @)", "instagram", "text", optional(shop.instagram)),
    input("WhatsApp com código de país", "whatsapp", "tel", optional(shop.whatsapp)),
    input("URL HTTPS da logo", "logo", "url", optional(shop.logo)),
    input("Intervalo adicional em minutos", "gap", "number", { value: shop.gap, min: 0, max: 120 }),
    input("Passo dos horários em minutos", "step", "number", { value: shop.step, min: 1, max: 60 })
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
  const list = rows => rows.length ? rows.map(card) : el("p", {}, "Nenhum agendamento.");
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
      agendaRows.replaceChildren(...[list(await api("/api/admin/bookings?" + query))].flat());
    } catch (error) {
      agendaRows.replaceChildren();
      throw error;
    }
  });
  filters.elements.status.required = false;
  const rows = bookings => el("div", { class: "booking-grid" }, list(bookings));
  const heading = title => el("h2", {}, title);
  const manual = () => el("div", { class: "card" }, heading("Agendamento manual"),
    bookingForm({ shop, services: services.filter(item => item.ativo), manual: true, saved }));
  const workspace = sectionView("Painel administrativo", [
    ["visao", "Visão geral", () => el("div", { class: "stack overview" }, heading("Visão geral"),
      el("div", { class: "metrics" }, Object.entries({
        "Atendimentos do dia": overview.today.length, "Solicitações pendentes": overview.pending.length,
        "Confirmados hoje": overview.confirmed, "Concluídos hoje": overview.completed, "Cancelados hoje": overview.canceled
      }).map(([label, value]) => el("div", { class: "card metric" }, el("span", {}, label), el("strong", {}, value)))),
      el("div", { class: "actions quick-actions" },
        [["Novo agendamento", "manual"], ["Ver solicitações pendentes", "pendentes"], ["Bloquear horário", "bloqueios"],
          ["Gerenciar serviços", "servicos"], ["Alterar expediente", "horarios"]]
          .map(([label, key]) => action(label, () => workspace.show(key, true)))),
      heading("Próximos atendimentos"), rows(overview.upcoming))],
    ["agenda", "Agenda", () => el("div", { class: "stack" }, heading("Agenda"),
      el("div", { class: "card agenda-filters" }, filters), agendaRows)],
    ["pendentes", "Solicitações pendentes", () => el("div", { class: "stack" }, heading("Solicitações pendentes"), rows(overview.pending))],
    ["atendimentos", "Atendimentos", () => el("div", { class: "stack" }, heading("Atendimentos do dia"), rows(overview.today),
      heading("Próximos atendimentos"), rows(overview.upcoming))],
    ["manual", "Agendamento manual", manual],
    ["servicos", "Serviços", () => el("div", { class: "stack" }, heading("Serviços"),
      group("Novo serviço", serviceForm(null, saved)),
      services.map(item => group(item.nome + (item.ativo ? "" : " (inativo)"), serviceForm(item, saved))))],
    ["horarios", "Horários de funcionamento", () => el("div", { class: "stack" }, heading("Horários de funcionamento"),
      shop.hours.map(hour => group(weekdays[hour.day], hoursForm(hour))))],
    ["bloqueios", "Bloqueios e folgas", () => el("div", { class: "stack" }, heading("Bloqueios e folgas"),
      blockControls(shop.today, blocks, saved))],
    ["configuracoes", "Configurações", () => el("div", { class: "card" }, heading("Configurações da barbearia"),
      shopForm(shop, saved))]
  ], currentSection, id => { currentSection = id; }, { compact: true });
  workspace.node.classList.add("admin-layout");
  return el("div", { class: "wrap workspace stack" },
    el("div", { class: "workspace-top" }, el("h1", {}, "Painel do barbeiro"), notifications),
    detail, workspace.node);
}
