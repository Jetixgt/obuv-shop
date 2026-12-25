import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import { Message } from '../components/Dialog'

export default function LoginPage() {
  const { signIn, signOut } = useAuth()
  const navigate = useNavigate()
  const [login, setLogin] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => { document.title = 'Вход — ООО «Обувь»' }, [])

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      signIn(await api('/auth/login', { method: 'POST', body: { login, password } }))
      navigate('/products')
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  const enterAsGuest = () => {
    signOut()
    navigate('/products')
  }

  return (
    <form className="login" onSubmit={submit}>
      <img className="logo" src="/logo.svg" alt="Магазин «Обувь»" />
      <h1>Вход в систему</h1>
      <label>Логин<input required autoComplete="username" value={login} onChange={(e) => setLogin(e.target.value)} /></label>
      <label>Пароль<input required type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} /></label>
      <button disabled={busy}>Войти</button>
      <button type="button" onClick={enterAsGuest}>Смотреть товары как гость</button>
      {error && <Message type="error" text={error} onClose={() => setError('')} />}
    </form>
  )
}
