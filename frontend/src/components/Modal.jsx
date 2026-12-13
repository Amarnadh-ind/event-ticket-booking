import { motion } from 'framer-motion'
import { useEffect, useId, useRef } from 'react'

/** Backdrop + centred sheet with the shared open/close motion and Escape handling. */
export default function Modal({ title, onClose, children, as = 'div', ...sheetProps }) {
  const titleId = useId()
  const onCloseRef = useRef(onClose)
  onCloseRef.current = onClose
  const Sheet = motion[as]

  useEffect(() => {
    const onKeyDown = (e) => {
      if (e.key === 'Escape') onCloseRef.current()
    }
    document.addEventListener('keydown', onKeyDown)
    return () => document.removeEventListener('keydown', onKeyDown)
  }, [])

  return (
    <motion.div
      className="fixed inset-0 z-50 flex items-end justify-center overflow-y-auto bg-black/30 p-4 backdrop-blur-sm sm:items-start"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      onMouseDown={(e) => e.target === e.currentTarget && onClose()}
    >
      <Sheet
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        // my-auto centres a sheet that fits, and top-aligns one taller than
        // the window so its top stays reachable by scrolling.
        className="w-full max-w-lg rounded-3xl bg-white p-7 shadow-[0_24px_64px_rgba(0,0,0,0.16)] sm:my-auto"
        initial={{ y: 24, opacity: 0, scale: 0.98 }}
        animate={{ y: 0, opacity: 1, scale: 1 }}
        exit={{ y: 16, opacity: 0 }}
        transition={{ duration: 0.25, ease: [0.25, 0.1, 0.25, 1] }}
        {...sheetProps}
      >
        <h2 id={titleId} className="text-2xl font-semibold tracking-tight">
          {title}
        </h2>
        {children}
      </Sheet>
    </motion.div>
  )
}
