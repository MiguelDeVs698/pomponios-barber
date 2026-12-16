import { icon } from "./icons.js";
import { el, link, money } from "./ui.js";

const images = "/assets/images/";
export const officialLogo = images + "marca.webp";
const booking = "/conta?agendar=1";
export const publicNav = [
  ["Início", "/"], ["Serviços", "/#servicos"], ["Sobre", "/#sobre"], ["Nosso espaço", "/#espaco"]
];

export function mark(shop) {
  return el("img", { src: shop?.logo || officialLogo, alt: shop?.name || "Pomponios Barber",
    width: 96, height: 96, class: "brand-mark" });
}

function portrait(file, alt, priority = false) {
  return el("img", { src: images + file + ".webp", alt, loading: priority ? "eager" : "lazy",
    fetchpriority: priority ? "high" : null, decoding: "async" });
}

function contact(shop) {
  const external = { target: "_blank", rel: "noopener noreferrer" };
  return [
    shop?.whatsapp_link && link([icon("message"), "WhatsApp"], shop.whatsapp_link, external),
    shop?.instagram && link([icon("camera"), "Instagram"], "https://www.instagram.com/" + shop.instagram + "/", external)
  ];
}

export function footer(shop) {
  return [
    el("div", { class: "footer-brand" }, link(mark(shop), "/"),
      el("div", {}, el("strong", {}, shop?.name || "Pomponios Barber"), el("p", {}, "João Pessoa, Paraíba"))),
    el("nav", { "aria-label": "Links do rodapé" },
      publicNav.map(([label, href]) => link(label, href))),
    el("div", { class: "footer-contact" }, shop?.contact && el("p", {}, shop.contact),
      el("div", { class: "actions" }, contact(shop)), link("Política de privacidade", "/privacidade")),
    el("small", { class: "footer-legal" }, "© " + new Date().getFullYear() + " " + (shop?.name || "Pomponios Barber"))
  ];
}

function video(file, label) {
  const player = el("video", { src: "/assets/videos/" + file + ".mp4.mp4",
    poster: images + file + "-poster.webp", controls: true, preload: "none",
    muted: true, playsinline: true, "aria-label": label });
  // Pedido do barbeiro: os vídeos do espaço tocam sempre sem som.
  player.muted = true;
  player.addEventListener("volumechange", () => { player.muted = true; });
  return el("figure", { class: "space-video" }, player, el("figcaption", {}, label));
}

const shortDays = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"];
const clock = value => {
  const [hours, minutes] = value.split(":");
  return Number(hours) + "h" + (minutes === "00" ? "" : minutes);
};

function todayIndex(shop) {
  const date = shop.today ? new Date(shop.today + "T12:00:00") : new Date();
  return (date.getDay() + 6) % 7;
}

// Agrupa dias consecutivos com o mesmo expediente: "Seg – Sex · 9h – 21h".
function hourGroups(hours) {
  const groups = [];
  for (const hour of hours) {
    const label = hour.active ? clock(hour.opens) + " – " + clock(hour.closes) : "Fechado";
    const last = groups.at(-1);
    if (last && last.label === label && last.to === hour.day - 1) last.to = hour.day;
    else groups.push({ from: hour.day, to: hour.day, label, active: hour.active });
  }
  return groups;
}

function todayStatus(shop) {
  const today = shop.hours.find(hour => hour.day === todayIndex(shop));
  if (!today) return null;
  return today.active ? "Hoje: " + clock(today.opens) + " – " + clock(today.closes) : "Hoje: fechado";
}

function sectionLabel(number, text) {
  return el("p", { class: "section-label" }, el("span", {}, number), text);
}

