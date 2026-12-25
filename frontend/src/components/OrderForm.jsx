import { useState } from 'react'
import { api } from '../api'
import { money } from '../format'
import Dialog, { Message } from './Dialog'

const isoDate = (shift = 0) => {
  const d = new Date()
  d.setDate(d.getDate() + shift)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

export default function OrderForm({ order, lookups, onSaved, onRemove, onClose }) {
  const [form, setForm] = useState({
    order_date: order?.order_date ?? isoDate(),
    delivery_date: order?.delivery_date ?? isoDate(2),
    dp_id: order?.dp_id ?? '',
    client_id: order?.client_id ?? '',
    status_id: order?.status_id ?? lookups.statuses.find((s) => s.name === 'Новый')?.id ?? '',
  })
  const [items, setItems] = useState(
    order?.items.map(({ product_id, amount }) => ({ product_id, amount })) ?? [{ product_id: '', amount: 1 }])
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value })
  const setItem = (index, key, value) =>
    setItems(items.map((item, i) => (i === index ? { ...item, [key]: value } : item)))

  const select = (key, label, options, className) => (
    <label className={className}>
      {label}
      <select required value={form[key]} onChange={set(key)}>
        <option value="">Выберите</option>
        {options.map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}
      </select>
    </label>
  )

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setError('')
    const body = {
      ...form,
      dp_id: Number(form.dp_id),
      client_id: Number(form.client_id),
      status_id: Number(form.status_id),
      items: items.map((i) => ({ product_id: Number(i.product_id), amount: Number(i.amount) })),
    }
    try {
      if (order) await api(`/orders/${order.order_number}`, { method: 'PUT', body })
      else await api('/orders', { method: 'POST', body })
      onSaved(order ? 'Изменения сохранены.' : 'Заказ добавлен.')
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <Dialog title={order ? `Заказ № ${order.order_number}` : 'Новый заказ'} onClose={onClose}>
      <form className="grid" onSubmit={submit}>
        <label>Дата заказа<input required type="date" value={form.order_date} onChange={set('order_date')} /></label>
        <label>Дата доставки<input required type="date" value={form.delivery_date} onChange={set('delivery_date')} /></label>
        {select('client_id', 'Клиент', lookups.clients)}
        {select('status_id', 'Статус', lookups.statuses)}
        {select('dp_id', 'Пункт выдачи', lookups.points, 'wide')}
        {order && <label>Код получения<input readOnly value={order.code} /></label>}
        {order && <label>Сумма<input readOnly value={money(order.total)} /></label>}
        <fieldset className="wide">
          <legend>Состав заказа</legend>
          {items.map((item, index) => (
            <div className="item-row" key={index}>
              <select required aria-label="Товар" value={item.product_id} onChange={(e) => setItem(index, 'product_id', e.target.value)}>
                <option value="">Выберите товар</option>
                {lookups.products.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
              </select>
              <input required aria-label="Количество" type="number" min={1} max={1000} value={item.amount} onChange={(e) => setItem(index, 'amount', e.target.value)} />
              <button type="button" disabled={items.length === 1} onClick={() => setItems(items.filter((_, i) => i !== index))}>Убрать</button>
            </div>
          ))}
          <button type="button" onClick={() => setItems([...items, { product_id: '', amount: 1 }])}>Добавить строку</button>
        </fieldset>
        <div className="buttons wide">
          <button type="button" onClick={onClose}>Отмена</button>
          <button disabled={busy}>Сохранить</button>
          {order && <button type="button" className="danger remove" onClick={onRemove}>Удалить</button>}
        </div>
      </form>
      {error && <Message type="error" text={error} onClose={() => setError('')} />}
    </Dialog>
  )
}
