import { useCallback, useEffect, useState } from 'react'
import { api } from '../api'
import { useAuth } from '../auth'
import { showDate } from '../format'
import Layout from '../components/Layout'
import Card from '../components/Card'
import OrderForm from '../components/OrderForm'
import { Message } from '../components/Dialog'

export default function OrdersPage() {
  const { isAdmin } = useAuth()
  const [orders, setOrders] = useState(null)
  const [lookups, setLookups] = useState(null)
  const [editing, setEditing] = useState(null)
  const [removing, setRemoving] = useState(null)
  const [message, setMessage] = useState(null)

  const load = useCallback(() => {
    api('/orders').then(setOrders).catch((err) => setMessage({ type: 'error', text: err.message }))
  }, [])

  useEffect(load, [load])
  useEffect(() => {
    if (isAdmin) api('/orders/lookups').then(setLookups).catch((err) => setMessage({ type: 'error', text: err.message }))
  }, [isAdmin])

  const saved = (text) => { setEditing(null); setMessage({ type: 'info', text }); load() }

  const remove = async () => {
    try {
      await api(`/orders/${removing.order_number}`, { method: 'DELETE' })
      setMessage({ type: 'info', text: 'Заказ удалён.' })
      load()
    } catch (err) {
      setMessage({ type: 'error', text: err.message })
    }
    setRemoving(null)
  }

  return (
    <Layout
      title="Заказы"
      actions={isAdmin && lookups && <button type="button" onClick={() => setEditing('new')}>Добавить заказ</button>}
    >
      {isAdmin && <p>Чтобы изменить или удалить заказ, нажмите на него.</p>}
      {orders?.length === 0 && <p>Заказов пока нет.</p>}
      {orders?.map((o) => (
        <Card key={o.order_number} className="order" onOpen={isAdmin && lookups ? () => setEditing(o) : undefined}>
          <div>
            <b>Заказ № {o.order_number} | Артикул: {o.items.map((i) => `${i.article}\u00a0×\u00a0${i.amount}`).join(', ')}</b>
            <div>Статус заказа: {o.status}</div>
            <div>Адрес пункта выдачи: {o.address}</div>
            <div>Дата заказа: {showDate(o.order_date)}</div>
          </div>
          <div className="side">Дата доставки<b>{showDate(o.delivery_date)}</b></div>
        </Card>
      ))}

      {editing && lookups && (
        <OrderForm
          order={editing === 'new' ? null : editing}
          lookups={lookups}
          onSaved={saved}
          onRemove={() => { setRemoving(editing); setEditing(null) }}
          onClose={() => setEditing(null)}
        />
      )}
      {removing && (
        <Message
          type="warning"
          text={`Удалить заказ № ${removing.order_number}, клиент ${removing.client}? Состав заказа тоже будет удалён, отменить это нельзя.`}
          confirmText="Удалить"
          onConfirm={remove}
          onClose={() => setRemoving(null)}
        />
      )}
      {message && <Message {...message} onClose={() => setMessage(null)} />}
    </Layout>
  )
}
