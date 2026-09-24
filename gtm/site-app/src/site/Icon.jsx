// Inline SVG glyphs. Line icons on a 24 grid, 1.6 stroke, square caps to match the
// chamfered system. Decorative by default; pass a title to expose one.
const PATHS = {
  arrow: <path d="M4 12h15M13 6l6 6-6 6" />,
  menu: <path d="M3 7h18M3 12h18M3 17h12" />,
  close: <path d="M6 6l12 12M18 6L6 18" />,
  check: <path d="M4 12.5l5 5L20 6.5" />,
  cross: <path d="M6 6l12 12M18 6L6 18" />,
  code: <path d="M8 7l-5 5 5 5M16 7l5 5-5 5M13.5 4l-3 16" />,
  prompt: <path d="M3 5h18v11H9l-5 4v-4H3zM7 10.5h6" />,
  red: <path d="M12 3l8 4v5c0 4.5-3.4 8-8 9-4.6-1-8-4.5-8-9V7zM9 12l2 2 4-4" />,
  lock: <path d="M6 10h12v10H6zM8.5 10V7a3.5 3.5 0 0 1 7 0v3M12 14v2.5" />,
  replay: <path d="M20 12a8 8 0 1 1-2.3-5.7M20 4v5h-5M10 9.5l5 2.5-5 2.5z" />,
  graph: <path d="M5 6h4v4H5zM15 4h4v4h-4zM15 16h4v4h-4zM9 8l6-2M9 9l6 8M7 10v8h8" />,
  eye: <path d="M2 12s3.6-6 10-6 10 6 10 6-3.6 6-10 6S2 12 2 12zM12 9.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z" />,
  doc: <path d="M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6" />,
  external: <path d="M14 4h6v6M20 4l-9 9M18 14v6H4V6h6" />,
};

export default function Icon({ name, title, className = 'icon', size = 20 }) {
  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="square"
      strokeLinejoin="miter"
      aria-hidden={title ? undefined : 'true'}
      role={title ? 'img' : undefined}
    >
      {title && <title>{title}</title>}
      {PATHS[name]}
    </svg>
  );
}
