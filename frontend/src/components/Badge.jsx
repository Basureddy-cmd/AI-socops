const VARIANT_STYLES = {
  default:
    'bg-[#3b3a39] text-[#edebe9] border-[#605e5c]',
  critical: 'ms-badge-critical',
  high: 'ms-badge-high',
  medium: 'ms-badge-medium',
  low: 'ms-badge-low',
  success: 'ms-badge-medium',
  outline:
    'bg-transparent text-gray-600 dark:text-gray-300 border-gray-400/60 dark:border-gray-500/80',
  secondary:
    'bg-gray-100 text-gray-800 border-gray-300 dark:bg-gray-800 dark:text-gray-200 dark:border-gray-600',
};

const SIZE_STYLES = {
  sm: 'text-[11px] leading-[1.25] px-1.5 py-px min-h-[18px]',
  md: 'text-xs leading-tight px-2 py-0.5 min-h-[20px]',
};

function normalizeVariant(variant) {
  const key = String(variant ?? 'default').toLowerCase();
  return Object.prototype.hasOwnProperty.call(VARIANT_STYLES, key) ? key : 'default';
}

/** Tailwind chip: severity/status tones pass `className` with bg-*; variant fills color when className has no background. */
export default function Badge({ children, variant = 'default', className = '', size = 'md', ...rest }) {
  const v = normalizeVariant(variant);
  const sizeCls = SIZE_STYLES[size] || SIZE_STYLES.md;
  const base =
    'inline-flex items-center justify-center max-w-full rounded-sm border font-semibold whitespace-nowrap';
  const customBg = typeof className === 'string' && /\bbg-/.test(className);
  const colorCls = customBg ? '' : VARIANT_STYLES[v];
  const merged = [base, sizeCls, colorCls, className].filter(Boolean).join(' ').replace(/\s+/g, ' ').trim();

  return (
    <span className={merged} {...rest}>
      {children}
    </span>
  );
}
