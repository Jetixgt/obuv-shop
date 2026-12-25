import { useEffect } from 'react'
import { NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth'

export default function Layout({ title, actions, children }) {
  const { session, signOut, isStaff } = useAuth()
  const navigate = useNavigate()

  useEffect(() => { document.title = `${title} — ООО «Обувь»` }, [title])

  const leave = () => {
    signOut()
    navigate('/')
  }

  return (
    <>
      <header>
        <img className="logo" src="/logo.svg" alt="" />
        <b>Магазин «Обувь»</b>
        <nav>
          <NavLink to="/products">Товары</NavLink>
          {isStaff && <NavLink to="/orders">Заказы</NavLink>}
        </nav>
        <span>{session ? `${session.full_name} (${session.role})` : 'Гость'}</span>
        <button type="button" onClick={leave}>{session ? 'Выйти' : 'Войти'}</button>
      </header>
      <main>
        <div className="page-head">
          <h1>{title}</h1>
          {actions}
        </div>
        {children}
      </main>
    </>
  )
}
