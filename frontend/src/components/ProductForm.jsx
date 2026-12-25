import { useState } from 'react'
import { api } from '../api'
import Dialog from './Dialog'

const EMPTY = {
  article: '', name: '', category_id: '', producer_id: '', supplier_id: '', unit_id: '',
  price: '', discount: 0, amount: 0, description: '',
}

export default function ProductForm({ product, lookups, onSaved, onClose }) {
  const [form, setForm] = useState(() =>
    Object.fromEntries(Object.keys(EMPTY).map((key) => [key, product?.[key] ?? EMPTY[key]])))
  const [file, setFile] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value })

  const select = (key, label, options) => (
    <label>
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
      ...Object.fromEntries(['category_id', 'producer_id', 'supplier_id', 'unit_id', 'discount', 'amount']
        .map((key) => [key, Number(form[key])])),
      price: String(form.price).replace(',', '.'),
      description: form.description || null,
    }
    try {
      const saved = product
        ? await api(`/products/${product.id}`, { method: 'PUT', body })
        : await api('/products', { method: 'POST', body })
      if (file) {
        const data = new FormData()
        data.append('file', file)
        await api(`/products/${saved.id}/image`, { method: 'POST', body: data })
      }
      onSaved()
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <Dialog title={product ? `Товар ${product.article}` : 'Новый товар'} onClose={onClose}>
      <form className="grid" onSubmit={submit}>
        <label>Артикул<input required maxLength={20} value={form.article} onChange={set('article')} /></label>
        <label>Наименование<input required maxLength={100} value={form.name} onChange={set('name')} /></label>
        {select('category_id', 'Категория', lookups.categories)}
        {select('producer_id', 'Производитель', lookups.producers)}
        {select('supplier_id', 'Поставщик', lookups.suppliers)}
        {select('unit_id', 'Единица измерения', lookups.units)}
        <label>Цена, ₽<input required inputMode="decimal" value={form.price} onChange={set('price')} /></label>
        <label>Скидка, %<input required type="number" min={0} max={100} value={form.discount} onChange={set('discount')} /></label>
        <label>Количество на складе<input required type="number" min={0} value={form.amount} onChange={set('amount')} /></label>
        <label>Фото (JPG или PNG до 3 МБ)<input type="file" accept="image/jpeg,image/png" onChange={(e) => setFile(e.target.files[0] ?? null)} /></label>
        <label className="wide">Описание<textarea rows={3} maxLength={500} value={form.description} onChange={set('description')} /></label>
        {error && <p className="error wide" role="alert">{error}</p>}
        <div className="dialog-actions wide">
          <button type="button" className="ghost" onClick={onClose}>Отмена</button>
          <button disabled={busy}>Сохранить</button>
        </div>
      </form>
    </Dialog>
  )
}
