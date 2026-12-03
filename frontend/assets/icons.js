const paths = {
  calendar: "M3 5h18v16H3z M7 3v4m10-4v4M3 10h18",
  check: "m5 12 4 4 10-10",
  clock: "M12 7v5l3 2M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0",
  close: "m6 6 12 12M18 6 6 18",
  repeat: "m17 2 4 4-4 4m4-4H8a5 5 0 0 0-5 5m4 11-4-4 4-4m-4 4h13a5 5 0 0 0 5-5",
  bell: "M18 8a6 6 0 0 0-12 0c0 6-3 7-3 9h18c0-2-3-3-3-9m-8 12a2 2 0 0 0 4 0",
  grid: "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
  people: "M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2m20 0v-2a4 4 0 0 0-3-4M13 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0m3-4a4 4 0 0 1 0 8",
  plus: "M12 5v14M5 12h14",
  cut: "m7 8 13 12M7 16 20 4M8 6a3 3 0 1 1-6 0 3 3 0 0 1 6 0m0 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0",
  lock: "M5 11h14v10H5zM8 11V7a4 4 0 0 1 8 0v4",
  sliders: "M4 6h16M4 12h16M4 18h16M8 3v6m8 0v6m-6 0v6",
  arrow: "M4 12h15m-6-6 6 6-6 6",
  menu: "M4 6h16M4 12h16M4 18h16",
  message: "M4 4h16v13H9l-5 4z",
  camera: "M3 7h4l2-3h6l2 3h4v13H3zM15 13a3 3 0 1 1-6 0 3 3 0 0 1 6 0"
};

export function icon(name) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("class", "icon");
  const path = document.createElementNS(ns, "path");
  path.setAttribute("d", paths[name] || paths.calendar);
  svg.append(path);
  return svg;
}
