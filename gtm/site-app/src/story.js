// Shared, mutable scroll state. DOM scroll code writes it; the 3D scene reads it
// every frame and damps toward it. Plain object on purpose: no React re-renders.
export const story = {
  station: 0, // 0 hero, 1 problem, 2 engines, 3 loop, 4 graph, 5 cta, 7 quiet (no 3D subject)
  ignite: 0, // hero: red signal travelling through the helmet, 0..1
  engine: -1, // engines: focused engine index, -1 for none
  trace: 0, // graph: attack path traced, 0..1
  walk: -1, // How it works: attack-path steps read, 0..1; -1 when the page has no step walk
  pointerX: 0,
  pointerY: 0,
};

// Home acts in page order, with the 3D station each one drives. DOM-led acts
// (proof, lifecycle, research, product, standards) use the quiet station: the
// helmet lifts away and the stage stays dark behind the copy.
export const STATIONS = [
  ['hero', 0],
  ['proof', 7],
  ['lifecycle', 7],
  ['problem', 1],
  ['engines', 2],
  ['loop', 3],
  ['graph', 4],
  ['research', 7],
  ['product', 7],
  ['standards', 7],
  ['cta', 5],
];
