import { useEffect, useRef } from 'react'

export default function Dialog({ title, onClose, children }) {
  const ref = useRef(null)

  useEffect(() => {
    const dialog = ref.current
    dialog.showModal()
    return () => dialog.close()
  }, [])

  return (
    <dialog ref={ref} onCancel={(e) => { e.preventDefault(); onClose() }}>
      <h2>{title}</h2>
      {children}
    </dialog>
  )
}

export function Confirm({ title, text, error, onConfirm, onClose }) {
  return (
    <Dialog title={title} onClose={onClose}>
      <p>{text}</p>
      {error && <p className="error" role="alert">{error}</p>}
      <div className="buttons">
        <button type="button" onClick={onClose}>Отмена</button>
        <button type="button" onClick={onConfirm}>Удалить</button>
      </div>
    </Dialog>
  )
}
