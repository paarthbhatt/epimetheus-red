import * as m from 'motion/react-m';

// Scroll-in reveal for DOM copy: a short rise plus a chamfered clip wipe.
export default function Reveal({ as = 'div', i = 0, className, children, ...rest }) {
  const M = m[as];
  return (
    <M
      className={className}
      initial={{ opacity: 0, y: 28, clipPath: 'polygon(0 0, 0 0, 0 100%, 0 100%)' }}
      whileInView={{ opacity: 1, y: 0, clipPath: 'polygon(0 0, 100% 0, 100% 100%, 0 100%)' }}
      viewport={{ once: true, margin: '0px 0px -12% 0px' }}
      transition={{ duration: 0.8, delay: i * 0.1, ease: [0.2, 0.7, 0.1, 1] }}
      {...rest}
    >
      {children}
    </M>
  );
}
