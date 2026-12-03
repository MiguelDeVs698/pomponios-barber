import { icon } from "./icons.js";
import { el, link, money, weekdays } from "./ui.js";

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
  return el("figure", { class: "space-video" },
    el("video", { src: "/assets/videos/" + file + ".mp4.mp4",
      poster: images + file + "-poster.webp", controls: true, preload: "none",
      playsinline: true, "aria-label": label }),
    el("figcaption", {}, label));
}

function catalog(services) {
  return el("section", { id: "servicos", class: "public-section services-section" },
    el("div", { class: "wrap" },
      el("div", { class: "section-heading" }, el("h2", {}, "Serviços"),
        el("p", {}, "Escolha os serviços e encontre um horário disponível.")),
      services.length ? el("div", { class: "service-grid" }, services.map(item =>
        el("article", { class: "service-card" },
          el("span", { class: "service-symbol" }, icon("cut")),
          el("h3", {}, item.nome),
          el("div", { class: "service-meta" }, el("strong", {}, money(item.preco)),
            el("span", {}, item.duracao + " min")),
          link(["Agendar " + item.nome.toLowerCase(), icon("arrow")], booking, { class: "service-link" }))))
        : el("p", {}, "Nenhum serviço disponível.")));
}

export function home(shop, services) {
  return el("div", { class: "public-home" },
    el("section", { class: "wrap hero" },
      el("div", { class: "hero-copy" },
        el("p", { class: "eyebrow" }, "João Pessoa, Paraíba"),
        el("h1", {}, "Estilo em", el("br"), el("em", {}, "cada detalhe.")),
        el("p", { class: "hero-lede" }, "Corte, barba e atendimento personalizado em João Pessoa."),
        link(["Agendar meu horário", icon("arrow")], booking, { class: "button" })),
      el("div", { class: "hero-portrait" }, portrait("barbeiro3", "Barbeiro de frente, com uma tesoura em frente ao rosto", true))),
    catalog(services),
    el("section", { id: "sobre", class: "wrap public-section about-section" },
      el("div", { class: "about-primary" },
        portrait("barbeiro2", "Barbeiro de braços cruzados"),
        el("div", {}, el("h2", {}, "Conheça seu barbeiro"),
          el("p", {}, "Na Pomponios Barber, você escolhe os serviços e reserva um horário para cuidar do cabelo e da barba."),
          link("Consultar horários", booking, { class: "button secondary" }))),
      el("div", { class: "about-secondary" },
        el("div", {}, el("h3", {}, "Cuidado no acabamento"),
          el("p", {}, "Do corte à finalização da barba, cada serviço tem seu tempo reservado na agenda.")),
        portrait("barbeiro1", "Barbeiro de perfil segurando uma tesoura"))),
    el("section", { id: "espaco", class: "public-section space-section" },
      el("div", { class: "wrap space-layout" },
        el("div", { class: "section-heading" }, el("h2", {}, "Conheça nosso espaço"),
          el("p", {}, "Veja o ambiente da Pomponios Barber em dois vídeos.")),
        el("div", { class: "space-media" }, video("ambiente-05x", "Visão ampla da barbearia"),
          video("ambiente-1x", "Detalhes do ambiente")))),
    el("section", { id: "horarios", class: "wrap public-section hours-layout" },
      el("div", {}, el("h2", {}, shop.contact || shop.whatsapp_link || shop.instagram ? "Horários e contato" : "Horários"), shop.contact && el("p", {}, shop.contact),
        el("div", { class: "actions" }, contact(shop)),
        link("Agendar meu horário", booking, { class: "button secondary" })),
      el("dl", { class: "hours-list" }, shop.hours.map(hour => el("div", { class: "row" },
        el("dt", {}, weekdays[hour.day]), el("dd", {}, hour.active ?
          hour.opens.slice(0, 5) + "–" + hour.closes.slice(0, 5) : "Fechado"))))));
}
