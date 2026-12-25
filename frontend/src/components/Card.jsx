// Карточка списка. Если передан onOpen, открывается нажатием мыши, Enter или пробелом
export default function Card({ className = '', onOpen, children }) {
  const openByKey = (e) => {
    if (e.key !== 'Enter' && e.key !== ' ') return
    e.preventDefault()
    onOpen()
  }
  const clickable = onOpen && { role: 'button', tabIndex: 0, onClick: onOpen, onKeyDown: openByKey }
  return <article className={`card ${className}`} {...clickable}>{children}</article>
}
