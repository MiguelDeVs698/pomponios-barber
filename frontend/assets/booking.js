import { action, api, button, clockTime, dateTime, el, form, input, link, money, plusDays,
  select, statuses } from "./ui.js";

export function bookingForm({ shop, services, original, manual, saved }) {
  const today = shop.today;
  const message = el("p", { role: "status" });
  const slots = el("fieldset", { class: "booking-slots", hidden: true });
  const review = el("p", { role: "status", class: "booking-review" });
  const approval = el("p", { class: "booking-approval", hidden: true }, "O barbeiro precisa aprovar sua solicitação.");
  const stage = el("h3", { class: "booking-step", hidden: true }, "4. Confira o resumo");
  const confirm = button("Enviar solicitação", { hidden: true });
  const choices = services && el("fieldset", {}, el("legend", {}, manual ? "Serviços" : "1. Selecione os serviços"),
    services.map(item => input(item.nome + " · " + money(item.preco) + " · " + item.duracao + " min",
      "service_ids", "checkbox", { value: item.id })));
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
    async (data, node) => {
      const ids = data.getAll("service_ids").map(Number);
      if (!original && !ids.length) throw new Error("Selecione pelo menos um serviço.");
      const day = data.get("day");
      if (manual) {
        if (!data.get("customer_id")) throw new Error("Selecione um cliente cadastrado.");
        if (!window.confirm("Criar este atendimento como confirmado?")) return;
        await api("/api/admin/bookings", "POST", {
          day, start: data.get("start"), customer_id: Number(data.get("customer_id")), service_ids: ids
        });
        await saved("Atendimento confirmado.");
        return;
      }
      const attempt = ++revision;
      const payload = original
        ? await api("/api/bookings/" + original.id + "/availability/" + day)
        : await api("/api/availability/" + day, "POST", { service_ids: ids });
      if (attempt !== revision) return;
      message.textContent = money(payload.total) + " · " + payload.duration + " min";
      slots.hidden = !payload.slots.length;
      slots.replaceChildren(el("legend", {}, original ? "Horários disponíveis" : "3. Escolha um horário disponível"),
        ...payload.slots.map(start => action(start, () => {
          selectedSlot = { day, start, ...(original ? {} : { service_ids: ids }) };
          const [hour, minute] = start.split(":").map(Number);
          const end = hour * 60 + minute + payload.duration;
          const endTime = [Math.floor(end / 60), end % 60].map(value => String(value).padStart(2, "0")).join(":");
          const names = original ? original.items.map(item => item.name)
            : services.filter(item => ids.includes(item.id)).map(item => item.nome);
          review.textContent = names.join(", ") + " · " + day.split("-").reverse().join("/") +
            " · " + start + "–" + endTime + " · " + money(payload.total) + " · " + payload.duration + " min";
          stage.hidden = Boolean(original);
          approval.hidden = false;
          confirm.hidden = false;
          confirm.focus();
        })));
      if (payload.slots.length) slots.querySelector("button")?.focus();
      return payload.slots.length ? "" : "Sem horários disponíveis nesta data.";
    }
  );
  function updateEstimate() {
    const chosen = services?.filter(i => [...loader.querySelectorAll("input:checked")]
      .some(item => Number(item.value) === i.id)) || [];
    message.textContent = chosen.length ? money(chosen.reduce((sum, i) => sum + Number(i.preco), 0)) +
      " · " + chosen.reduce((sum, i) => sum + i.duracao, 0) + " min" : "";
  }
  loader.addEventListener("change", () => {
    revision++;
    selectedSlot = null;
    slots.hidden = true;
    confirm.hidden = true;
    stage.hidden = true;
    approval.hidden = true;
    review.textContent = "";
    updateEstimate();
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
    if (!selectedSlot) return;
    confirm.disabled = true;
    try {
      const path = original ? "/api/bookings/" + original.id + "/reschedule" : "/api/bookings";
      await api(path, "POST", selectedSlot);
      await saved(original ? "Reagendamento solicitado. O horário original continua reservado." :
        "Solicitação enviada. Aguarde a aprovação do barbeiro.");
    } catch (error) {
      review.textContent = error.message;
      if (error.status === 409) {
        confirm.hidden = true;
        slots.hidden = true;
      }
    } finally {
      confirm.disabled = false;
    }
  });
  return el("div", { class: "stack measure" }, loader, slots, stage, review, approval, confirm);
}

const adminActions = {
  pendente: [["confirmado", "Aprovar"], ["recusado", "Recusar"], ["cancelado", "Cancelar"]],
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
    el("h3", {}, "#" + row.id + " · ", el("span", { class: "status status-" + row.status }, statuses[row.status])),
    el("p", {}, dateTime(row.starts) + "–" + clockTime(row.ends) + " · " + row.duration + " min"),
    el("p", {}, row.items.map(item => item.name).join(", ") + " · " + money(row.total)),
    row.previous_id && link("Horário original #" + row.previous_id,
      "?reserva=" + row.previous_id),
    row.customer && el("p", {}, row.customer.name + " · " + row.customer.phone),
    row.whatsapp && link("Abrir conversa no WhatsApp", row.whatsapp,
      { target: "_blank", rel: "noopener noreferrer" }),
    controls, message);
  for (const [status, caption] of actions) {
    const control = action(caption, async () => {
      if (!window.confirm(caption + " o agendamento #" + row.id + "?")) return;
      controls.querySelectorAll("button").forEach(node => node.disabled = true);
      try {
        await api("/api/bookings/" + row.id + "/status", "PATCH", { status });
        await saved("Agendamento atualizado.");
      } catch (error) {
        message.textContent = error.message;
      } finally {
        controls.querySelectorAll("button").forEach(node => node.disabled = false);
      }
    });
    controls.append(control);
  }
  if (!admin && upcoming && row.status === "confirmado" && !pendingOriginals.has(row.id)) {
    const change = el("details", {}, el("summary", {}, "Solicitar reagendamento"));
    change.append(bookingForm({ shop, original: row, saved }));
    section.append(change);
  }
  return section;
}
