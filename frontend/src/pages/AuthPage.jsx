import { motion } from 'framer-motion'
import { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router'

import { useAuth } from '../auth/AuthContext'
import { Brand } from '../components/Layout'
import { Button, ErrorBanner, Field, inputClass } from '../components/ui'

const COPY = {
  login: {
    title: 'Welcome back.',
    subtitle: 'Sign in to book your next experience.',
    submit: 'Sign in',
    busy: 'Signing in…',
    switchText: 'New to Stagedoor?',
    switchLink: { to: '/register', label: 'Create an account' },
  },
  register: {
    title: 'Create your account.',
    subtitle: 'Concerts, conferences, sport and theatre in a few taps.',
    submit: 'Create account',
    busy: 'Creating account…',
    switchText: 'Already have an account?',
    switchLink: { to: '/login', label: 'Sign in' },
  },
}

export default function AuthPage({ mode }) {
  const { user, login, register } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [form, setForm] = useState({ name: '', email: '', password: '' })
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  const copy = COPY[mode]
  const isRegister = mode === 'register'

  if (user) return <Navigate to={location.state?.from ?? '/'} replace />

  const update = (key) => (e) => setForm((current) => ({ ...current, [key]: e.target.value }))

  async function submit(e) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      if (isRegister) await register(form.name, form.email, form.password)
      else await login(form.email, form.password)
      navigate(location.state?.from ?? '/', { replace: true })
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <div className="grid min-h-screen place-items-center bg-canvas px-5 py-12">
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.35, ease: [0.25, 0.1, 0.25, 1] }}
        className="w-full max-w-sm"
      >
        <div className="mb-10 text-center">
          <Brand />
        </div>
        <div className="rounded-3xl border border-hairline bg-white p-8">
          <h1 className="text-[28px] font-semibold tracking-tight">{copy.title}</h1>
          <p className="mt-1 text-sm text-muted">{copy.subtitle}</p>

          <form onSubmit={submit} className="mt-7 space-y-4" noValidate>
            {isRegister ? (
              <Field label="Name">
                {(props) => (
                  <input {...props} className={inputClass} autoComplete="name" value={form.name} onChange={update('name')} required />
                )}
              </Field>
            ) : null}
            <Field label="Email">
              {(props) => (
                <input {...props} type="email" className={inputClass} autoComplete="email" value={form.email} onChange={update('email')} required />
              )}
            </Field>
            <Field label="Password" hint={isRegister ? 'At least 8 characters.' : undefined}>
              {(props) => (
                <input
                  {...props}
                  type="password"
                  className={inputClass}
                  autoComplete={isRegister ? 'new-password' : 'current-password'}
                  value={form.password}
                  onChange={update('password')}
                  required
                />
              )}
            </Field>

            {error ? <ErrorBanner>{error}</ErrorBanner> : null}

            <Button type="submit" className="w-full" disabled={busy}>
              {busy ? copy.busy : copy.submit}
            </Button>
          </form>
        </div>
        <p className="mt-6 text-center text-sm text-muted">
          {copy.switchText}{' '}
          <Link to={copy.switchLink.to} state={location.state} className="font-semibold text-accent hover:underline">
            {copy.switchLink.label}
          </Link>
        </p>
      </motion.div>
    </div>
  )
}
