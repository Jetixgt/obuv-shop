import { NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth'

export default function Layout({ title, actions, children }) {
  const { session, signOut, isStaff } = useAuth()
  const navigate = useNavigate()

  const leave = () => {
    signOut()
    navigate('/')
  }

  return (
    <>
      <header className="topbar">
        <span className="brand">Обувь</span>
        <nav>
          <NavLink to="/products">Товары</NavLink>
          {isStaff && <NavLink to="/orders">Заказы</NavLink>}
        </nav>
        <div className="who">
          <span>
            <b>{session?.full_name ?? 'Гость'}</b>
            <small>{session?.role ?? 'Просмотр без входа'}</small>
          </span>
          <button type="button" className="ghost" onClick={leave}>
            {session ? 'Выйти' : 'Войти'}
          </button>
        </div>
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
