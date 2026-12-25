import { useEffect, useRef } from 'react'

export default function Dialog({ title, onClose, children }) {
  const ref = useRef(null)

  useEffect(() => {
    const dialog = ref.current
    dialog.showModal()
    return () => dialog.close()
  }, [])

  // событие cancel приходит и от выбора файла внутри окна, его пропускаем
  const cancel = (e) => {
    if (e.target !== ref.current) return
    e.preventDefault()
    onClose()
  }

  return (
    <dialog ref={ref} onCancel={cancel}>
      <h2>{title}</h2>
      {children}
    </dialog>
  )
}

const KINDS = {
  error: { title: 'Ошибка', icon: '×' },
  warning: { title: 'Предупреждение', icon: '!' },
  info: { title: 'Информация', icon: 'i' },
}

// Окно сообщения со своим заголовком и значком. С onConfirm спрашивает подтверждение
export function Message({ type, text, confirmText, onConfirm, onClose }) {
  const { title, icon } = KINDS[type]
  return (
    <Dialog title={title} onClose={onClose}>
      <div className="message">
        <span className={`icon ${type}`} aria-hidden="true">{icon}</span>
        <p>{text}</p>
      </div>
      <div className="buttons">
        <button type="button" onClick={onClose}>{onConfirm ? 'Отмена' : 'Понятно'}</button>
        {onConfirm && <button type="button" className="danger" onClick={onConfirm}>{confirmText}</button>}
      </div>
    </Dialog>
  )
}
