import { icon } from "./icons.js";
import { action, api, button, bookingDay, clockTime, confirmAction, el, form, input, link, money, plusDays,
  select, statuses } from "./ui.js";

export function bookingForm({ shop, services, original, manual, saved }) {
  const today = shop.today;
  const message = el("p", { role: "status" });
  const slots = el("fieldset", { class: "booking-slots", hidden: true });
  const review = el("div", { role: "status", class: "booking-review" });
  const approval = el("p", { class: "booking-approval", hidden: true }, "O barbeiro precisa aprovar sua solicitação.");
  const stage = el("h3", {}, "Resumo do agendamento");
  const confirm = button("Enviar solicitação", { hidden: true });
  const hint = el("p", { class: "summary-hint" }, "Selecione serviços e um horário para conferir seu pedido.");
  const choices = services && el("fieldset", { class: "service-choices" },
    el("legend", {}, manual ? "Serviços" : "1. Selecione os serviços"),
    services.map(item => el("label", { class: "service-choice" },
      el("input", { type: "checkbox", name: "service_ids", value: item.id }),
      el("span", {}, el("strong", {}, item.nome),
        el("small", {}, money(item.preco) + " · " + item.duracao + " min")))));
  const date = input(manual || original ? "Data" : "2. Escolha a data", "day", "date", { min: manual ? today : plusDays(today, 1),
    max: manual ? null : plusDays(today, 14) });
  const localTime = manual && input("Horário", "start", "time");
  const customerSearch = manual && input("Busque o cliente pelo nome", "query", "search",
    { minlength: 2 });
  const customerResults = el("div", { role: "status" });
  let revision = 0;
  let selectedSlot;
  const loader = form(manual ? "Confirmar agendamento" : "Ver horários disponíveis",
    [manual ? [customerSearch, customerResults] : null,
      choices, date, localTime, message].flat().filter(Boolean),
    async data => {
      const ids = data.getAll("service_ids").map(Number);
      if (!original && !ids.length) throw new Error("Selecione pelo menos um serviço.");
      const day = data.get("day");
      if (manual) {
        if (!data.get("customer_id")) throw new Error("Selecione um cliente cadastrado.");
        if (!await confirmAction("Criar este atendimento como confirmado?", "Confirmar")) return;
        await api("/api/admin/bookings", "POST", {
          day, start: data.get("start"), customer_id: Number(data.get("customer_id")), service_ids: ids
        });
        await saved("Atendimento confirmado.");
        return;
      }
      const attempt = ++revision;
      resetSelection();
      const payload = original
        ? await api("/api/bookings/" + original.id + "/availability/" + day)
        : await api("/api/availability/" + day, "POST", { service_ids: ids });
      if (attempt !== revision) return;
      message.textContent = money(payload.total) + " · " + payload.duration + " min";
      slots.hidden = !payload.slots.length;
      slots.replaceChildren(el("legend", {}, original ? "Horários disponíveis" : "3. Escolha um horário disponível"),
        el("div", { class: "slot-options" }, payload.slots.map(start => action(start, () => {
          for (const control of slots.querySelectorAll("button")) {
            control.setAttribute("aria-pressed", control.textContent === start);
          }
          selectedSlot = { day, start, ...(original ? {} : { service_ids: ids }) };
          const [hour, minute] = start.split(":").map(Number);
          const end = hour * 60 + minute + payload.duration;
          const endTime = [Math.floor(end / 60), end % 60].map(value => String(value).padStart(2, "0")).join(":");
          const names = original ? original.items.map(item => item.name)
            : services.filter(item => ids.includes(item.id)).map(item => item.nome);
          review.replaceChildren(el("strong", {}, names.join(", ")),
            el("dl", { class: "summary-facts" },
              el("div", {}, el("dt", {}, "Data"), el("dd", {}, day.split("-").reverse().join("/"))),
              el("div", {}, el("dt", {}, "Horário"), el("dd", {}, start + "–" + endTime)),
              el("div", {}, el("dt", {}, "Duração"), el("dd", {}, payload.duration + " min")),
              el("div", {}, el("dt", {}, "Total"), el("dd", {}, money(payload.total)))));
          hint.hidden = true;
          approval.hidden = false;
          confirm.hidden = false;
          if (matchMedia("(max-width: 43.99rem)").matches) confirm.focus();
        }))));
      if (payload.slots.length) slots.querySelector("button")?.focus();
      return payload.slots.length ? "" : "Sem horários disponíveis nesta data.";
    }
  );
  function updateEstimate() {
    const chosen = services?.filter(i => [...loader.querySelectorAll("input:checked")]
      .some(item => Number(item.value) === i.id)) || [];
    const estimate = chosen.length ? money(chosen.reduce((sum, i) => sum + Number(i.preco), 0)) +
      " · " + chosen.reduce((sum, i) => sum + i.duracao, 0) + " min" : "";
    message.textContent = manual ? estimate : "";
    if (chosen.length) review.replaceChildren(el("strong", {}, chosen.map(item => item.nome).join(", ")),
      el("p", {}, estimate));
    hint.textContent = chosen.length ? "Escolha a data e consulte os horários disponíveis." :
      original ? "Consulte um novo horário para os serviços do atendimento original." :
        "Selecione os serviços para ver o valor e a duração.";
  }
  function resetSelection() {
    selectedSlot = null;
    slots.hidden = true;
    confirm.hidden = true;
    hint.hidden = false;
    approval.hidden = true;
    review.textContent = "";
    updateEstimate();
  }
  loader.addEventListener("change", () => {
    revision++;
    resetSelection();
  });
  if (manual) {
    let timer;
    let searchVersion = 0;
    customerSearch.addEventListener("input", event => {
      clearTimeout(timer);
      customerResults.replaceChildren();
      const version = ++searchVersion;
      const query = event.target.value.trim();
      if (query.length < 2) return;
      timer = setTimeout(async () => {
        customerResults.textContent = "Buscando…";
        try {
          const users = await api("/api/admin/customers?q=" + encodeURIComponent(query));
          if (version !== searchVersion) return;
          if (users.length) customerResults.replaceChildren(select("Cliente", "customer_id",
            [["", "Selecione"], ...users.map(user => [user.id, user.name + " · " + user.phone])]));
          else customerResults.textContent = "Nenhum cliente encontrado.";
        } catch (error) {
          if (version === searchVersion) customerResults.textContent = error.message;
        }
      }, 300);
    });
  }
  if (original) confirm.textContent = "Solicitar reagendamento";
  confirm.addEventListener("click", async () => {
    if (!selectedSlot || confirm.disabled) return;
    confirm.disabled = true;
    try {
      const path = original ? "/api/bookings/" + original.id + "/reschedule" : "/api/bookings";
      await api(path, "POST", selectedSlot);
      await saved(original ? "Reagendamento solicitado. O horário original continua reservado." :
        "Solicitação enviada. Aguarde a aprovação do barbeiro.");
    } catch (error) {
      review.replaceChildren(el("p", { class: "error" }, error.message));
      if (error.status === 409) {
        confirm.hidden = true;
        slots.hidden = true;
        approval.hidden = true;
      }
    } finally {
      confirm.disabled = false;
    }
  });
  updateEstimate();
  return el("div", { class: "booking-layout" },
    el("div", { class: "stack booking-fields" }, loader, slots),
    el("aside", { class: "card booking-summary" }, stage, review, hint, approval, confirm));
}

