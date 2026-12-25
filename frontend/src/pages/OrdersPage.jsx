import { useCallback, useEffect, useState } from 'react'
import { api } from '../api'
import { useAuth } from '../auth'
import { money, showDate } from '../format'
import Layout from '../components/Layout'
import OrderForm from '../components/OrderForm'
import { Confirm } from '../components/Dialog'

export default function OrdersPage() {
  const { isAdmin } = useAuth()
  const [orders, setOrders] = useState(null)
  const [lookups, setLookups] = useState(null)
  const [editing, setEditing] = useState(null)
  const [removing, setRemoving] = useState(null)
  const [error, setError] = useState('')
  const [removeError, setRemoveError] = useState('')

  const load = useCallback(() => {
    api('/orders').then(setOrders).catch((err) => setError(err.message))
  }, [])

  useEffect(load, [load])
  useEffect(() => {
    if (isAdmin) api('/orders/lookups').then(setLookups).catch((err) => setError(err.message))
  }, [isAdmin])

  const remove = async () => {
    try {
      await api(`/orders/${removing.order_number}`, { method: 'DELETE' })
      setRemoving(null)
      load()
    } catch (err) {
      setRemoveError(err.message)
    }
  }

  return (
    <Layout
      title="Заказы"
      actions={isAdmin && lookups && <button type="button" onClick={() => setEditing('new')}>Добавить заказ</button>}
    >
      {error && <p className="error" role="alert">{error}</p>}
      {orders?.length === 0 && <p>Заказов пока нет.</p>}
      {orders?.length > 0 && (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>№</th><th>Клиент</th><th>Пункт выдачи</th><th>Состав</th><th>Дата заказа</th><th>Дата доставки</th>
                <th>Код</th><th>Сумма</th><th>Статус</th>{isAdmin && <th>Действия</th>}
              </tr>
            </thead>
            <tbody>
              {orders.map((o) => (
                <tr key={o.order_number}>
                  <td>{o.order_number}</td>
                  <td>{o.client}</td>
                  <td>{o.address}</td>
                  <td>{o.items.map((i) => <div key={i.product_id}>{i.name} {i.article}{'\u00a0×\u00a0'}{i.amount}</div>)}</td>
                  <td>{showDate(o.order_date)}</td>
                  <td>{showDate(o.delivery_date)}</td>
                  <td>{o.code}</td>
                  <td className="nowrap">{money(o.total)}</td>
                  <td>{o.status}</td>
                  {isAdmin && (
                    <td className="nowrap">
                      <button type="button" disabled={!lookups} onClick={() => setEditing(o)}>Изменить</button>
                      <button type="button" onClick={() => { setRemoveError(''); setRemoving(o) }}>Удалить</button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {editing && lookups && (
        <OrderForm
          order={editing === 'new' ? null : editing}
          lookups={lookups}
          onSaved={() => { setEditing(null); load() }}
          onClose={() => setEditing(null)}
        />
      )}
      {removing && (
        <Confirm
          title="Удалить заказ?"
          text={`Заказ № ${removing.order_number}, клиент ${removing.client}. Состав заказа тоже будет удалён.`}
          error={removeError}
          onConfirm={remove}
          onClose={() => setRemoving(null)}
        />
      )}
    </Layout>
  )
}
