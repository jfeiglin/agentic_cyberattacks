import type { AnchorHTMLAttributes } from 'react'
import { navigate, serialize, type Route } from './store'

// A real link, so it can be copied or opened in a new tab, that navigates in place on a plain click.
export function RouteLink({
  to,
  ...props
}: { to: Route } & Omit<AnchorHTMLAttributes<HTMLAnchorElement>, 'href' | 'onClick'>) {
  return (
    <a
      {...props}
      href={serialize(to) || './'}
      onClick={(e) => {
        if (e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return
        e.preventDefault()
        navigate(to)
      }}
    />
  )
}
