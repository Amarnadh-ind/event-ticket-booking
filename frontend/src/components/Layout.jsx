import { useState } from 'react'
import { Link, NavLink, Outlet } from 'react-router'

import { useAuth } from '../auth/AuthContext'

function navClass({ isActive }) {
  return `text-sm font-medium transition-colors ${isActive ? 'text-ink' : 'text-muted hover:text-ink'}`
}

export function Brand() {
  return (
    <Link to="/" className="font-serif text-[22px] font-medium italic tracking-tight text-ink">
      Stagedoor
    </Link>
  )
}

export default function Layout() {
  const { user, logout } = useAuth()
  const [menuOpen, setMenuOpen] = useState(false)
  const links = [
    { to: '/', label: 'Events', end: true },
    { to: '/bookings', label: 'My Bookings' },
    ...(user?.role === 'admin' ? [{ to: '/admin', label: 'Manage events' }] : []),
  ]

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-40 border-b border-hairline bg-white/80 backdrop-blur-xl backdrop-saturate-150">
        <nav aria-label="Main" className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-6 px-5 sm:px-8">
          <div className="flex items-center gap-10">
            <Brand />
            <div className="hidden items-center gap-7 sm:flex">
              {links.map((link) => (
                <NavLink key={link.to} to={link.to} end={link.end} className={navClass}>
                  {link.label}
                </NavLink>
              ))}
            </div>
          </div>

          <div className="hidden items-center gap-4 sm:flex">
            <span className="text-sm text-muted">{user?.name}</span>
            <button
              type="button"
              onClick={logout}
              className="rounded-full border border-hairline px-4 py-1.5 text-[13px] font-semibold transition hover:bg-canvas active:scale-[0.97]"
            >
              Sign out
            </button>
          </div>

          <button
            type="button"
            className="grid size-10 place-items-center rounded-full hover:bg-canvas sm:hidden"
            aria-label={menuOpen ? 'Close menu' : 'Open menu'}
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen((open) => !open)}
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
              {menuOpen ? <path d="M6 6l12 12M18 6L6 18" /> : <path d="M4 7h16M4 12h16M4 17h16" />}
            </svg>
          </button>
        </nav>

        {menuOpen ? (
          <div className="border-t border-hairline px-5 pb-4 sm:hidden">
            {links.map((link) => (
              <NavLink
                key={link.to}
                to={link.to}
                end={link.end}
                onClick={() => setMenuOpen(false)}
                className={(state) => `block py-3 ${navClass(state)}`}
              >
                {link.label}
              </NavLink>
            ))}
            <button type="button" onClick={logout} className="py-3 text-sm font-medium text-muted">
              Sign out ({user?.name})
            </button>
          </div>
        ) : null}
      </header>

      <main className="mx-auto max-w-6xl px-5 pb-24 sm:px-8">
        <Outlet />
      </main>
    </div>
  )
}
