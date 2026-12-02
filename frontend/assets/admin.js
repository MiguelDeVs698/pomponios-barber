import { bookingCard, bookingForm } from "./booking.js";
import { action, api, dateTime, el, form, input, select, statuses, weekdays } from "./ui.js";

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
  return group("Bloqueios e folgas", create, el("div", { class: "stack" },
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
  return el("div", { class: "stack" }, el("h1", {}, "Painel do barbeiro"), notifications, detail,
    el("div", { class: "grid" }, Object.entries({
      "Hoje": overview.today.length, "Pendentes": overview.pending.length,
      "Confirmados hoje": overview.confirmed, "Cancelados hoje": overview.canceled,
      "Concluídos hoje": overview.completed
    }).map(([label, value]) => el("div", { class: "card" }, el("strong", {}, value), el("p", {}, label)))),
    group("Solicitações pendentes", el("div", { class: "stack" }, list(overview.pending))),
    group("Atendimentos do dia", el("div", { class: "stack" }, list(overview.today))),
    group("Próximos atendimentos", el("div", { class: "stack" }, list(overview.upcoming))),
    group("Agenda", filters, agendaRows),
    group("Criar agendamento manual", bookingForm({
      shop, services: services.filter(item => item.ativo), manual: true, saved
    })),
    group("Gerenciar serviços", el("div", { class: "stack" }, group("Novo serviço", serviceForm(null, saved)),
      services.map(item => group(item.nome + (item.ativo ? "" : " (inativo)"), serviceForm(item, saved))))),
    group("Horários de funcionamento", el("div", { class: "stack" },
      shop.hours.map(hour => group(weekdays[hour.day], hoursForm(hour))))),
    blockControls(shop.today, blocks, saved),
    group("Configurações da barbearia", shopForm(shop, saved)));
}