function hero(shop, services) {
  const prices = services.map(item => Number(item.preco)).filter(Number.isFinite);
  const status = todayStatus(shop);
  const facts = [
    prices.length && ["A partir de", money(Math.min(...prices))],
    services.length && ["Serviços", services.length + (services.length === 1 ? " opção" : " opções")],
    status && ["Atendimento", status.replace("Hoje: ", "hoje, ")]
  ].filter(Boolean);
  return el("section", { class: "hero", "aria-labelledby": "hero-title" },
    el("div", { class: "wrap hero-inner" },
      el("div", { class: "hero-copy" },
        el("p", { class: "eyebrow" }, "Barbearia · João Pessoa, Paraíba"),
        el("h1", { id: "hero-title" }, "Estilo em", el("br"), el("em", {}, "cada detalhe.")),
        el("p", { class: "hero-lede" }, "Corte, barba e atendimento personalizado em João Pessoa. ",
          "Escolha os serviços, reserve seu horário e acompanhe tudo pela sua conta."),
        el("div", { class: "hero-actions" },
          link(["Agendar meu horário", icon("arrow")], booking, { class: "button" }),
          link("Ver serviços e preços", "#servicos", { class: "button secondary" })),
        facts.length && el("dl", { class: "hero-facts" }, facts.map(([term, value]) =>
          el("div", {}, el("dt", {}, term), el("dd", {}, value))))),
      el("div", { class: "hero-portrait" },
        portrait("barbeiro3", "Barbeiro de frente, com uma tesoura em frente ao rosto", true))));
}

function catalog(services) {
  return el("section", { id: "servicos", class: "public-section services-section" },
    el("div", { class: "wrap services-layout" },
      el("div", { class: "section-heading" },
        sectionLabel("01", "Cardápio"),
        el("h2", {}, "Serviços"),
        el("p", {}, "Escolha um ou mais serviços e encontre um horário disponível. ",
          "Os valores e o tempo de cada atendimento aparecem antes da confirmação."),
        link(["Montar meu agendamento", icon("arrow")], booking, { class: "button dark" })),
      services.length ? el("ul", { class: "service-list", role: "list" }, services.map(item =>
        el("li", { class: "service-item" },
          el("div", { class: "service-line" },
            el("h3", {}, item.nome),
            el("span", { class: "service-leader", "aria-hidden": "true" }),
            el("strong", { class: "service-price" }, money(item.preco))),
          el("div", { class: "service-foot" },
            el("span", { class: "service-time" }, icon("clock"), item.duracao + " min"),
            link(["Agendar", el("span", { class: "visually-hidden" }, " " + item.nome.toLowerCase()), icon("arrow")],
              booking, { class: "service-link" })))))
        : el("p", { class: "empty-note" }, "Os serviços estão sendo atualizados. Volte em breve.")));
}

function steps() {
  const items = [
    ["cut", "Escolha os serviços", "Combine corte, barba e sobrancelha no mesmo atendimento."],
    ["calendar", "Reserve o horário", "Veja os horários livres e envie a solicitação em poucos toques."],
    ["check", "Receba a confirmação", "O barbeiro aprova o pedido e você acompanha tudo pela sua conta."]
  ];
  return el("section", { class: "public-section steps-section", "aria-labelledby": "steps-title" },
    el("div", { class: "wrap" },
      el("div", { class: "section-heading split-heading" },
        el("div", {}, sectionLabel("02", "Como funciona"), el("h2", { id: "steps-title" }, "Agendar é simples")),
        el("p", {}, "Sem ligação e sem espera: o pedido vai direto para a agenda do barbeiro.")),
      el("ol", { class: "steps", role: "list" }, items.map(([name, title, text], index) =>
        el("li", { class: "step" },
          el("span", { class: "step-number", "aria-hidden": "true" }, String(index + 1).padStart(2, "0")),
          el("span", { class: "step-icon" }, icon(name)),
          el("h3", {}, title),
          el("p", {}, text))))));
}