const adminActions = {
  // Pedido pendente: só aprovar ou recusar. "Cancelar" é para horários já aprovados.
  pendente: [["confirmado", "Aprovar"], ["recusado", "Recusar"]],
  confirmado: [["cancelado", "Cancelar"], ["concluido", "Concluir"], ["ausente", "Marcar ausência"]]
};

export function bookingCard(row, { admin, shop, saved, pendingOriginals = new Set() }) {
  const upcoming = new Date(row.starts) > new Date();
  const finished = new Date(row.ends) <= new Date();
  const actions = admin ? (adminActions[row.status] || []).filter(([status]) =>
    (status !== "confirmado" || upcoming) && (!["concluido", "ausente"].includes(status) || finished))
    : upcoming && ["pendente", "confirmado"].includes(row.status) ? [["cancelado", "Cancelar"]] : [];
  const message = el("p", { role: "status" });
  const controls = el("div", { class: "actions" });
  const section = el("article", { class: "card reservation" },
    el("div", { class: "reservation-top" }, el("h3", {}, bookingDay(row.starts)),
      el("span", { class: "status status-" + row.status }, statuses[row.status])),
    el("p", { class: "reservation-time" }, icon("clock"), clockTime(row.starts) + "–" + clockTime(row.ends) + " · " + row.duration + " min"),
    el("p", {}, row.items.map(item => item.name).join(", ")),
    el("div", { class: "reservation-meta" }, el("strong", {}, money(row.total)), el("small", {}, "Reserva #" + row.id)),
    row.previous_id && el("span", { class: "reschedule-label" }, icon("repeat"), "Reagendamento"),
    row.previous_id && link("Horário original #" + row.previous_id,
      "?reserva=" + row.previous_id),
    row.customer && el("p", {}, row.customer.name + " · " + row.customer.phone),
    row.whatsapp && link("Abrir conversa no WhatsApp", row.whatsapp,
      { target: "_blank", rel: "noopener noreferrer" }),
    controls, message);
  for (const [status, caption] of actions) {
    const control = action(caption, async () => {
      if (control.disabled) return;
      const danger = ["recusado", "cancelado", "ausente"].includes(status);
      if (!await confirmAction(caption + " o agendamento #" + row.id + "?", caption, danger)) return;
      controls.querySelectorAll("button").forEach(node => node.disabled = true);
      try {
        await api("/api/bookings/" + row.id + "/status", "PATCH", { status });
        await saved("Agendamento atualizado.");
      } catch (error) {
        message.textContent = error.message;
      } finally {
        controls.querySelectorAll("button").forEach(node => node.disabled = false);
      }
    }, ["recusado", "cancelado", "ausente"].includes(status) ? "danger" :
      status === "confirmado" ? "primary" : "secondary");
    controls.append(control);
  }
  if (!admin && upcoming && row.status === "confirmado" && !pendingOriginals.has(row.id)) {
    const change = el("details", {}, el("summary", {}, "Solicitar reagendamento"));
    change.append(bookingForm({ shop, original: row, saved }));
    section.append(change);
  }
  return section;
}
