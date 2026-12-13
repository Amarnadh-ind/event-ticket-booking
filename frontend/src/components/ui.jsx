import { useId } from 'react'

const BUTTON_VARIANTS = {
  primary: 'bg-accent text-white hover:bg-accent-hover disabled:opacity-50',
  secondary: 'border border-hairline bg-white text-ink hover:bg-canvas disabled:opacity-50',
  danger: 'border border-hairline bg-white text-red-700 hover:bg-red-50 disabled:opacity-50',
  ghost: 'text-ink hover:bg-canvas disabled:opacity-50',
}

export function Button({ variant = 'primary', size = 'md', className = '', ...props }) {
  const sizing = size === 'sm' ? 'px-4 py-1.5 text-[13px]' : 'px-5 py-2.5 text-sm'
  return (
    <button
      type="button"
      className={`inline-flex items-center justify-center gap-2 rounded-full font-semibold transition duration-200 ease-smooth active:scale-[0.97] disabled:cursor-not-allowed disabled:active:scale-100 ${sizing} ${BUTTON_VARIANTS[variant]} ${className}`}
      {...props}
    />
  )
}

/** Label + control + error, wired together for screen readers. */
export function Field({ label, error, hint, children, className = '' }) {
  const id = useId()
  const errorId = `${id}-error`
  return (
    <div className={className}>
      <label htmlFor={id} className="mb-1.5 block text-[13px] font-medium text-ink">
        {label}
      </label>
      {children({ id, 'aria-invalid': Boolean(error), 'aria-describedby': error ? errorId : undefined })}
      {error ? (
        <p id={errorId} className="mt-1.5 text-[13px] text-red-700">
          {error}
        </p>
      ) : hint ? (
        <p className="mt-1.5 text-[13px] text-muted">{hint}</p>
      ) : null}
    </div>
  )
}

export const inputClass =
  'block h-11 w-full rounded-xl border border-hairline bg-white px-3.5 text-[15px] outline-none transition placeholder:text-muted/70 focus:border-accent focus:ring-4 focus:ring-accent/15 aria-[invalid=true]:border-red-400'

export function Chip({ active, children, ...props }) {
  return (
    <button
      type="button"
      aria-pressed={active}
      className={`rounded-full px-4 py-2 text-sm font-medium transition duration-200 ease-smooth active:scale-[0.97] ${
        active ? 'bg-ink text-white' : 'border border-hairline bg-canvas text-ink hover:bg-white'
      }`}
      {...props}
    >
      {children}
    </button>
  )
}

export function Spinner({ label = 'Loading' }) {
  return (
    <div role="status" className="flex justify-center py-16">
      <span className="size-6 animate-spin rounded-full border-2 border-hairline border-t-accent" />
      <span className="sr-only">{label}</span>
    </div>
  )
}

export function EmptyState({ title, children }) {
  return (
    <div className="rounded-3xl border border-dashed border-hairline px-6 py-16 text-center">
      <p className="text-lg font-semibold tracking-tight">{title}</p>
      {children ? <div className="mt-2 text-sm text-muted">{children}</div> : null}
    </div>
  )
}

export function ErrorBanner({ children }) {
  return (
    <div role="alert" className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
      {children}
    </div>
  )
}
