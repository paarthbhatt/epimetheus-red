// Shared, mutable scroll state. DOM scroll code writes it; the 3D scene reads it
// every frame and damps toward it. Plain object on purpose: no React re-renders.
export const story = {
  station: 0, // 0 hero, 1 problem, 2 engines, 3 loop, 4 graph, 5 cta
  ignite: 0, // hero: red signal travelling through the helmet, 0..1
  engine: -1, // engines: focused engine index, -1 for none
  trace: 0, // graph: attack path traced, 0..1
  pointerX: 0,
  pointerY: 0,
};

export const STATIONS = ['hero', 'problem', 'engines', 'loop', 'graph', 'cta'];