function about() {
  return el("section", { id: "sobre", class: "public-section about-section" },
    el("div", { class: "wrap about-grid" },
      el("figure", { class: "about-photo about-photo-main" },
        portrait("barbeiro2", "Barbeiro de braços cruzados")),
      el("div", { class: "about-copy" },
        sectionLabel("03", "Sobre"),
        el("h2", {}, "Conheça seu barbeiro"),
        // Fala enviada pelo barbeiro (Kauã), sem alterações de conteúdo; só dividida em dois parágrafos.
        el("figure", { class: "about-quote" },
          el("blockquote", {},
            el("p", {}, "“Meu nome é Kauã, tenho 17 anos e a barbearia faz parte da minha história desde cedo. Comecei a cortar cabelo aos 14 anos, inspirado e incentivado pelo meu pai — que também é barbeiro. Ver ele em ação todos os dias era como enxergar o meu próprio futuro ao lado da minha maior referência."),
            el("p", {}, "Foi com ele que dei os primeiros passos e construí a base de quem eu sou hoje. Sou profundamente apaixonado por essa profissão e tenho certeza de que onde estou hoje é apenas o começo do que ainda vamos conquistar.”")),
          el("figcaption", {}, "— Kauã")),
        el("div", { class: "about-detail" },
          el("h3", {}, "Cuidado no acabamento"),
          el("p", {}, "Do corte à finalização da barba, cada serviço tem seu tempo reservado na agenda.")),
        link(["Consultar horários", icon("arrow")], booking, { class: "button secondary" })),
      el("figure", { class: "about-photo about-photo-side" },
        portrait("barbeiro1", "Barbeiro de perfil segurando uma tesoura"))));
}

function space() {
  return el("section", { id: "espaco", class: "public-section space-section" },
    el("div", { class: "wrap space-layout" },
      el("div", { class: "section-heading" },
        sectionLabel("04", "O espaço"),
        el("h2", {}, "Conheça nosso espaço"),
        el("p", {}, "Um ambiente reservado e preparado para o seu atendimento. Veja a barbearia em dois vídeos.")),
      el("div", { class: "space-media" }, video("ambiente-05x", "Visão ampla da barbearia"),
        video("ambiente-1x", "Detalhes do ambiente"))));
}

function hoursAndContact(shop) {
  const hasContact = shop.contact || shop.whatsapp_link || shop.instagram;
  const today = todayIndex(shop);
  return el("section", { id: "horarios", class: "public-section hours-section" },
    el("div", { class: "wrap hours-layout" },
      el("div", { class: "hours-copy" },
        sectionLabel("05", hasContact ? "Horários e contato" : "Horários"),
        el("h2", {}, "Seu horário, sua agenda"),
        shop.contact && el("p", {}, shop.contact),
        el("div", { class: "actions" }, contact(shop))),
      el("div", { class: "hours-card" },
        el("h3", {}, icon("clock"), "Horário de atendimento"),
        el("dl", { class: "hours-list" }, hourGroups(shop.hours).map(group => {
          const current = today >= group.from && today <= group.to;
          return el("div", { class: "row" + (current ? " is-today" : "") },
            el("dt", {}, shortDays[group.from] + (group.to > group.from ? " – " + shortDays[group.to] : ""),
              current && el("span", { class: "today-tag" }, "Hoje")),
            el("dd", {}, group.label));
        })))),
    el("div", { class: "wrap closing" },
      el("img", { src: shop.logo || officialLogo, alt: "", width: 96, height: 96, loading: "lazy", class: "closing-mark" }),
      el("div", {}, el("h2", {}, "Pronto para o próximo corte?"),
        el("p", {}, "Escolha os serviços e garanta seu horário na Pomponios Barber.")),
      link(["Agendar meu horário", icon("arrow")], booking, { class: "button" })));
}

// Revela as seções suavemente ao rolar; sem animação se o usuário preferir menos movimento.
// Ao revelar uma seção, as anteriores também aparecem (útil ao pular por âncoras).
function reveal(root) {
  if (!("IntersectionObserver" in window) || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const sections = [...root.querySelectorAll(".public-section")];
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      for (const section of sections.slice(0, sections.indexOf(entry.target) + 1)) {
        section.classList.add("is-visible");
        observer.unobserve(section);
      }
    }
  }, { rootMargin: "0px 0px -8% 0px" });
  root.classList.add("can-reveal");
  sections.forEach(section => observer.observe(section));
}

export function home(shop, services) {
  document.body.classList.add("is-home");
  const view = el("div", { class: "public-home" },
    hero(shop, services), catalog(services), steps(), about(), space(), hoursAndContact(shop));
  reveal(view);
  return view;
}
