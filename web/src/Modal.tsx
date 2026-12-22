import { useEffect, useRef, type ReactNode } from 'react'

export function Modal({
  label,
  className,
  children,
  close,
}: {
  label: string
  className: string
  children: ReactNode
  close: () => void
}) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const el = ref.current!
    el.showModal()
    return () => el.close()
  }, [])
  return (
    <dialog
      ref={ref}
      className={className}
      aria-label={label}
      onCancel={(e) => {
        e.preventDefault()
        close()
      }}
      onClick={(e) => {
        if (e.target !== e.currentTarget) return
        const b = e.currentTarget.getBoundingClientRect()
        if (e.clientX < b.left || e.clientX > b.right || e.clientY < b.top || e.clientY > b.bottom) close()
      }}
    >
      {children}
    </dialog>
  )
}
