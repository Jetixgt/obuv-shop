import { createContext, useCallback, useContext, useMemo, useState } from 'react'
import { Navigate } from 'react-router-dom'
import { loadSession, saveSession } from './api'

export const ROLE = { ADMIN: 1, MANAGER: 2, CLIENT: 3 }

const AuthContext = createContext(null)
export const useAuth = () => useContext(AuthContext)

export function AuthProvider({ children }) {
  const [session, setSession] = useState(loadSession)

  const signIn = useCallback((next) => {
    saveSession(next)
    setSession(next)
  }, [])

  const value = useMemo(
    () => ({
      session,
      signIn,
      signOut: () => signIn(null),
      isAdmin: session?.role_id === ROLE.ADMIN,
      isStaff: session?.role_id === ROLE.ADMIN || session?.role_id === ROLE.MANAGER,
    }),
    [session, signIn],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

// Скрывает страницу от чужих ролей. Права всё равно повторно проверяет сервер
export function RequireRole({ roles, children }) {
  const { session } = useAuth()
  if (!session) return <Navigate to="/" replace />
  if (!roles.includes(session.role_id)) return <Navigate to="/products" replace />
  return children
}
